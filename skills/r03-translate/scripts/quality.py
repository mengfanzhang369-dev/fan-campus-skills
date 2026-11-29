#!/usr/bin/env python3
"""Aggregate the validator output into a transparent quality report.

The local_quality_index is a project heuristic for regression testing, not an
official contest score. Official scores are produced by the platform only.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validation", required=True)
    ap.add_argument("--glossary", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    v = C.read_json(args.validation, {})
    g = C.read_json(args.glossary, {}) if args.glossary and os.path.exists(args.glossary) else {}
    rates = v.get("rates") or {}
    checks = [
        {"name": "paragraph_coverage", "value": v.get("coverage", 0),
         "target": 0.999, "pass": v.get("coverage", 0) >= 0.999},
        {"name": "term_consistency", "value": rates.get("term_consistency", 0),
         "target": 0.999, "pass": rates.get("term_consistency", 0) >= 0.999},
        {"name": "number_retention", "value": rates.get("number_retention", 0),
         "target": 0.999, "pass": rates.get("number_retention", 0) >= 0.999},
        {"name": "citation_retention", "value": rates.get("citation_retention", 0),
         "target": 0.999, "pass": rates.get("citation_retention", 0) >= 0.999},
        {"name": "negation_retention", "value": rates.get("negation_retention", 0),
         "target": 0.999, "pass": rates.get("negation_retention", 0) >= 0.999},
        {"name": "glossary_present", "value": g.get("entry_count", 0),
         "target": 1, "pass": g.get("entry_count", 0) >= 1},
    ]
    weights = {"paragraph_coverage": 25, "term_consistency": 25, "number_retention": 20,
               "citation_retention": 15, "negation_retention": 10, "glossary_present": 5}
    idx = round(sum(weights[c["name"]] * min(1.0, c["value"] / c["target"]) for c in checks), 2)
    flags = v.get("flag_counts") or {}
    result = {"schema_version": "1.0",
              "local_quality_index": idx,
              "note": "local heuristic for regression only; not an official score",
              "checks": checks,
              "flag_counts": flags,
              "error_count": v.get("error_count", 0),
              "warning_count": v.get("warning_count", 0),
              "status": "success" if all(c["pass"] for c in checks) and not v.get("error_count") else "partial"}
    C.write_json(args.out, result)
    print(f"local_quality_index={idx} status={result['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
