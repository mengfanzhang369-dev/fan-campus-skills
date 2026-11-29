#!/usr/bin/env python3
"""One-shot orchestration: extract -> glossary -> validate -> quality -> export.

If no translation file is supplied, the script writes an honest partial result
with every segment marked untranslated instead of inventing translations.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def run(script: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          capture_output=True, text=True, timeout=600)


def first_existing(paths: list[str]) -> str:
    for p in paths:
        if p and os.path.exists(p):
            return p
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--task", default="")
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--translations", default="")
    ap.add_argument("--glossary", default="")
    ap.add_argument("--max-pages", type=int, default=80)
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    ex = run("extract.py", ["--case", args.case, "--out", args.out, "--max-pages", str(args.max_pages)])
    if ex.returncode != 0 and not os.path.exists(os.path.join(args.out, "extraction", "segments.json")):
        print(ex.stdout[-2000:]); print(ex.stderr[-1000:], file=sys.stderr)
        return 1
    run("terms.py", ["--extraction", os.path.join(args.out, "extraction"), "--out", args.out])

    glossary_txt = first_existing([
        args.glossary, os.path.join(args.out, "glossary.txt"),
        os.path.join(args.out, "work", "glossary.txt"), "/app/work/glossary.txt",
        os.path.join(args.out, "glossary.tsv"), os.path.join(args.out, "work", "glossary.tsv"),
        "/app/work/glossary.tsv"])
    glossary_json = os.path.join(args.out, "glossary.json")
    if glossary_txt:
        gl = run("glossary.py", ["--glossary", glossary_txt, "--out", glossary_json])
        if gl.returncode != 0:
            print(gl.stdout[-1500:])
    else:
        C.write_json(glossary_json, {"version": "1.0", "entry_count": 0, "entries": [],
                                     "status": "missing", "errors": [], "warnings": []})

    trans_path = first_existing([
        args.translations, os.path.join(args.out, "translations.json"),
        os.path.join(args.out, "work", "translations.json"), "/app/work/translations.json"])
    if not trans_path:
        segs = C.read_json(os.path.join(args.out, "extraction", "segments.json"), [])
        skeleton = [{"id": s["id"], "source": s["text"], "target": "",
                     "status": "untranslated"} for s in segs]
        trans_path = os.path.join(args.out, "translations.json")
        C.write_json(trans_path, {"case_id": "", "segments": skeleton,
                                  "note": "honest fallback: no translation was supplied"})

    val_path = os.path.join(args.out, "validation_report.json")
    run("validate.py", ["--translations", trans_path, "--extraction", os.path.join(args.out, "extraction"),
                        "--glossary", glossary_json, "--out", args.out])
    q_path = os.path.join(args.out, "quality_report.json")
    run("quality.py", ["--validation", val_path, "--glossary", glossary_json, "--out", q_path])
    ex_args = ["--case", args.case, "--extraction", os.path.join(args.out, "extraction"),
               "--translations", trans_path, "--glossary", glossary_json,
               "--validation", val_path, "--quality", q_path, "--out", args.out]
    if args.no_preview:
        ex_args.append("--no-preview")
    run("export.py", ex_args)
    result = C.read_json(os.path.join(args.out, "result.json"), {})
    print(f"status={result.get('status')} segments={len(result.get('segments', []))} "
          f"translated={sum(1 for s in result.get('segments', []) if s.get('target'))}")
    if args.strict and result.get("status") != "success":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
