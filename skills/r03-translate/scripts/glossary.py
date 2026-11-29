#!/usr/bin/env python3
"""Validate and lock a bilingual glossary.

    python3 scripts/glossary.py --glossary work/glossary.txt --out work/glossary.json

The glossary is the single source of truth for terminology. A source term may
appear once and must have exactly one non-empty target. Duplicate entries with
different targets are errors, because they make consistency impossible.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def read_tsv(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(4096); fh.seek(0)
        delim = "\t" if sample.count("\t") >= sample.count(",") else ","
        return list(csv.DictReader(fh, delimiter=delim))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--glossary", required=True)
    ap.add_argument("--out", default="work/glossary.json")
    ap.add_argument("--allow-empty", action="store_true")
    args = ap.parse_args()
    rows = read_tsv(args.glossary)
    errors, warnings, entries = [], [], []
    seen: dict[str, dict] = {}
    for i, row in enumerate(rows, start=2):
        src = C.norm_ws(row.get("source") or row.get("term") or row.get("src") or "")
        tgt = C.norm_ws(row.get("target") or row.get("suggested_target") or row.get("translation") or "")
        cat = C.norm_ws(row.get("category") or row.get("type") or "term")
        note = C.norm_ws(row.get("note") or row.get("notes") or "")
        if not src and not tgt:
            continue
        if not src:
            errors.append({"line": i, "error": "source_empty"}); continue
        if not tgt:
            errors.append({"line": i, "error": "target_empty", "source": src}); continue
        key = src.lower()
        if key in seen:
            if seen[key]["target"] != tgt:
                errors.append({"line": i, "error": "conflicting_target", "source": src,
                               "first": seen[key]["target"], "second": tgt})
            continue
        if len(src.split()) >= 2 and src.lower() == tgt.lower():
            warnings.append({"line": i, "warning": "target_equals_source", "source": src})
        entry = {"source": src, "target": tgt, "category": cat, "note": note}
        seen[key] = entry
        entries.append(entry)
    if not entries and not args.allow_empty:
        errors.append({"error": "glossary_empty"})
    result = {"version": "1.0", "entry_count": len(entries),
              "entries": entries, "errors": errors, "warnings": warnings,
              "error_count": len(errors), "warning_count": len(warnings),
              "status": "success" if not errors else "failed"}
    C.write_json(args.out, result)
    print(json.dumps({k: result[k] for k in ("status", "entry_count", "error_count", "warning_count")},
                     ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
