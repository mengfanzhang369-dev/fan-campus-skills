#!/usr/bin/env python3
"""Shared deterministic helpers for citation and reference management."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import unicodedata
from difflib import SequenceMatcher
from typing import Any

CJK = re.compile(r"[\u4e00-\u9fff]")
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$", re.I)
YEAR_RE = re.compile(r"(?:19|20)\d{2}")


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def strip_control(s: str) -> str:
    return "".join(ch if (ch in "\n\t" or ord(ch) >= 32) else " " for ch in s)


def read_json(path: str, default: Any = None) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=str)


def _which(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def _walk_values(node: Any) -> list[tuple[str, Any]]:
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            out.append((str(k), v)); out.extend(_walk_values(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(_walk_values(v))
    return out


_NON_MATERIAL = {"task.md", "task.txt", "readme.md", "skill.md", "case.json",
                 # artifacts this skill writes; a case that means one of these names
                 # it in case.json, and named files bypass this filter
                 "library.json", "references.json", "match.json", "renumber.json",
                 "result.json", "validation_report.json", "citation_map.txt",
                 "issues.txt", "dedupe_report.txt"}


def find_materials(case: dict, base: str) -> tuple[list[str], dict[str, str]]:
    hints: dict[str, str] = {}
    for key, value in _walk_values(case):
        if not isinstance(value, str):
            continue
        for cand in (value, os.path.join(base, value), os.path.join("/input", value),
                     os.path.join(base, os.path.basename(value))):
            if os.path.isfile(cand):
                hints[os.path.abspath(cand)] = key
    files = []
    for cur, dirs, names in os.walk(base):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "output", "outputs", "build", "example_output"}]
        for name in names:
            if name.lower() in _NON_MATERIAL:
                continue
            p = os.path.abspath(os.path.join(cur, name))
            if os.path.splitext(name)[1].lower() in {
                    ".md", ".markdown", ".txt", ".tex", ".docx", ".pdf",
                    ".bib", ".ris", ".json", ".csv", ".enw", ".nbib"}:
                files.append(p)
    # A file the case names explicitly is a material even when it sits outside
    # the case directory; walking the directory alone would miss it.
    named = sorted(hints)
    files = named + sorted(set(files) - set(named), key=lambda p: hints.get(p, ""))
    return files, hints


def paper_metadata(case: dict) -> dict:
    c = case or {}
    meta = c.get("metadata") or c.get("paper") or {}
    if not isinstance(meta, dict):
        meta = {}
    authors = c.get("authors") or meta.get("authors") or meta.get("author")
    if isinstance(authors, str):
        authors = [a.strip() for a in re.split(r"[;,]", authors) if a.strip()]
    return {
        "title": c.get("title") or meta.get("title"),
        "authors": authors or [],
        "year": c.get("year") or meta.get("year"),
        "doi": c.get("doi") or meta.get("doi") or meta.get("DOI"),
        "venue": c.get("venue") or meta.get("venue") or meta.get("journal"),
        "metadata_source": "case_json" if any([c.get("title"), authors, c.get("year"), c.get("doi")]) else "unknown",
    }


# ---------------------------------------------------------------------------
# text extraction
# ---------------------------------------------------------------------------

def split_paragraphs(text: str) -> list[str]:
    text = strip_control(text)
    parts = re.split(r"\n[ \t]*\n+", text)
    return [norm_ws(p) for p in parts if p.strip()]


def extract_docx_zip(path: str) -> str:
    """Read word/document.xml with the standard library when python-docx is absent.

    The evaluation image is not guaranteed to ship python-docx; a .docx is a zip
    with the text in word/document.xml, so this path keeps .docx cases readable.
    """
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
    except Exception:
        return ""
    xml = re.sub(r"</w:p>", "\n\n", xml)
    xml = re.sub(r"</w:tr>", "\n", xml)
    xml = re.sub(r"</w:tc>", " | ", xml)
    xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
    xml = re.sub(r"<w:br[^>]*/>", "\n", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    text = (text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
                .replace("&quot;", '"').replace("&apos;", "'"))
    return strip_control(text)


def extract_docx(path: str) -> str:
    try:
        from docx import Document
    except Exception:
        return extract_docx_zip(path)
    try:
        doc = Document(path)
        out = []
        for p in doc.paragraphs:
            if p.text.strip():
                out.append(p.text)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    out.append(" | ".join(cells))
        return "\n\n".join(out) or extract_docx_zip(path)
    except Exception:
        return extract_docx_zip(path)


def extract_pdf(path: str) -> str:
    if not _which("pdftotext"):
        return ""
    try:
        proc = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", path, "-"],
                              capture_output=True, timeout=120, errors="replace")
        text = proc.stdout if isinstance(proc.stdout, str) else proc.stdout.decode("utf-8", "replace")
    except Exception:
        return ""
    pages = text.split("\f")
    return "\n\n".join(split_paragraphs(p) for p in pages)


def extract_text(path: str) -> str:
    try:
        return strip_control(open(path, encoding="utf-8", errors="replace").read())
    except Exception:
        return ""


def sentence_at(text: str, pos: int) -> str:
    start = max(text.rfind(".", 0, pos), text.rfind("。", 0, pos),
                text.rfind("!", 0, pos), text.rfind("?", 0, pos)) + 1
    ends = [i for i in (text.find(".", pos), text.find("。", pos),
                        text.find("!", pos), text.find("?", pos)) if i != -1]
    end = min(ends) + 1 if ends else len(text)
    return norm_ws(text[start:end])


# ---------------------------------------------------------------------------
# citation markers
# ---------------------------------------------------------------------------

NUM_MARK = re.compile(r"\[(\d+(?:\s*[-,–]\s*\d+)*)\]")
LATEX_MARK = re.compile(r"\\(?:cite|citep|citet|parencite|textcite)\s*\{([^}]+)\}")
AY_PART = re.compile(r"([A-Z][A-Za-z\-']+)(?:\s+et\s+al\.)?,?\s*((?:19|20)\d{2})[a-z]?")
AY_MARK = re.compile(r"\(([^()]*?(?:19|20)\d{2}[a-z]?[^()]*)\)")


def parse_number_list(s: str) -> list[int]:
    nums = []
    for part in s.split(","):
        part = part.strip()
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            nums.extend(range(min(a, b), max(a, b) + 1))
        elif part.isdigit():
            nums.append(int(part))
    return sorted(set(nums))


def extract_citations(text: str) -> list[dict]:
    out = []
    for m in NUM_MARK.finditer(text):
        nums = parse_number_list(m.group(1))
        if nums:
            out.append({"raw": m.group(0), "kind": "numeric", "numbers": nums,
                        "start": m.start(), "end": m.end()})
    for m in LATEX_MARK.finditer(text):
        keys = [k.strip() for k in m.group(1).split(",") if k.strip()]
        if keys:
            out.append({"raw": m.group(0), "kind": "latex", "keys": keys,
                        "start": m.start(), "end": m.end()})
    for m in AY_MARK.finditer(text):
        inner = m.group(1)
        if not re.search(r"(?:19|20)\d{2}", inner):
            continue
        parts = []
        for chunk in re.split(r";", inner):
            pm = AY_PART.search(chunk)
            if pm:
                parts.append({"author": pm.group(1), "year": int(pm.group(2))})
        if parts:
            out.append({"raw": m.group(0), "kind": "author_year", "author_year": parts,
                        "start": m.start(), "end": m.end()})
    out.sort(key=lambda c: c["start"])
    # drop overlapping author-year matches inside numeric markers
    filtered = []
    for c in out:
        if any(not (c["end"] <= o["start"] or c["start"] >= o["end"]) and c is not o for o in filtered):
            continue
        filtered.append(c)
    return filtered


# ---------------------------------------------------------------------------
# normalization
# ---------------------------------------------------------------------------

def norm_doi(s: str) -> str:
    s = norm_ws(s).lower()
    s = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", s)
    return s.strip().rstrip(".,;)")


def norm_title(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"[^\w\u4e00-\u9fff]+", " ", s)
    return norm_ws(s)


def title_sim(a: str, b: str) -> float:
    return SequenceMatcher(None, norm_title(a), norm_title(b)).ratio()


def first_surname(rec: dict) -> str:
    authors = rec.get("authors") or []
    if not authors:
        return ""
    a = authors[0]
    if isinstance(a, dict):
        return (a.get("family") or a.get("raw") or "").split()[0].strip(" ,.")
    return str(a).split(",")[0].split()[0].strip(" ,.")


def author_surnames(rec: dict) -> set[str]:
    out = set()
    for a in rec.get("authors") or []:
        if isinstance(a, dict):
            fam = a.get("family") or ""
            if fam:
                out.add(fam.lower())
        else:
            out.add(str(a).split(",")[0].split()[0].strip(" ,.").lower())
    return out


def field_count(rec: dict) -> int:
    keys = ("title", "authors", "year", "journal", "volume", "issue", "pages", "doi", "type")
    return sum(1 for k in keys if rec.get(k))


def year_of(rec: dict) -> int | None:
    y = rec.get("year")
    if isinstance(y, int):
        return y
    m = YEAR_RE.search(str(y or ""))
    return int(m.group(0)) if m else None
