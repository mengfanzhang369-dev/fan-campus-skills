#!/usr/bin/env python3
"""Compare a baseline and a Skill run on the same manuscript/library.

The official comparison is platform-generated; this script only tabulates two
existing validation reports. It never invents a baseline.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

METRICS = ["citation_resolution", "numbering_integrity", "metadata_completeness", "claim_support"]


def load(path: str) -> dict:
    d = C.read_json(path, {}) or {}
    rates = d.get("rates") or (d.get("validation") or {}).get("rates") or {}
    return {**{k: float(rates.get(k, 0) or 0) for k in METRICS},
            "missing": int(d.get("missing_count", 0) or 0),
            "ambiguous": int(d.get("ambiguous_count", 0) or 0),
            "references": int(d.get("assigned_numbers", 0) or 0)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    b, s = load(args.base), load(args.skill)
    rows = []
    for m in METRICS:
        rows.append({"metric": m, "base": b[m], "skill": s[m], "delta": round(s[m] - b[m], 4)})
    result = {"metrics": rows, "base_missing": b["missing"], "skill_missing": s["missing"],
              "base_ambiguous": b["ambiguous"], "skill_ambiguous": s["ambiguous"],
              "note": "local comparison of existing runs; official comparison and scores are platform-generated"}
    C.write_json(args.out, result)
    lines = ["# Baseline vs Skill", "", "| metric | base | skill | delta |", "| --- | --- | --- | --- |"]
    for r in rows:
        lines.append(f"| {r['metric']} | {r['base']:.4f} | {r['skill']:.4f} | {r['delta']:+.4f} |")
    lines += ["", "Local comparison only; official results are platform-generated."]
    with open(os.path.splitext(args.out)[0] + ".md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
