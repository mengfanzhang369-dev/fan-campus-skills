#!/usr/bin/env python3
"""One-shot LaTeX inspect -> compile -> validate -> export workflow."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def run(script: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          capture_output=True, text=True, timeout=600)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--main", default="")
    ap.add_argument("--fixed", default="")
    ap.add_argument("--engine", default="")
    ap.add_argument("--rounds", type=int, default=0)
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    case = C.read_json(args.case, {})
    base = os.path.dirname(os.path.abspath(args.case))
    main = args.main or C.find_main_tex(case, base)
    if not main:
        print("no main tex"); return 1
    original = os.path.abspath(main)
    proj = os.path.dirname(original)
    if args.fixed and os.path.isfile(args.fixed):
        fixed = os.path.join(proj, "main_fixed.tex")
        shutil.copyfile(args.fixed, fixed)
        main = fixed
    else:
        fixed = ""

    run("inspect.py", ["--case", args.case, "--main", main, "--out", args.out])
    if not os.path.exists(os.path.join(args.out, "inspect.json")):
        return 1
    comp_args = ["--main", main, "--out", args.out]
    if args.engine:
        comp_args += ["--engine", args.engine]
    if args.rounds:
        comp_args += ["--rounds", str(args.rounds)]
    run("compile.py", comp_args)
    run("validate.py", ["--inspect", os.path.join(args.out, "inspect.json"),
                        "--compile", os.path.join(args.out, "compile_report.json"),
                        "--out", args.out])
    ex_args = ["--case", args.case, "--main", main, "--original", original,
               "--inspect", os.path.join(args.out, "inspect.json"),
               "--compile", os.path.join(args.out, "compile_report.json"),
               "--validate", os.path.join(args.out, "validate_report.json"), "--out", args.out]
    if args.no_preview:
        ex_args.append("--no-preview")
    run("export.py", ex_args)
    result = C.read_json(os.path.join(args.out, "result.json"), {})
    print(f"status={result.get('status')} pdf={bool(result.get('compiled_pdf'))}")
    if args.strict and result.get("status") != "success":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
