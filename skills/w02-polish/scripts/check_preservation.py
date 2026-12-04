#!/usr/bin/env python3
"""Preservation check for academic language polishing.

Compares an original text with its polished revision and reports whether
numbers, citation markers, figure/table references, hedge words and
negations were preserved. Read-only: writes a JSON report, edits nothing.

Usage:
    python3 check_preservation.py --original orig.txt --revised rev.txt --out OUTDIR
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?%?")
CITATION_RE = re.compile(r"\[\s*\d+(?:\s*[-,–]\s*\d+)*\s*\]")
FIGTAB_RE = re.compile(r"\b(?:Fig(?:ure)?\.?|Table)\s*\d+[A-Za-z]?\b", re.I)
HEDGES = ["may", "might", "could", "suggest", "suggests", "suggested",
          "possibly", "perhaps", "likely", "appears", "seems", "tend", "tends"]
NEGATIONS = ["not", "no", "never", "none", "neither", "nor", "without",
             "unless", "except", "only"]


def _count(words: list[str], text: str) -> dict[str, int]:
    return {w: len(re.findall(r"\b" + re.escape(w) + r"\b", text, re.I)) for w in words}


def extract(text: str) -> dict:
    return {
        "numbers": sorted({m.replace(" ", "") for m in NUMBER_RE.findall(text)}),
        "citations": sorted({re.sub(r"\s+", "", m) for m in CITATION_RE.findall(text)}),
        "figure_tables": sorted({re.sub(r"\s+", " ", m).lower() for m in FIGTAB_RE.findall(text)}),
        "hedges": _count(HEDGES, text),
        "negations": _count(NEGATIONS, text),
    }


def compare(original: str, revised: str) -> dict:
    o = extract(original)
    r = extract(revised)
    missing = {
        "numbers": [x for x in o["numbers"] if x not in r["numbers"]],
        "citations": [x for x in o["citations"] if x not in r["citations"]],
        "figure_tables": [x for x in o["figure_tables"] if x not in r["figure_tables"]],
        "hedges": {k: v for k, v in o["hedges"].items() if v > 0 and r["hedges"].get(k, 0) < v},
        "negations": {k: v for k, v in o["negations"].items() if v > 0 and r["negations"].get(k, 0) < v},
    }
    ok = not any(missing.values())
    return {
        "status": "PASS" if ok else "FAIL",
        "ok": ok,
        "original_counts": {"numbers": len(o["numbers"]), "citations": len(o["citations"]),
                            "figure_tables": len(o["figure_tables"])},
        "revised_counts": {"numbers": len(r["numbers"]), "citations": len(r["citations"]),
                           "figure_tables": len(r["figure_tables"])},
        "missing": missing,
        "note": "Heuristic check only; numbers/citations/hedges that vanish are flagged, "
                "but a human must still confirm meaning and hedging strength.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check preservation of numbers/citations/hedges.")
    ap.add_argument("--original", required=True)
    ap.add_argument("--revised", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    original = Path(args.original).read_text(encoding="utf-8", errors="replace")
    revised = Path(args.revised).read_text(encoding="utf-8", errors="replace")
    report = compare(original, revised)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "preservation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "ok": report["ok"],
                      "missing": report["missing"]}, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
