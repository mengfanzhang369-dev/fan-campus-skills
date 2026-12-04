#!/usr/bin/env python3
"""Anchor completeness + resolution check for structured reading notes.

Two levels of checking:

1. presence  — every outline entry, every required card field and every note
   carries a non-empty anchor (at least a section).
2. resolution — each anchor's (section, paragraph, page) actually points into
   the source material: the section is detected, the paragraph index is within
   the section, and the page (when the material is a PDF) is in range.

Read-only: writes ``anchor_report.json`` and prints a summary. It never edits
the notes, so a failure is a signal to fix the notes, not a data loss.

Usage:
    python3 check_anchors.py --notes notes.json --material paper.txt --out OUTDIR
    python3 check_anchors.py --notes notes.json --material paper.pdf --out OUTDIR
    python3 check_anchors.py --notes notes.json --material paper.txt --out OUTDIR --locate o3
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CARD_KEYS = ["research_question", "data", "methods", "findings", "conclusions", "limitations"]
SECTION_RE = re.compile(
    r"^(?:\d+[\.\)]\s*)?(abstract|background|introduction|related work|methods?|"
    r"materials?(?:\s+and\s+methods)?|results?|discussion|conclusions?|limitations?|"
    r"references?|acknowledg?e?ments?|appendix)\b", re.I)


def read_material(path: str) -> tuple[str, int | None]:
    """Return (text, page_count). page_count is None for text/unknown, N for PDF."""
    if not path or not Path(path).exists():
        return "", 0
    if path.lower().endswith(".pdf"):
        try:
            proc = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", path, "-"],
                                  capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                return "", 0
            pages = None
            try:
                info = subprocess.run(["pdfinfo", path], capture_output=True,
                                      text=True, timeout=30).stdout
                m = re.search(r"^Pages:\s+(\d+)$", info, re.M)
                pages = int(m.group(1)) if m else None
            except Exception:
                pages = None
            return proc.stdout, pages
        except Exception:
            return "", 0
    try:
        return Path(path).read_text(encoding="utf-8"), None
    except Exception:
        return "", 0


def _is_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 60:
        return False
    if SECTION_RE.match(s):
        return True
    if s.isupper():
        return True
    # Title-case heading: no sentence punctuation, at least one word with a
    # capital letter, and not ending with a normal sentence stop.
    if re.search(r"[.!?;:,]$", s):
        return False
    words = s.split()
    return bool(words) and any(w[0].isupper() for w in words) and len(words) <= 8


def detect_sections(text: str) -> list[dict]:
    """Split ``text`` into ordered sections, each with its paragraph list."""
    sections: list[dict] = []
    lines = text.split("\n")
    cur: dict | None = None
    buf: list[str] = []

    def flush():
        if cur is None:
            return
        body = "\n".join(buf).strip()
        paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        if paras:
            cur["paragraphs"] = paras
        sections.append(cur)

    for raw in lines:
        if _is_heading(raw):
            flush()
            cur = {"name": raw.strip(), "paragraphs": []}
            buf = []
        else:
            buf.append(raw)
    flush()
    return sections


def _norm(name: str) -> str:
    return re.sub(r"\W+", " ", name or "").strip().lower()


def _section_match(anchor_name: str, detected: str) -> bool:
    a, d = _norm(anchor_name), _norm(detected)
    if not a or not d:
        return False
    if a == d:
        return True
    # "Materials and Methods" vs "Methods", "Results and Discussion" vs "Results"
    return (len(a) >= 5 and (a in d or d in a))


def resolve_anchor(anchor, sections: list[dict], page_count: int | None) -> tuple[str, str | None]:
    """Return (status, resolved_paragraph_text)."""
    if not isinstance(anchor, dict) or not str(anchor.get("section", "")).strip():
        return "missing", None
    name = str(anchor["section"])
    matched = next((s for s in sections if _section_match(name, s["name"])), None)
    if matched is None:
        return "section_missing", None
    para = anchor.get("paragraph")
    if para is None:
        return "section_only", None
    try:
        idx = int(para) - 1
    except (TypeError, ValueError):
        return "paragraph_invalid", None
    if idx < 0 or idx >= len(matched.get("paragraphs", [])):
        return "paragraph_out_of_range", None
    if page_count and anchor.get("page"):
        try:
            pg = int(anchor["page"])
            if pg < 1 or pg > page_count:
                return "page_out_of_range", matched["paragraphs"][idx]
        except (TypeError, ValueError):
            return "page_invalid", matched["paragraphs"][idx]
    return "ok", matched["paragraphs"][idx]


def _iter_anchored(notes: dict):
    """Yield (label, anchor) for every anchor-bearing item."""
    for o in notes.get("outline", []):
        yield (f"outline:{o.get('id', '?')}", o.get("anchor"))
    card = notes.get("card", {}) or {}
    for k in CARD_KEYS:
        v = card.get(k)
        if isinstance(v, list):
            for i, item in enumerate(v):
                yield (f"card:{k}[{i}]", (item or {}).get("anchor"))
        elif isinstance(v, dict):
            yield (f"card:{k}", v.get("anchor"))
    for n in notes.get("notes", []):
        yield (f"note:{n.get('id', '?')}", n.get("anchor"))


def check(notes: dict, sections: list[dict] | None = None,
          page_count: int | None = None) -> dict:
    # presence
    unanchored_outline = [o.get("id", "?") for o in notes.get("outline", [])
                          if not (isinstance(o.get("anchor"), dict)
                                  and str(o.get("anchor", {}).get("section", "")).strip())]
    unanchored_notes = [n.get("id", "?") for n in notes.get("notes", [])
                        if not (isinstance(n.get("anchor"), dict)
                                and str(n.get("anchor", {}).get("section", "")).strip())]
    card = notes.get("card", {}) or {}
    missing_card = [k for k in CARD_KEYS if k not in card or not card[k]]
    unanchored_card = []
    for k in CARD_KEYS:
        v = card.get(k)
        if isinstance(v, list):
            for i, item in enumerate(v):
                a = (item or {}).get("anchor")
                if not (isinstance(a, dict) and str(a.get("section", "")).strip()):
                    unanchored_card.append(f"{k}[{i}]")
        elif isinstance(v, dict):
            a = v.get("anchor")
            if not (isinstance(a, dict) and str(a.get("section", "")).strip()):
                unanchored_card.append(k)

    presence_ok = not (unanchored_outline or unanchored_notes or missing_card or unanchored_card)

    # resolution (only when material was provided)
    resolution = None
    if sections is not None:
        resolved = unresolved = 0
        per_item = []
        for label, anchor in _iter_anchored(notes):
            status, text = resolve_anchor(anchor, sections, page_count)
            per_item.append({"item": label, "status": status, "anchor": anchor})
            if status in ("ok", "section_only"):
                resolved += 1
            else:
                unresolved += 1
        total = resolved + unresolved
        resolution = {
            "resolved": resolved, "unresolved": unresolved,
            "anchor_verified": round(resolved / total, 4) if total else None,
            "section_count": len(sections),
            "per_item": per_item,
        }

    ok = presence_ok and (resolution is None or resolution["unresolved"] == 0)
    return {
        "status": "PASS" if ok else "FAIL",
        "ok": ok,
        "missing_card_fields": missing_card,
        "unanchored_outline": unanchored_outline,
        "unanchored_card": unanchored_card,
        "unanchored_notes": unanchored_notes,
        "counts": {"outline": len(notes.get("outline", [])),
                   "notes": len(notes.get("notes", []))},
        "resolution": resolution,
        "note": "anchor presence is always checked; resolution (section/paragraph/page "
                "must exist in the material) is checked when --material is supplied.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check anchor completeness and resolution of reading notes.")
    ap.add_argument("--notes", required=True)
    ap.add_argument("--material", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--locate", default="", help="print the resolved source text for an outline/note id")
    args = ap.parse_args(argv)

    data = json.loads(Path(args.notes).read_text(encoding="utf-8"))
    sections = None
    page_count = None
    if args.material and Path(args.material).exists():
        text, page_count = read_material(args.material)
        if text.strip():
            sections = detect_sections(text)
        else:
            sections = None

    if args.locate and sections is not None:
        for label, anchor in _iter_anchored(data):
            if args.locate in label:
                status, para = resolve_anchor(anchor, sections, page_count)
                print(f"{label}: {status}")
                print(f"  anchor: {json.dumps(anchor, ensure_ascii=False)}")
                if para:
                    print(f"  source: {para}")
                return 0 if status in ("ok", "section_only") else 1
        print(f"no item matching {args.locate!r}", file=sys.stderr)
        return 1

    report = check(data, sections, page_count)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "anchor_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {"status": report["status"], "ok": report["ok"],
               "missing_card_fields": report["missing_card_fields"],
               "unanchored_notes": report["unanchored_notes"],
               "anchor_verified": report["resolution"]["anchor_verified"] if report["resolution"] else None}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
