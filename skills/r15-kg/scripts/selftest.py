#!/usr/bin/env python3
"""Self-test for check_graph.py (synthetic cases only; no official score claimed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_graph import check  # noqa: E402

EV = {"source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2", "quote": "q"}
Q = {"id": "Q1", "question": "x", "results": [{"s": "E1"}], "evidence": [{"r": "R1"}]}
FULL = {
    "entities": [{"id": "E1", **EV}, {"id": "E2", **EV}],
    "relations": [{"id": "R1", "source": "E1", "target": "E2", **EV}],
    "queries": [Q, Q, Q],
}

CASES = [
    ("full", FULL, True),
    ("entity_no_evidence", {**FULL, "entities": [{"id": "E1"}]}, False),
    ("dangling_endpoint", {**FULL, "relations":
                           [{"id": "R1", "source": "E9", "target": "E2", **EV}]}, False),
    ("too_few_queries", {**FULL, "queries": [Q]}, False),
    ("query_no_results", {**FULL, "queries": [{**Q, "results": []}, Q, Q]}, False),
]


def main() -> int:
    results = []
    for name, data, expect_ok in CASES:
        rep = check(data)
        passed = rep["ok"] == expect_ok
        results.append({"case": name, "expected_ok": expect_ok, "got_ok": rep["ok"],
                        "pass": passed,
                        "detail": {k: rep[k] for k in
                                   ("query_count", "dangling_endpoints")}})
    ok = all(r["pass"] for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(results),
                      "failed": [r["case"] for r in results if not r["pass"]],
                      "results": results,
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
