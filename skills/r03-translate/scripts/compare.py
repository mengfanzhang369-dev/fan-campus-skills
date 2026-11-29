#!/usr/bin/env python3
"""Compare a baseline run and a Skill run on the same case.

The platform generates the official comparison; this script only turns two
existing result/validation files into a transparent delta table. It never
invents a baseline.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

METRICS = ["coverage", "term_consistency", "number_retention",
           "citation_retention", "negation_retention"]


def load(path: str) -> dict:
    d = C.read_json(path, {}) or {}
    v = d.get("validation") or {}
    rates = v.get("rates") or d.get("rates") or {}
    summary = d.get("quality", {}).get("summary", {}) if isinstance(d.get("quality"), dict) else {}
    return {
        "coverage": d.get("coverage", summary.get("coverage", rates.get("coverage", 0))),
        "term_consistency": rates.get("term_consistency", summary.get("term_consistency", 0)),
        "number_retention": rates.get("number_retention", summary.get("number_retention", 0)),
        "citation_retention": rates.get("citation_retention", summary.get("citation_retention", 0)),
        "negation_retention": rates.get("negation_retention", summary.get("negation_retention", 0)),
        "segments": d.get("segment_count", summary.get("segments", 0)),
        "translated": d.get("translated", summary.get("translated", 0)),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-label", default="baseline")
    ap.add_argument("--skill-label", default="skill")
    args = ap.parse_args()
    b, s = load(args.base), load(args.skill)
    rows = []
    for m in METRICS:
        bv, sv = float(b.get(m) or 0), float(s.get(m) or 0)
        rows.append({"metric": m, "base": bv, "skill": sv, "delta": round(sv - bv, 4)})
    result = {"base_label": args.base_label, "skill_label": args.skill_label,
              "metrics": rows,
              "note": "local comparison of existing runs; official comparison and scores are platform-generated",
              "status": "success"}
    C.write_json(args.out, result)
    lines = [f"# {args.base_label} vs {args.skill_label}", "",
             "| metric | base | skill | delta |", "| --- | --- | --- | --- |"]
    for r in rows:
        lines.append(f"| {r['metric']} | {r['base']:.4f} | {r['skill']:.4f} | {r['delta']:+.4f} |")
    lines += ["", "Local comparison only; official results are platform-generated."]
    md = os.path.splitext(args.out)[0] + ".md"
    with open(md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
