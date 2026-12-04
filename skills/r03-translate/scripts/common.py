#!/usr/bin/env python3
"""Shared deterministic helpers for the bilingual translation pipeline."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from typing import Any

STOP = {"the", "and", "for", "with", "that", "this", "these", "those", "from",
        "into", "using", "were", "was", "are", "has", "have", "had", "not",
        "but", "than", "after", "before", "over", "under", "between", "during",
        "also", "such", "which", "their", "there", "they", "can", "may",
        "of", "in", "to", "on", "by", "as", "at", "or", "an", "be", "is",
        "been", "being", "it", "its", "who", "whom", "whose", "then", "so",
        "will", "would", "should", "could", "do", "does", "did", "we", "our",
        "he", "she", "his", "her", "them", "more", "less", "however",
        "therefore", "among", "across", "per", "via", "both", "each", "other"}

NEG_EN = re.compile(r"\b(not|no|never|neither|nor|without|absence|absent|failed to|fail to|cannot|did not|does not|do not)\b", re.I)
NEG_ZH = re.compile(r"(不|未|无|没有|并非|非|缺乏|不能|无法|否认|阴性)")
HEDGE_EN = re.compile(r"\b(may|might|could|suggest|suggests|suggested|appears?|likely|possibly|potential(?:ly)?)\b", re.I)
ASSERT_ZH = re.compile(r"(证明|证实|确定|必然|肯定)")


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def strip_control(s: str) -> str:
    return "".join(ch if (ch in "\n\t" or ord(ch) >= 32) else " " for ch in s)


_ABBREV = ("al", "eg", "ie", "cf", "vs", "fig", "eq", "ref", "etc", "dr", "prof",
           "approx", "vol", "pp", "no", "sec", "et", "inc", "ltd")


def split_sentences(text: str) -> list[str]:
    text = strip_control(text)
    out = []
    pos = 0
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“(])", text):
        before = text[max(0, m.start() - 8):m.start()]
        pm = re.search(r"([A-Za-z]+)\.\s*$", before)
        if pm:
            token = pm.group(1).lower()
            is_initial = len(token) == 1 and (pm.start() == 0 or before[pm.start() - 1].isspace())
            if token in _ABBREV or is_initial:
                continue
        out.append(text[pos:m.end() - 1].strip())
        pos = m.end()
    if text[pos:].strip():
        out.append(text[pos:].strip())
    return [s for s in out if s]


def sentence_spans(text: str) -> list[dict]:
    """Sentence boundaries with character offsets inside ``text``.

    Same boundary rules as :func:`split_sentences`, but every span keeps its
    [start, end) offsets so a reader can cut the exact sentence out of the
    source page text and compare it with what the report shows.
    """
    raw = strip_control(text or "")
    spans: list[dict] = []

    def push(a: int, b: int) -> None:
        chunk = raw[a:b]
        lead = len(chunk) - len(chunk.lstrip())
        body = chunk.strip()
        if body:
            start = a + lead
            spans.append({"i": len(spans) + 1, "start": start,
                          "end": start + len(body), "text": body})

    start = 0
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“(])", raw):
        before = raw[max(0, m.start() - 8):m.start()]
        pm = re.search(r"([A-Za-z]+)\.\s*$", before)
        if pm:
            token = pm.group(1).lower()
            is_initial = len(token) == 1 and (pm.start() == 0 or before[pm.start() - 1].isspace())
            if token in _ABBREV or is_initial:
                continue
        push(start, m.start())
        start = m.end()
    push(start, len(raw))
    return spans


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


_NON_MATERIAL = {"task.md", "task.txt", "readme.md", "skill.md", "case.json"}


def find_materials(case: dict, base: str) -> tuple[list[str], dict[str, str]]:
    hints: dict[str, str] = {}
    for key, value in _walk_values(case):
        if not isinstance(value, str):
            continue
        for cand in (value, os.path.join(base, value), os.path.join("/input", value),
                     os.path.join(base, os.path.basename(value))):
            if os.path.isfile(cand):
                hints[os.path.abspath(cand)] = key
    pdfs, texts = [], []
    for cur, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "output", "outputs", "build"}]
        for name in files:
            if name.lower() in _NON_MATERIAL:
                continue
            p = os.path.abspath(os.path.join(cur, name))
            ext = os.path.splitext(name)[1].lower()
            if ext == ".pdf":
                pdfs.append(p)
            elif ext in {".txt", ".md", ".markdown", ".tex", ".jsonl"}:
                texts.append(p)
    # A material the case names explicitly is the source even when it lives
    # outside the case directory; walking the directory alone would miss it and
    # silently fall back to whatever text file happens to be nearby.
    named = sorted(hints)
    named_pdf = [p for p in named if p.lower().endswith(".pdf")]
    named_text = [p for p in named if p not in named_pdf]
    pdfs = named_pdf + sorted(set(pdfs) - set(named), key=lambda p: hints.get(p, ""))
    texts = named_text + sorted(set(texts) - set(named), key=lambda p: hints.get(p, ""))
    return pdfs + texts, hints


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
        "source_lang": c.get("source_lang") or c.get("source_language") or "en",
        "target_lang": c.get("target_lang") or c.get("target_language") or "zh",
        "metadata_source": "case_json" if any([c.get("title"), authors, c.get("year"), c.get("doi")]) else "unknown",
    }


# ---------------------------------------------------------------------------
# PDF extraction: column-aware blocks, fallback to page text
# ---------------------------------------------------------------------------

def pdf_page_count(pdf: str) -> int:
    if not _which("pdfinfo"):
        return 0
    try:
        out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"^Pages:\s*(\d+)", out, re.M)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def _bbox_pages(pdf: str) -> list[dict]:
    """Parse pdftotext -bbox-layout into pages/blocks. Returns [] on failure."""
    if not _which("pdftotext"):
        return []
    try:
        proc = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", pdf, "-"],
                              capture_output=True, timeout=120, errors="replace")
        xml = proc.stdout if isinstance(proc.stdout, str) else proc.stdout.decode("utf-8", "replace")
    except Exception:
        return []
    if "<page" not in xml:
        return []
    pages = []
    for pm in re.finditer(r"<page\b([^>]*)>(.*?)</page>", xml, re.S):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', pm.group(1)))
        try:
            w = float(attrs.get("width", "0")); h = float(attrs.get("height", "0"))
        except Exception:
            w = h = 0.0
        blocks = []
        for bm in re.finditer(r"<block\b([^>]*)>(.*?)</block>", pm.group(2), re.S):
            ba = dict(re.findall(r'(\w+)="([^"]*)"', bm.group(1)))
            try:
                x0 = float(ba.get("xMin", "0")); y0 = float(ba.get("yMin", "0"))
                x1 = float(ba.get("xMax", "0")); y1 = float(ba.get("yMax", "0"))
            except Exception:
                x0 = y0 = x1 = y1 = 0.0
            lines = []
            for lm in re.finditer(r"<line\b[^>]*>(.*?)</line>", bm.group(2), re.S):
                words = [re.sub(r"<[^>]+>", "", wm.group(1)) for wm in
                         re.finditer(r"<word\b[^>]*>(.*?)</word>", lm.group(1), re.S)]
                words = [re.sub(r"\s+", " ", w).strip() for w in words if w.strip()]
                if words:
                    lines.append(" ".join(words))
            text = "\n".join(lines).strip()
            if text:
                blocks.append({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "text": text})
        pages.append({"width": w, "height": h, "blocks": blocks})
    return pages


def order_blocks(blocks: list[dict], page_width: float, page_height: float = 0) -> list[dict]:
    """Order blocks column-aware: headers, left/right columns in bands, footers.

    Full-width blocks in the body act as separators. Full-width blocks near the
    top are headers; near the bottom they are footers and must stay last,
    otherwise a page number would be emitted before the right column.
    """
    if not blocks:
        return []
    blocks = sorted(blocks, key=lambda b: (b["y0"], b["x0"]))
    if page_width <= 0:
        return blocks
    full = lambda b: (b["x1"] - b["x0"]) >= page_width * 0.62 or \
                     (b["x0"] < page_width * 0.12 and b["x1"] > page_width * 0.88)
    headers, footers, body = [], [], []
    for b in blocks:
        if page_height > 0 and full(b) and b["y1"] < page_height * 0.12:
            headers.append(b)
        elif page_height > 0 and b["y0"] > page_height * 0.88 and (
                full(b) or (b["x1"] - b["x0"]) < page_width * 0.3):
            footers.append(b)
        else:
            body.append(b)
    right = [b for b in body if (b["x0"] + b["x1"]) / 2 > page_width * 0.55
             and (b["x1"] - b["x0"]) < page_width * 0.55]
    if len(right) < 2:
        return sorted(blocks, key=lambda b: (b["y0"], b["x0"]))
    out, left_buf, right_buf = [], [], []

    def flush():
        out.extend(sorted(left_buf, key=lambda b: b["y0"]))
        out.extend(sorted(right_buf, key=lambda b: b["y0"]))
        left_buf.clear(); right_buf.clear()

    for b in body:
        if full(b):
            flush(); out.append(b)
        elif (b["x0"] + b["x1"]) / 2 < page_width / 2:
            left_buf.append(b)
        else:
            right_buf.append(b)
    flush()
    return sorted(headers, key=lambda b: b["y0"]) + out + sorted(footers, key=lambda b: b["y0"])


def page_segments(pdf: str, page: int, mode: str = "bbox", bbox_pages=None) -> list[dict]:
    """Return paragraph blocks for one page, with column and bbox metadata."""
    pages = bbox_pages if bbox_pages is not None else (_bbox_pages(pdf) if mode == "bbox" else [])
    if pages and page <= len(pages):
        pg = pages[page - 1]
        blocks = order_blocks(pg["blocks"], pg["width"], pg["height"])
        out = []
        for i, b in enumerate(blocks, start=1):
            text = b["text"]
            # split a block if it contains blank lines
            parts = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
            for j, part in enumerate(parts, start=1):
                out.append({"page": page, "block": i, "paragraph": j,
                            "column": "full" if (b["x1"] - b["x0"]) >= pg["width"] * 0.62 else
                                      ("left" if (b["x0"] + b["x1"]) / 2 < pg["width"] / 2 else "right"),
                            "x0": b["x0"], "y0": b["y0"], "x1": b["x1"], "y1": b["y1"],
                            "text": norm_ws(part)})
        return out
    # fallback: layout text, blank-line paragraphs
    if not _which("pdftotext"):
        return []
    try:
        proc = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-layout",
                               "-enc", "UTF-8", pdf, "-"], capture_output=True,
                              timeout=60, errors="replace")
        text = proc.stdout if isinstance(proc.stdout, str) else proc.stdout.decode("utf-8", "replace")
    except Exception:
        return []
    out = []
    boundaries = [0] + [m.end() for m in re.finditer(r"\n[ \t]*\n+", text)] + [len(text)]
    idx = 0
    for i in range(len(boundaries) - 1):
        block = text[boundaries[i]:boundaries[i+1]].strip()
        if block:
            idx += 1
            out.append({"page": page, "block": idx, "paragraph": 1, "column": "unknown",
                        "x0": 0, "y0": 0, "x1": 0, "y1": 0, "text": norm_ws(block)})
    return out


def render_pages(pdf: str, out_dir: str, pages: list[int], dpi: int = 130) -> list[str]:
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
# numeric / citation / formula preservation
# ---------------------------------------------------------------------------

NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")
CITATION_PATTERNS = [
    ("bracket", re.compile(r"\[\s*\d+(?:\s*[-,–]\s*\d+)*\s*\]")),
    ("cite", re.compile(r"\\cite[a-zA-Z]*\s*\{[^}]+\}")),
    ("figure", re.compile(r"\b(?:Fig(?:ure)?\.?|图)\s*\d+", re.I)),
    ("table", re.compile(r"\b(?:Table|表)\s*\d+", re.I)),
    ("equation", re.compile(r"\b(?:Eq(?:uation)?\.?|式)\s*\(?\d+\)?", re.I)),
    ("author_year", re.compile(r"\([A-Z][A-Za-z\-]+(?:\s+et al\.)?,?\s*\d{4}\)")),
    ("doi", re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")),
]
FORMULA_PATTERNS = [
    re.compile(r"\$[^$]+\$"),
    re.compile(r"\\\([^)]*\\\)"),
    re.compile(r"\\\[[^\]]*\\\]"),
    re.compile(r"\\begin\{(?:equation|align|gather)\*?\}.*?\\end\{(?:equation|align|gather)\*?\}", re.S),
]
UNIT_RE = re.compile(r"\b(?:mg|kg|g|ml|mL|L|mm|cm|m|μm|um|nm|°C|h|min|s|days?|weeks?|months?|years?)\b")


def digits(s: str) -> list[str]:
    return [re.sub(r"[,\s]", "", x) for x in NUMBER_RE.findall(s or "")]


def citations(s: str) -> list[tuple[str, str]]:
    out = []
    for kind, rx in CITATION_PATTERNS:
        for m in rx.finditer(s or ""):
            out.append((kind, norm_ws(m.group(0))))
    return out


def formulas(s: str) -> list[str]:
    out = []
    for rx in FORMULA_PATTERNS:
        out.extend(m.group(0) for m in rx.finditer(s or ""))
    return out


def term_pattern(term: str) -> re.Pattern:
    parts = [re.escape(p) for p in term.split()]
    return re.compile(r"(?<![A-Za-z0-9])" + r"\s+".join(parts) + r"(?![A-Za-z0-9])", re.I)


def find_terms(text: str, glossary: dict[str, str]) -> list[tuple[str, str]]:
    hits = []
    for src, tgt in glossary.items():
        if src and src.lower() in (text or "").lower():
            # avoid short substring false positives via a word-boundary regex
            if term_pattern(src).search(text or ""):
                hits.append((src, tgt))
    return hits
