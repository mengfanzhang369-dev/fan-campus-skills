#!/usr/bin/env python3
"""Regression test for the nanopublication pipeline on the synthetic example.

Asserts observable behaviour only:
- extraction finds the text layer;
- a valid assertion set passes evidence verification and exports all formats;
- a fabricated evidence span is caught;
- the no-model fallback delivers an honest partial result.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CASE = os.path.join(ROOT, "examples", "case.json")
RUN = os.path.join(HERE, "run_case.py")
VALIDATE = os.path.join(HERE, "validate.py")


def _sh(script, args):
    return subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          capture_output=True, text=True, timeout=300)


def _good_assertions():
    return {"assertions": [
        {"id": "a1", "status": "accepted", "assertion": {
            "subject": {"text": "Metformin", "type": "entity"},
            "predicate": {"text": "reduced", "relation": "decreases"},
            "object": {"text": "HbA1c by 0.9%", "type": "value"},
            "qualifiers": [{"predicate": "comparator", "object": "placebo"}],
            "polarity": "positive", "modality": "reported",
            "confidence": {"level": "high", "basis": "direct quote"}},
            "evidence": [{"span": "Metformin reduced glycated hemoglobin (HbA1c) by 0.9% compared with placebo over 24 weeks",
                          "page": 1, "paragraph": 4, "sentence_index": 1,
                          "evidence_type": "direct", "sufficiency": "minimal_sufficient",
                          "rationale": "direct quote"}]},
        {"id": "a2", "status": "accepted", "assertion": {
            "subject": {"text": "Metformin", "type": "entity"},
            "predicate": {"text": "decreased", "relation": "decreases"},
            "object": {"text": "body weight by 2.1 kg", "type": "value"},
            "polarity": "positive", "modality": "reported",
            "confidence": {"level": "high", "basis": "direct quote"}},
            "evidence": [{"span": "The drug also decreased body weight by 2.1 kg.",
                          "page": 1, "paragraph": 4, "sentence_index": 2,
                          "evidence_type": "direct", "sufficiency": "minimal_sufficient",
                          "rationale": "direct quote"}]},
    ]}


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        # 1) valid end-to-end
        out = os.path.join(td, "good")
        good = os.path.join(td, "good_assertions.json")
        with open(good, "w", encoding="utf-8") as fh:
            json.dump(_good_assertions(), fh)
        proc = _sh("run_case.py", ["--case", CASE, "--out", out, "--assertions", good])
        res = json.load(open(os.path.join(out, "result.json"), encoding="utf-8"))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert res["status"] == "success"
        assert len(res["nanopublications"]) == 2
        assert res["validation"]["errors"] == 0
        for np_ in res["nanopublications"]:
            assert np_["evidence"][0]["evidence_verified"] is True
        for f in ("nanopublications.json", "nanopublications.trig", "assertions.tsv",
                  "evidence_report.md", "evidence_report.docx"):
            assert os.path.exists(os.path.join(out, f)), f
        trig = open(os.path.join(out, "nanopublications.trig"), encoding="utf-8").read()
        for graph in ("Assertion_a1", "Provenance_a1", "Pubinfo_a1", "Head_a1"):
            assert graph in trig

        # 2) fabricated evidence must be caught
        bad = os.path.join(td, "bad_assertions.json")
        payload = _good_assertions()
        payload["assertions"][0]["evidence"][0]["span"] = "this text does not occur anywhere in the paper"
        with open(bad, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        out_bad = os.path.join(td, "bad")
        os.makedirs(out_bad, exist_ok=True)
        _sh("extract.py", ["--case", CASE, "--out", out_bad])
        proc2 = _sh("validate.py", ["--assertions", bad,
                                    "--extraction", os.path.join(out_bad, "extraction"),
                                    "--out", out_bad])
        vrep = json.load(open(os.path.join(out_bad, "validation_report.json"), encoding="utf-8"))
        assert vrep["error_count"] >= 1
        assert any("evidence_span_not_in_source" in e for r in vrep["results"] for e in r["errors"])

        # 3) fallback without model assertions is partial but schema-valid
        out_fb = os.path.join(td, "fallback")
        proc3 = _sh("run_case.py", ["--case", CASE, "--out", out_fb, "--no-preview"])
        res_fb = json.load(open(os.path.join(out_fb, "result.json"), encoding="utf-8"))
        assert res_fb["status"] == "partial"
        assert res_fb["validation"]["errors"] == 0
        assert all(np_["status"] == "needs_review" for np_ in res_fb["nanopublications"])

        print(json.dumps({
            "status": "PASS",
            "valid_case": {"status": res["status"], "assertions": len(res["nanopublications"]),
                           "validation_errors": res["validation"]["errors"]},
            "fabricated_evidence": {"caught": True, "errors": vrep["error_count"]},
            "fallback": {"status": res_fb["status"], "assertions": len(res_fb["nanopublications"]),
                         "validation_errors": res_fb["validation"]["errors"]},
            "note": "synthetic regression fixture; no official case result or score is claimed",
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
