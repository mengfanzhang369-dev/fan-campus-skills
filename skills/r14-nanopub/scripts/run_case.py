#!/usr/bin/env python3
"""End-to-end orchestration for one nanopublication case.

    python3 scripts/run_case.py --case /input/case.json --task /input/task.md \
        --out /app/output [--assertions /app/work/assertions.json]

Flow: extract the paper text -> seed sentence candidates -> use model-produced
assertions when present (otherwise deliver honest sentence-level candidates) ->
validate evidence against the source -> quality-check -> export JSON/TriG/TSV/
Markdown/DOCX -> result.json.

No model call is made here; the DeepSeek harness produces assertions.json and
then re-runs this script to finalise.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import npcommon as npc  # noqa: E402


def _run(script: str, args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          capture_output=True, text=True, timeout=600, errors="replace")
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _find_assertions(args) -> str | None:
    candidates = []
    if getattr(args, "assertions", None):
        candidates.append(args.assertions)
    candidates.append(os.path.join(args.out, "assertions.json"))
    candidates.append(os.path.join(args.out, "..", "work", "assertions.json"))
    candidates.append(os.path.join(args.out, "..", "assertions.json"))
    for p in candidates:
        if p and os.path.isfile(p):
            return os.path.abspath(p)
    return None


def _partial_assertions(out_dir: str) -> str:
    """Build sentence-level candidates when the model has not emitted assertions."""
    candidates = npc.read_json(os.path.join(out_dir, "candidates.json"), [])
    assertions = []
    for c in candidates:
        provisional = c.get("provisional_assertion") or {}
        subject = provisional.get("subject") or {}
        object_ = provisional.get("object") or {}
        predicate = provisional.get("predicate") or {}
        assertion = {
            "subject": {"text": subject.get("text") or "source", "type": subject.get("type") or "entity"},
            "predicate": {"text": predicate.get("text") or "reports",
                          "relation": predicate.get("relation") or "reports_value"},
            "object": {"text": object_.get("text") or c["sentence"],
                       "type": object_.get("type") or "claim"},
        }
        assertions.append({
            "id": c["id"],
            "status": "needs_review",
            "assertion": assertion,
            "evidence": [{
                "span": c["sentence"], "page": c["page"], "paragraph": c["paragraph"],
                "start_char": c["start_char"], "end_char": c["end_char"],
                "sentence_index": c["sentence_index"],
                "evidence_type": "direct", "sufficiency": "minimal_sufficient",
                "rationale": "sentence-level fallback; needs atomic refinement",
            }],
            "provenance": {"method": "deterministic_seed", "created_at": None},
            "flags": ["fallback_candidate"],
        })
    path = os.path.join(out_dir, "assertions.json")
    npc.write_json(path, {"assertions": assertions})
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--task", default=None)
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--assertions", default=None, help="path to model-produced assertions.json")
    ap.add_argument("--max-pages", type=int, default=80)
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    os.makedirs(args.out, exist_ok=True)

    steps = []
    rc, out, err = _run("extract.py", ["--case", args.case, "--out", args.out,
                                       "--max-pages", str(args.max_pages)])
    steps.append({"step": "extract", "exit": rc, "stdout_tail": out[-400:]})
    if rc == 1:
        npc.write_json(os.path.join(args.out, "result.json"),
                       {"case_id": npc.read_json(args.case, {}).get("case_id", ""),
                        "status": "failed", "uncertainty": ["extraction failed: " + out[-400:]]})
        print(out[-500:])
        return 1

    _run("seed.py", ["--extraction", os.path.join(args.out, "extraction"),
                     "--out", args.out])

    assertions_path = _find_assertions(args)
    if not assertions_path:
        assertions_path = _partial_assertions(args.out)
        steps.append({"step": "assertions", "note": "no model assertions; sentence-level fallback used"})
    else:
        steps.append({"step": "assertions", "note": f"using {assertions_path}"})

    rc2, o2, e2 = _run("validate.py", ["--assertions", assertions_path,
                                       "--extraction", os.path.join(args.out, "extraction"),
                                       "--out", args.out])
    steps.append({"step": "validate", "exit": rc2, "stdout_tail": o2[-300:]})

    _run("quality.py", ["--assertions", assertions_path,
                        "--metadata", os.path.join(args.out, "extraction", "metadata.json"),
                        "--out", args.out])

    export_args = ["--case", args.case, "--assertions", assertions_path,
                   "--extraction", os.path.join(args.out, "extraction"),
                   "--validation", os.path.join(args.out, "validation_report.json"),
                   "--quality", os.path.join(args.out, "quality_report.json"),
                   "--out", args.out]
    if args.no_preview:
        export_args.append("--no-preview")
    rc3, o3, e3 = _run("export.py", export_args)
    steps.append({"step": "export", "exit": rc3, "stdout_tail": (o3 + e3)[-400:]})

    result_path = os.path.join(args.out, "result.json")
    if os.path.isfile(result_path):
        result = npc.read_json(result_path, {})
        result["steps"] = steps
        result["runtime"]["total_seconds"] = round(time.time() - t0, 2)
        npc.write_json(result_path, result)
        print(json.dumps({"case_id": result.get("case_id"), "status": result.get("status"),
                          "assertions": len(result.get("nanopublications", [])),
                          "validation": result.get("validation"),
                          "quality": result.get("quality", {}).get("summary"),
                          "seconds": result.get("runtime", {}).get("total_seconds")},
                         ensure_ascii=False, indent=2))
        return 0 if result.get("status") in ("success", "partial") else 1
    print("export did not produce result.json\n" + o3 + e3)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
