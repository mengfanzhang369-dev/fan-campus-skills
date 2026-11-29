#!/usr/bin/env python3
"""Shared helpers for the nanopublication pipeline.

Everything here is deterministic and offline. It never invents paper metadata,
evidence spans or scientific facts.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any

# ---------------------------------------------------------------------------
# text normalisation and sentence splitting
# ---------------------------------------------------------------------------

def norm_ws(s: str) -> str:
    """Collapse every whitespace run to one space; used for robust span matching."""
    return re.sub(r"\s+", " ", s or "").strip()


def strip_control(s: str) -> str:
    return "".join(ch if (ch == "\n" or ch == "\t" or ord(ch) >= 32) else " " for ch in s)


_ABBREV = ("al", "eg", "ie", "cf", "vs", "fig", "eq", "ref", "etc", "dr", "prof",
           "approx", "vol", "pp", "no", "sec", "et")


def split_sentences(text: str) -> list[tuple[str, int, int]]:
    """Split into sentences, returning (sentence, start, end) char offsets.

    Sentence boundaries are `.!?` followed by whitespace and a capital, digit,
    quote or opening bracket. A known abbreviation before the period, or an
    initial such as "J.", is not treated as a boundary.
    """
    text = strip_control(text)
    out: list[tuple[str, int, int]] = []
    pos = 0
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“(])", text):
        boundary = m.end() - 1  # index of whitespace right after punctuation
        before = text[max(0, m.start() - 8):m.start()]
        pm = re.search(r"([A-Za-z]+)\.\s*$", before)
        if pm:
            token = pm.group(1).lower()
            # a single letter counts as an initial only when it stands alone
            # (preceded by whitespace); "mol/L." is a unit, not an initial
            is_initial = len(token) == 1 and (pm.start() == 0 or before[pm.start() - 1].isspace())
            if token in _ABBREV or is_initial:
                continue
        sent = text[pos:boundary + 1]
        if sent.strip():
            out.append((sent.strip(), pos, boundary + 1))
        pos = m.end()
    tail = text[pos:]
    if tail.strip():
        out.append((tail.strip(), pos, len(text)))
    return out


# ---------------------------------------------------------------------------
# files and case input
# ---------------------------------------------------------------------------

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


def _walk_values(node: Any) -> list[tuple[str, Any]]:
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            out.append((str(k), v)); out.extend(_walk_values(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(_walk_values(v))
    return out


def find_materials(case: dict, base: str) -> tuple[list[str], dict[str, str]]:
    """Find PDF/text materials and any metadata supplied by case.json.

    Case keys are only hints; actual existing files win. Nothing is invented.
    """
    pdfs: list[str] = []
    texts: list[str] = []
    hints: dict[str, str] = {}
    for key, value in _walk_values(case):
        if not isinstance(value, str):
            continue
        candidates = [value, os.path.join(base, value), os.path.join("/input", value),
                      os.path.join(base, os.path.basename(value))]
        for cand in candidates:
            if os.path.isfile(cand):
                hints[os.path.abspath(cand)] = key
    for cur, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "build", "output", "outputs"}]
        for name in files:
            p = os.path.abspath(os.path.join(cur, name))
            ext = os.path.splitext(name)[1].lower()
            if ext == ".pdf":
                pdfs.append(p)
            elif ext in {".txt", ".md", ".markdown", ".tex", ".jsonl"}:
                texts.append(p)
    pdfs = sorted(set(pdfs), key=lambda p: hints.get(p, ""))
    texts = sorted(set(texts), key=lambda p: hints.get(p, ""))
    # prefer an explicitly referenced PDF over an incidental one
    if pdfs:
        referenced = [p for p in pdfs if hints.get(p) and "pdf" in hints[p].lower()]
        if referenced:
            pdfs = referenced + [p for p in pdfs if p not in referenced]
    return pdfs + texts, hints


def paper_metadata(case: dict) -> dict[str, Any]:
    """Read paper metadata if case.json provides it; otherwise null, never guessed."""
    c = case or {}
    meta = c.get("metadata") or c.get("paper") or {}
    if not isinstance(meta, dict):
        meta = {}
    title = c.get("title") or meta.get("title")
    authors = c.get("authors") or meta.get("authors") or meta.get("author")
    if isinstance(authors, str):
        authors = [a.strip() for a in re.split(r"[;,]", authors) if a.strip()]
    year = c.get("year") or meta.get("year")
    doi = c.get("doi") or meta.get("doi") or meta.get("DOI")
    venue = c.get("venue") or meta.get("venue") or meta.get("journal")
    version = c.get("version") or meta.get("version") or "1.0"
    return {
        "title": title or None,
        "authors": authors or [],
        "year": year or None,
        "doi": (str(doi) if doi else None),
        "venue": venue or None,
        "version": version,
        "metadata_source": "case_json" if any([title, authors, year, doi, venue]) else "unknown",
    }


# ---------------------------------------------------------------------------
# PDF text extraction
# ---------------------------------------------------------------------------

def pdftotext_page(pdf: str, page: int) -> str:
    """Extract one 1-based page as layout text. Returns '' on any failure."""
    if not _which("pdftotext"):
        return ""
    try:
        proc = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page),
                               "-layout", "-enc", "UTF-8", pdf, "-"],
                              capture_output=True, timeout=60, errors="replace")
        return proc.stdout if isinstance(proc.stdout, str) else proc.stdout.decode("utf-8", "replace")
    except Exception:
        return ""


def _which(cmd: str) -> bool:
    import shutil
    return shutil.which(cmd) is not None


def pdf_page_count(pdf: str) -> int:
    if not _which("pdfinfo"):
        return 0
    try:
        out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"^Pages:\s*(\d+)", out, re.M)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def render_pages(pdf: str, out_dir: str, pages: list[int], dpi: int = 140) -> list[str]:
    if not _which("pdftoppm"):
        return []
    os.makedirs(out_dir, exist_ok=True)
    out = []
    for p in pages:
        try:
            subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", str(p), "-l", str(p),
                            pdf, os.path.join(out_dir, f"page-{p:03d}")],
                           check=True, capture_output=True, timeout=120)
            f = os.path.join(out_dir, f"page-{p:03d}-{p}.png")
            if os.path.exists(f):
                out.append(f)
        except Exception:
            continue
    return sorted(out)


# ---------------------------------------------------------------------------
# relation controlled vocabulary
# ---------------------------------------------------------------------------

def load_relations(path: str | None = None) -> dict[str, dict[str, Any]]:
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "reference", "relations.txt")
    rels: dict[str, dict[str, Any]] = {}
    if not os.path.isfile(path):
        return rels
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            label, patterns, desc = parts[0], parts[1], parts[2]
            rels[label] = {"label": label,
                           "patterns": [p.strip() for p in patterns.split("|") if p.strip()],
                           "description": desc}
    return rels


_RELATION_CACHE: dict[str, dict[str, Any]] = {}


def map_relation(predicate_text: str) -> tuple[str, str, bool]:
    """Return (relation_label, reason, mapped). Unknown maps to 'related_to'."""
    if not _RELATION_CACHE:
        _RELATION_CACHE.update(load_relations())
    p = norm_ws(predicate_text).lower()
    for label, info in _RELATION_CACHE.items():
        for pat in info["patterns"]:
            if re.search(r"\b" + re.escape(pat) + r"\b", p):
                return label, f"matched pattern {pat!r}", True
    return "related_to", "no controlled-vocabulary pattern matched", False


def relation_iri(label: str) -> str:
    return f"http://purl.org/np/relation/{label}"


# ---------------------------------------------------------------------------
# identifiers
# ---------------------------------------------------------------------------

def slug(s: str, limit: int = 48) -> str:
    s = norm_ws(s).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:limit] or "entity"


def entity_iri(case_id: str, assertion_id: str, side: str, text: str) -> str:
    return f"http://purl.org/np/local/{slug(case_id)}/{assertion_id}/{side}/{slug(text)}"


if __name__ == "__main__":
    print("npcommon loaded:", len(load_relations()), "relations")
