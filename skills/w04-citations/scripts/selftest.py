#!/usr/bin/env python3
"""Regression tests on synthetic citation material.

Covers DOI and preprint dedupe, first-appearance renumbering, duplicate-export
collapse, missing citations, author-year matching, invalid DOI detection and
the embedded-reference fallback. No official case or score is used.
"""
from __future__ import annotations

import json
import os
import re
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


def main() -> int:
    checks = []
    tmp = tempfile.mkdtemp(prefix="cite-selftest-")
    case = os.path.join(ROOT, "examples", "case.json")
    ms = os.path.join(ROOT, "examples", "manuscript.md")
    lib = os.path.join(ROOT, "examples", "library.txt")

    clean = os.path.join(tmp, "clean")
    run("run_case.py", ["--case", case, "--out", clean, "--manuscript", ms,
                        "--library", lib, "--no-preview"])
    libj = C.read_json(os.path.join(clean, "library.json"), {})
    m = C.read_json(os.path.join(clean, "match.json"), {})
    r = C.read_json(os.path.join(clean, "renumber.json"), {})
    v = C.read_json(os.path.join(clean, "validation_report.json"), {})
    res = C.read_json(os.path.join(clean, "result.json"), {})
    checks.append(("clean_status", res.get("status") == "success", res.get("status")))
    checks.append(("duplicate_count", libj.get("input_count") == 8 and libj.get("canonical_count") == 6
                   and libj.get("duplicate_count") == 2, (libj.get("input_count"), libj.get("canonical_count"))))
    checks.append(("doi_cluster", any("doi_exact" in (c.get("reason") or []) for c in libj.get("clusters", [])), libj.get("clusters")))
    checks.append(("preprint_cluster", any("lee2018preprint" in (c.get("members") or []) and
                                           "lee2019" in (c.get("members") or []) for c in libj.get("clusters", [])), libj.get("clusters")))
    checks.append(("citation_resolution", m.get("matched") == 12 and m.get("missing_count") == 0, (m.get("matched"), m.get("missing_count"))))
    checks.append(("numbering", r.get("continuous") is True and r.get("assigned") == 5, (r.get("continuous"), r.get("assigned"))))
    checks.append(("duplicate_renumber", r.get("old_to_new", {}).get("4") == 1 and r.get("old_to_new", {}).get("6") == 4, r.get("old_to_new")))
    text = open(os.path.join(clean, "manuscript_renumbered.md"), encoding="utf-8").read()
    checks.append(("text_duplicate_collapsed", "test merge behavior [1]" in text and "[4]" in text, text[:200]))
    checks.append(("gbt_punctuation", "12(3): 145-152" in open(os.path.join(clean, "reference_list_gbt.txt"), encoding="utf-8").read(), ""))

    miss_ms = os.path.join(tmp, "missing.md")
    open(miss_ms, "w", encoding="utf-8").write(open(ms, encoding="utf-8").read().replace("[7]", "[9]"))
    missing = os.path.join(tmp, "missing")
    run("run_case.py", ["--case", case, "--out", missing, "--manuscript", miss_ms,
                        "--library", lib, "--no-preview"])
    mv = C.read_json(os.path.join(missing, "validation_report.json"), {})
    mm = C.read_json(os.path.join(missing, "match.json"), {})
    checks.append(("missing_caught", mv.get("status") == "partial" and mm.get("missing_count") == 1,
                   (mv.get("status"), mm.get("missing_count"))))

    ay = os.path.join(tmp, "ay")
    run("run_case.py", ["--case", case, "--out", ay, "--manuscript",
                        os.path.join(ROOT, "examples", "manuscript_author_year.md"),
                        "--library", lib, "--style", "author_year", "--no-preview"])
    avy = C.read_json(os.path.join(ay, "validation_report.json"), {})
    ayref = open(os.path.join(ay, "reference_list_gbt.txt"), encoding="utf-8").read()
    checks.append(("author_year", avy.get("status") == "success" and "Lee C" in ayref and "[1]" not in ayref,
                   (avy.get("status"), ayref[:80])))

    bad_lib = os.path.join(tmp, "bad_library.txt")
    bad_text = open(lib, encoding="utf-8").read().replace("doi = {10.1000/a}", "doi = {not-a-doi}")
    bad_text = bad_text.replace("title = {Exercise training and cardiovascular risk},", "")
    open(bad_lib, "w", encoding="utf-8").write(bad_text)
    bad = os.path.join(tmp, "bad")
    run("run_case.py", ["--case", case, "--out", bad, "--manuscript", ms,
                        "--library", bad_lib, "--no-preview"])
    bv = C.read_json(os.path.join(bad, "validation_report.json"), {})
    errs = {e.get("error") for e in bv.get("errors", [])}
    checks.append(("bad_doi", "doi_invalid" in errs, bv.get("errors")))
    checks.append(("metadata_warning", bv.get("rates", {}).get("metadata_completeness", 1) < 1.0,
                   bv.get("rates")))

    # embedded numbered reference list fallback
    emb_ms = os.path.join(tmp, "embedded.md")
    open(emb_ms, "w", encoding="utf-8").write(
        "# Test\n\nA claim needs support [1]. Another claim [2].\n\n## References\n\n"
        "[1] Smith J. A study of metformin. Journal of Tests. 2020;1(1):1-10.\n"
        "[2] Doe A. A study of exercise. Journal of Tests. 2019;2(1):20-30.\n")
    emb_case = os.path.join(tmp, "embedded_case.json")
    C.write_json(emb_case, {"case_id": "embedded-test", "manuscript": "embedded.md"})
    emb = os.path.join(tmp, "embedded")
    run("run_case.py", ["--case", emb_case, "--out", emb, "--manuscript", emb_ms, "--no-preview"])
    ev = C.read_json(os.path.join(emb, "library.json"), {})
    checks.append(("embedded_library", ev.get("canonical_count") == 2, ev.get("canonical_count")))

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
