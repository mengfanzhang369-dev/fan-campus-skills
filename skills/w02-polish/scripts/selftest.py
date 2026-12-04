#!/usr/bin/env python3
"""Self-test for check_preservation.py (synthetic cases only; no official score claimed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_preservation import compare  # noqa: E402

ORIG = ("Metformin decreased HbA1c by 0.9% (p<0.001) in 120 patients [12]. "
        "The effect may be smaller in renal impairment (Fig. 2).")

CASES = [
    ("identical", ORIG, ORIG, True),
    ("number_lost", ORIG, ORIG.replace("0.9%", "about one percent"), False),
    ("citation_lost", ORIG, ORIG.replace(" [12]", ""), False),
    ("hedge_dropped", ORIG, ORIG.replace("may be", "is"), False),
    ("figref_lost", ORIG, ORIG.replace(" (Fig. 2)", ""), False),
    ("safe_edit", ORIG, ORIG.replace("Metformin decreased", "Metformin reduced"), True),
]


def main() -> int:
    results = []
    for name, orig, rev, expect_ok in CASES:
        rep = compare(orig, rev)
        passed = rep["ok"] == expect_ok
        results.append({"case": name, "expected_ok": expect_ok,
                        "got_ok": rep["ok"], "pass": passed,
                        "missing": rep["missing"] if not rep["ok"] else {}})
    ok = all(r["pass"] for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL",
                      "checks": len(results),
                      "failed": [r["case"] for r in results if not r["pass"]],
                      "results": results,
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
