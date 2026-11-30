#!/usr/bin/env python3
"""Completeness check for the methods/experiments writing result.

Verifies the six required elements are present and that every parameter,
dataset and step has a non-missing `source`. Read-only: writes a JSON report.

Usage:
    python3 check_completeness.py --result result.json --out OUTDIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REQUIRED_KEYS = ["steps", "settings", "parameters", "datasets",
                 "baselines", "reproducibility", "limitations"]


def check(data: dict) -> dict:
    missing_keys = [k for k in REQUIRED_KEYS if k not in data or not data[k]]
    params_no_source = [p.get("name", "?") for p in data.get("parameters", [])
                        if not str(p.get("source", "")).strip()
                        or p.get("source") == "MISSING"]
    datasets_no_source = [d.get("name", "?") for d in data.get("datasets", [])
                          if not str(d.get("source", "")).strip()
                          or d.get("source") == "MISSING"]
    steps_no_source = [s.get("id", "?") for s in data.get("steps", [])
                       if not str(s.get("source", "")).strip()
                       or s.get("source") == "MISSING"]
    ok = not (missing_keys or params_no_source or datasets_no_source or steps_no_source)
    return {
        "status": "PASS" if ok else "FAIL",
        "ok": ok,
        "missing_elements": missing_keys,
        "parameters_without_source": params_no_source,
        "datasets_without_source": datasets_no_source,
        "steps_without_source": steps_no_source,
        "note": "Heuristic check only; element presence and source presence are checked, "
                "not the correctness of each value.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check methods-result completeness.")
    ap.add_argument("--result", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    data = json.loads(Path(args.result).read_text(encoding="utf-8"))
    report = check(data)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "completeness_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "ok": report["ok"],
                      "missing_elements": report["missing_elements"],
                      "parameters_without_source": report["parameters_without_source"]},
                     ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
