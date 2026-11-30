#!/usr/bin/env python3
"""Self-test for check_intro.py (synthetic cases only; no official score claimed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_intro import check  # noqa: E402

FULL = {
    "draft": "intro text",
    "background": {"claims": [{"text": "c1", "citation": "[1]"}]},
    "related_work": [{"group": "g", "dimension": "method", "entries": []}],
    "gap": {"text": "gap", "derivation": ["[1]"]},
    "contributions": [{"id": "c1", "claim": "x",
                       "evidence": {"section": "Methods"}}],
    "references": [{"id": "[1]", "authors": ["A"], "title": "T", "year": 2023}],
}

CASES = [
    ("full", FULL, True),
    ("missing_gap", {k: v for k, v in FULL.items() if k != "gap"}, False),
    ("claim_no_cite", {**FULL, "background": {"claims": [{"text": "c1"}]}}, False),
    ("dangling_citation", {**FULL, "background":
                           {"claims": [{"text": "c1", "citation": "[9]"}]}}, False),
    ("contribution_no_evidence", {**FULL, "contributions": [{"id": "c1"}]}, False),
    ("ref_missing_year", {**FULL, "references": [{"id": "[1]", "authors": ["A"],
                                                  "title": "T"}]}, False),
]


def main() -> int:
    results = []
    for name, data, expect_ok in CASES:
        rep = check(data)
        passed = rep["ok"] == expect_ok
        results.append({"case": name, "expected_ok": expect_ok, "got_ok": rep["ok"],
                        "pass": passed,
                        "detail": {k: rep[k] for k in
                                   ("missing_elements", "dangling_citations")}})
    ok = all(r["pass"] for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(results),
                      "failed": [r["case"] for r in results if not r["pass"]],
                      "results": results,
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
