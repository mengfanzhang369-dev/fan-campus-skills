#!/usr/bin/env python3
"""Self-test for check_anchors.py (synthetic cases only; no official score claimed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_anchors import check  # noqa: E402

A = {"section": "Results", "paragraph": 1, "page": 3}
FULL = {
    "outline": [{"id": "o1", "anchor": A}],
    "card": {
        "research_question": {"text": "q", "anchor": A},
        "data": {"text": "d", "anchor": A},
        "methods": {"text": "m", "anchor": A},
        "findings": [{"text": "f", "anchor": A}],
        "conclusions": {"text": "c", "anchor": A},
        "limitations": [{"text": "l", "anchor": A}],
    },
    "notes": [{"id": "n1", "anchor": A}],
}

CASES = [
    ("full", FULL, True),
    ("note_without_anchor", {**FULL, "notes": [{"id": "n1", "anchor": {}}]}, False),
    ("missing_limitations", {**FULL, "card": {k: v for k, v in FULL["card"].items()
                                              if k != "limitations"}}, False),
    ("card_field_no_anchor", {**FULL, "card": {**FULL["card"],
                                               "data": {"text": "d", "anchor": {}}}}, False),
]


def main() -> int:
    results = []
    for name, data, expect_ok in CASES:
        rep = check(data)
        passed = rep["ok"] == expect_ok
        results.append({"case": name, "expected_ok": expect_ok, "got_ok": rep["ok"],
                        "pass": passed,
                        "detail": {k: rep[k] for k in
                                   ("missing_card_fields", "unanchored_notes")}})
    ok = all(r["pass"] for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(results),
                      "failed": [r["case"] for r in results if not r["pass"]],
                      "results": results,
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
