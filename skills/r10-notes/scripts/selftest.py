#!/usr/bin/env python3
"""Self-test for check_anchors.py (synthetic cases only; no official score claimed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_anchors import check, detect_sections, read_material  # noqa: E402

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

# A material whose sections each contain exactly one paragraph.
SAMPLE = """Introduction
A background sentence about the problem.

Methods
A methods paragraph.

Results
A results paragraph.

Discussion
A discussion paragraph.
"""


def main() -> int:
    results = []
    sections = detect_sections(SAMPLE)

    presence_cases = [
        ("full", FULL, True),
        ("note_without_anchor", {**FULL, "notes": [{"id": "n1", "anchor": {}}]}, False),
        ("missing_limitations", {**FULL, "card": {k: v for k, v in FULL["card"].items()
                                                  if k != "limitations"}}, False),
        ("card_field_no_anchor", {**FULL, "card": {**FULL["card"],
                                                   "data": {"text": "d", "anchor": {}}}}, False),
    ]
    for name, data, expect_ok in presence_cases:
        rep = check(data)
        results.append({"case": name, "passed": rep["ok"] == expect_ok,
                        "detail": (rep["missing_card_fields"], rep["unanchored_notes"])})

    # Resolution: same anchors, now resolved against SAMPLE.
    # The reference anchors point at "Results" which exists; build a passing one.
    ok_anchor = {"section": "Results", "paragraph": 1}
    full_resolved = json.loads(json.dumps(FULL))
    for o in full_resolved["outline"]:
        o["anchor"] = ok_anchor
    for k in ("research_question", "data", "methods", "conclusions"):
        full_resolved["card"][k]["anchor"] = ok_anchor
    for f in full_resolved["card"]["findings"]:
        f["anchor"] = ok_anchor
    for l in full_resolved["card"]["limitations"]:
        l["anchor"] = ok_anchor
    for n in full_resolved["notes"]:
        n["anchor"] = ok_anchor

    bad_section = json.loads(json.dumps(full_resolved))
    bad_section["outline"][0]["anchor"] = {"section": "Conclusion", "paragraph": 1}
    bad_para = json.loads(json.dumps(full_resolved))
    bad_para["notes"][0]["anchor"] = {"section": "Results", "paragraph": 9}

    resolution_cases = [
        ("anchor_resolves", full_resolved, True),
        ("anchor_section_missing", bad_section, False),
        ("anchor_paragraph_out_of_range", bad_para, False),
    ]
    for name, data, expect_ok in resolution_cases:
        rep = check(data, sections, None)
        results.append({"case": name, "passed": rep["ok"] == expect_ok,
                        "detail": rep["resolution"]["anchor_verified"]
                        if rep["resolution"] else None})

    ok = all(r["passed"] for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(results),
                      "failed": [r["case"] for r in results if not r["passed"]],
                      "results": results,
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
