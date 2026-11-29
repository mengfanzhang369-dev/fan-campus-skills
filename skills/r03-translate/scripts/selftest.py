#!/usr/bin/env python3
"""Regression tests on synthetic material.

Covers the good path and the failure modes the rubric cares about: term drift,
lost numbers, lost citations, lost formulas, lost negation, missing segments and
altered source text. No official case, answer or score is used or claimed.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def run(script: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          capture_output=True, text=True, timeout=300)


def seg(d: dict, sid: str) -> dict:
    return next(s for s in d["segments"] if s["id"] == sid)


def main() -> int:
    checks = []
    # unit test: column order with header/footer
    blocks = [
        {"x0": 50, "y0": 30, "x1": 550, "y1": 60, "text": "TITLE"},
        {"x0": 50, "y0": 100, "x1": 280, "y1": 130, "text": "LEFT-H"},
        {"x0": 320, "y0": 100, "x1": 550, "y1": 130, "text": "RIGHT-H"},
        {"x0": 50, "y0": 140, "x1": 280, "y1": 300, "text": "LEFT-B"},
        {"x0": 320, "y0": 140, "x1": 550, "y1": 300, "text": "RIGHT-B"},
        {"x0": 290, "y0": 760, "x1": 320, "y1": 780, "text": "1"},
    ]
    order = [b["text"] for b in C.order_blocks(blocks, 600, 800)]
    checks.append(("column_order", order == ["TITLE", "LEFT-H", "LEFT-B", "RIGHT-H", "RIGHT-B", "1"], order))

    tmp = tempfile.mkdtemp(prefix="tr-selftest-")
    case = os.path.join(ROOT, "examples", "case.json")
    trans = os.path.join(ROOT, "examples", "translations.json")
    gloss = os.path.join(ROOT, "examples", "glossary.txt")
    ext = os.path.join(tmp, "extraction")
    run("extract.py", ["--case", case, "--out", tmp])
    run("terms.py", ["--extraction", ext, "--out", tmp])
    gjson = os.path.join(tmp, "glossary.json")
    run("glossary.py", ["--glossary", gloss, "--out", gjson])
    base = json.load(open(trans, encoding="utf-8"))

    def validate_variant(name: str, mutate) -> dict:
        d = copy.deepcopy(base)
        mutate(d)
        path = os.path.join(tmp, f"trans-{name}.json")
        C.write_json(path, d)
        vdir = os.path.join(tmp, f"v-{name}")
        os.makedirs(vdir, exist_ok=True)
        run("validate.py", ["--translations", path, "--extraction", ext,
                            "--glossary", gjson, "--out", vdir])
        return C.read_json(os.path.join(vdir, "validation_report.json"), {})

    good = validate_variant("good", lambda d: None)
    checks.append(("good_status", good.get("status") == "success", good.get("status")))
    checks.append(("good_errors", good.get("error_count") == 0, good.get("error_count")))
    totals = good.get("totals") or {}
    checks.append(("good_totals", all(totals.get(k, 0) > 0 for k in
                                      ("term_total", "number_total", "citation_total",
                                       "formula_total", "negation_total")), totals))
    checks.append(("good_rates", all(v == 1.0 for v in (good.get("rates") or {}).values()),
                   good.get("rates")))

    def flags(report: dict, sid: str) -> list[str]:
        return next((s.get("flags") or [] for s in report.get("segments", []) if s["id"] == sid), [])

    r = validate_variant("term", lambda d: seg(d, "p1.b4.1").update(
        {"target": seg(d, "p1.b4.1")["target"].replace("二甲双胍", "甲福明")}))
    checks.append(("term_violation_caught", "term_missing" in flags(r, "p1.b4.1"), flags(r, "p1.b4.1")))

    r = validate_variant("number", lambda d: seg(d, "p1.b4.1").update(
        {"target": seg(d, "p1.b4.1")["target"].replace("0.9%", "1.0%")}))
    checks.append(("number_loss_caught", "number_missing" in flags(r, "p1.b4.1"), flags(r, "p1.b4.1")))

    r = validate_variant("citation", lambda d: seg(d, "p1.b2.1").update(
        {"target": seg(d, "p1.b2.1")["target"].replace("[1]", "")}))
    checks.append(("citation_loss_caught", any(f.startswith("citation_missing") for f in flags(r, "p1.b2.1")), flags(r, "p1.b2.1")))

    r = validate_variant("formula", lambda d: seg(d, "p1.b4.1").update(
        {"target": seg(d, "p1.b4.1")["target"].replace("$p < 0.001$", "p<0.001")}))
    checks.append(("formula_loss_caught", "formula_missing" in flags(r, "p1.b4.1"), flags(r, "p1.b4.1")))

    r = validate_variant("negation", lambda d: seg(d, "p1.b5.1").update(
        {"target": seg(d, "p1.b5.1")["target"].replace("未增加", "增加")}))
    checks.append(("negation_loss_caught", "negation_missing" in flags(r, "p1.b5.1"), flags(r, "p1.b5.1")))

    r = validate_variant("missing", lambda d: d["segments"].remove(seg(d, "p1.b4.1")))
    checks.append(("missing_segment_caught", any(e.get("error") == "missing_segment" for e in r.get("errors", [])), r.get("errors")))

    r = validate_variant("source", lambda d: seg(d, "p1.b1.1").update({"source": "tampered"}))
    checks.append(("source_changed_caught", any(e.get("error") == "source_changed" for e in r.get("errors", [])), r.get("errors")))

    # honest fallback: no translation supplied
    fdir = os.path.join(tmp, "fallback")
    run("run_case.py", ["--case", case, "--out", fdir, "--no-preview"])
    fb = C.read_json(os.path.join(fdir, "result.json"), {})
    checks.append(("fallback_partial", fb.get("status") == "partial", fb.get("status")))
    fv = C.read_json(os.path.join(fdir, "validation_report.json"), {})
    checks.append(("fallback_errors", fv.get("error_count", 0) > 0, fv.get("error_count")))

    ok = all(c[1] for c in checks)
    for name, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {detail}")
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(checks),
                      "failed": [c[0] for c in checks if not c[1]],
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
