#!/usr/bin/env python3
"""Extract candidate terminology from the segmented source.

Outputs are candidates, not a finished glossary: the target column is empty and
must be filled by the translator. This keeps term selection transparent and
prevents the script from inventing translations.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")
ACRONYM = re.compile(r"\b[A-Z]{2,6}\b")
EXPANSION = re.compile(r"\b([A-Za-z][A-Za-z0-9-]+(?:\s+[A-Za-z0-9-]+){1,5})\s*"
                       r"\(([A-Z]{2,6}|[A-Za-z]+[A-Z][A-Za-z0-9]*)\)")
PRIORITY = {"abbreviation": 0, "acronym": 1, "expansion": 2, "term": 3, "phrase": 4}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=100)
    args = ap.parse_args()
    segments = C.read_json(os.path.join(args.extraction, "segments.json"), [])
    agg: dict[str, dict] = {}

    def add(term: str, page: int, category: str, expansion: str = "") -> None:
        term = C.norm_ws(term)
        if len(term) < 3:
            return
        key = term.lower()
        row = agg.setdefault(key, {"term": term, "count": 0, "pages": set(),
                                   "category": category, "expansion": ""})
        row["count"] += 1
        row["pages"].add(page)
        if PRIORITY.get(category, 9) < PRIORITY.get(row["category"], 9):
            row["category"] = category
        if expansion and not row["expansion"]:
            row["expansion"] = expansion

    for seg in segments:
        text = seg["text"]
        for m in EXPANSION.finditer(text):
            full, abbr = C.norm_ws(m.group(1)), m.group(2)
            add(full, seg["page"], "expansion", abbr)
            add(abbr, seg["page"], "abbreviation", full)
        for m in ACRONYM.finditer(text):
            add(m.group(0), seg["page"], "acronym")
        words = WORD.findall(text)
        for w in words:
            if len(w) >= 4 and w.lower() not in C.STOP and re.search(r"[A-Za-z]", w):
                add(w, seg["page"], "term")
        for n in (2, 3, 4):
            for i in range(len(words) - n + 1):
                gram = words[i:i+n]
                low = [w.lower() for w in gram]
                if any(w in C.STOP for w in low):
                    continue
                if not any(re.search(r"[A-Za-z]", w) for w in gram):
                    continue
                add(" ".join(gram), seg["page"], "phrase")

    rows = []
    for row in agg.values():
        if row["count"] < 2:
            continue
        rows.append({"term": row["term"], "count": row["count"],
                     "pages": ",".join(str(p) for p in sorted(row["pages"])),
                     "category": row["category"], "suggested_target": "",
                     "note": "", "expansion": row["expansion"]})
    rows.sort(key=lambda r: (-r["count"], PRIORITY.get(r["category"], 9), -len(r["term"])))
    rows = rows[:args.top]
    os.makedirs(args.out, exist_ok=True)
    header = ["term", "count", "pages", "category", "suggested_target", "note", "expansion"]
    for name in ("terms_candidates.tsv", "glossary_seed.tsv"):
        with open(os.path.join(args.out, name), "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=header, delimiter="\t")
            w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} term candidates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
