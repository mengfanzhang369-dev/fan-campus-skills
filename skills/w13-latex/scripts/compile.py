#!/usr/bin/env python3
"""Compile a LaTeX project for the required rounds and parse the log."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--engine", default="")
    ap.add_argument("--rounds", type=int, default=0)
    ap.add_argument("--jobname", default="")
    args = ap.parse_args()
    main = os.path.abspath(args.main)
    proj = os.path.dirname(main)
    tex = C.read_tex(main)
    build = os.path.join(args.out, "build")
    os.makedirs(build, exist_ok=True)
    engine = args.engine or ("xelatex" if C.CJK.search(tex) else "pdflatex")
    jobname = args.jobname or os.path.splitext(os.path.basename(main))[0]
    biblatex = bool(re.search(r"\\usepackage(?:\[[^\]]*\])?\{biblatex\}", tex))

    rounds = []
    n = args.rounds or (3 if (C.BIB_RE.search(tex) or os.path.exists(os.path.join(proj, jobname + ".bib"))) else 1)
    base_cmd = [engine, "-interaction=nonstopmode", "-file-line-error",
                f"-output-directory={build}"]
    # pass 1
    code, so, se = C.run_cmd(base_cmd + [main], cwd=proj)
    rounds.append({"round": 1, "command": f"{engine} main.tex", "exit": code})
    log_path = os.path.join(build, jobname + ".log")
    if (C.BIB_RE.search(tex) or os.path.exists(os.path.join(proj, jobname + ".bib"))) and not biblatex:
        import glob
        for bf in glob.glob(os.path.join(proj, "*.bib")):
            shutil.copyfile(bf, os.path.join(build, os.path.basename(bf)))
        code2, so2, se2 = C.run_cmd(["bibtex", jobname], cwd=build)
        rounds.append({"round": "bibtex", "command": "bibtex", "exit": code2})
    elif biblatex:
        code2, so2, se2 = C.run_cmd(["biber", jobname], cwd=build)
        rounds.append({"round": "biber", "command": "biber", "exit": code2})
    for i in range(2, n + 1):
        code, so, se = C.run_cmd(base_cmd + [main], cwd=proj)
        rounds.append({"round": i, "command": f"{engine} main.tex", "exit": code})
        log_path = os.path.join(build, jobname + ".log")

    log = ""
    if os.path.exists(log_path):
        log = C.read_tex(log_path)
    parsed = C.parse_log(log)
    pdf = os.path.join(build, jobname + ".pdf")
    pdf_exists = os.path.exists(pdf)
    pages = C.page_count(pdf) if pdf_exists else 0

    report = {
        "main": os.path.relpath(main, proj),
        "engine": engine,
        "jobname": jobname,
        "build_dir": build,
        "rounds": rounds,
        "commands": [r["command"] for r in rounds],
        "pdf_exists": pdf_exists,
        "pages": pages,
        "error_count": parsed["error_count"],
        "warning_count": parsed["warning_count"],
        "errors": parsed["errors"],
        "warnings_summary": [w for w in parsed["warnings"] if w["type"] in ("overfull_box", "underfull_box")][:40],
        "warning_types": {},
        "missing_files": parsed["missing_files"],
        "undefined_refs": parsed["undefined_refs"],
        "undefined_cites": parsed["undefined_cites"],
        "multiply_defined": parsed["multiply_defined"],
        "status": "success" if (pdf_exists and parsed["error_count"] == 0) else
                  ("partial" if pdf_exists else "failed"),
    }
    for w in parsed["warnings"]:
        report["warning_types"][w["type"]] = report["warning_types"].get(w["type"], 0) + 1
    C.write_json(os.path.join(args.out, "compile_report.json"), report)

    lines = [f"# LaTeX build · {report['main']}", "",
             f"engine: {engine}", f"jobname: {jobname}",
             f"pdf: {'yes' if pdf_exists else 'no'} ({pages} pages)",
             f"rounds: {len(rounds)} · errors: {report['error_count']} · warnings: {report['warning_count']}", "",
             "## Errors", ""]
    if report["errors"]:
        for e in report["errors"]:
            loc = (e["file"] or "?") + (f":{e['line']}" if e.get("line") else "")
            lines.append(f"- [{e['category']}] {loc}  {e['message']}")
    else:
        lines.append("none")
    lines += ["", "## Missing files", ""] + (report["missing_files"] or ["none"])
    lines += ["", "## Undefined references", ""] + (report["undefined_refs"] or ["none"])
    lines += ["", "## Undefined citations", ""] + (report["undefined_cites"] or ["none"])
    lines += ["", "## Multiply-defined labels", ""] + (report["multiply_defined"] or ["none"])
    lines += ["", "## Overfull/underfull boxes", ""]
    lines += [f"- {w['message']}" for w in report["warnings_summary"]] or ["none"]
    with open(os.path.join(args.out, "error_report.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print({"status": report["status"], "engine": engine, "pdf": pdf_exists,
           "errors": report["error_count"], "warnings": report["warning_count"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
