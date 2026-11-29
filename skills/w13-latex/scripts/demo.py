#!/usr/bin/env python3
"""Build the synthetic example project and run the full pipeline end to end.

The example source is stored as .txt so the Skill bundle stays text-only; this
script materialises a real .tex/.bib in a temporary directory and compiles it.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GOOD = os.path.join(ROOT, "examples", "good")

def main() -> int:
    with open(os.path.join(GOOD, "main_tex.txt"), encoding="utf-8") as fh:
        MAIN_TEX = fh.read()
    with open(os.path.join(GOOD, "refs_bib.txt"), encoding="utf-8") as fh:
        REFS_BIB = fh.read()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/latex-demo")
    ap.add_argument("--engine", default="")
    args = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="latex-demo-")
    with open(os.path.join(tmp, "main.tex"), "w", encoding="utf-8") as fh:
        fh.write(MAIN_TEX)
    with open(os.path.join(tmp, "refs.bib"), "w", encoding="utf-8") as fh:
        fh.write(REFS_BIB)
    case = {"case_id": "demo-synthetic", "title": "A LaTeX Compilation Test",
            "authors": ["Test Author"], "main_tex": "main.tex",
            "output_contract": {"case_id": "id", "tex": "源码", "pdf": "编译产物",
                                "build": "编译记录", "status": "运行状态"}}
    case_path = os.path.join(tmp, "case.json")
    with open(case_path, "w", encoding="utf-8") as fh:
        json.dump(case, fh, ensure_ascii=False)
    shutil.rmtree(args.out, ignore_errors=True)
    cmd = [sys.executable, os.path.join(HERE, "run_case.py"),
           "--case", case_path, "--out", args.out]
    if args.engine:
        cmd += ["--engine", args.engine]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    print(proc.stdout.strip())
    print(proc.stderr.strip() if proc.stderr else "")
    print(f"demo project: {tmp}")
    print(f"outputs: {args.out}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
