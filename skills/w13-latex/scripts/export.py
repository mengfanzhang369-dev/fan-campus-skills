#!/usr/bin/env python3
"""Export the fixed .tex, compiled PDF, previews and reproducible build record."""
from __future__ import annotations

import argparse
import datetime
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

SCHEMA_VERSION = "1.0"
ALIASES = {
    "case_id": ["case_id", "caseId", "id", "案例编号"],
    "tex": ["main_tex", "tex", "latex", "源码", "tex源码"],
    "pdf": ["pdf", "compiled_pdf", "编译产物"],
    "build": ["build", "compilation", "编译记录"],
    "errors": ["errors", "诊断", "错误"],
    "changes": ["changes", "diff", "修改记录", "修改差异"],
    "sources": ["sources", "evidence", "来源", "来源映射"],
    "status": ["status", "运行状态", "状态"],
    "uncertainty": ["uncertainty", "uncertainties", "不确定性"],
    "artifacts": ["artifacts", "files", "产物", "文件"],
}


def render_preview(pdf: str, out_dir: str, pages: int = 2) -> list[str]:
    if not shutil.which("pdftoppm"):
        return []
    prefix = os.path.join(out_dir, "preview")
    try:
        subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", str(pages),
                        pdf, prefix], check=True, capture_output=True, timeout=120)
    except Exception:
        return []
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir)
                  if f.startswith("preview") and f.endswith(".png"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--main", required=True)
    ap.add_argument("--original", default="")
    ap.add_argument("--inspect", required=True)
    ap.add_argument("--compile", required=True)
    ap.add_argument("--validate", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()
    case = C.read_json(args.case, {})
    info = C.read_json(args.inspect, {})
    rep = C.read_json(args.compile, {})
    val = C.read_json(args.validate, {})
    main = os.path.abspath(args.main)
    proj = os.path.dirname(main)
    t0 = datetime.datetime.now(datetime.timezone.utc)

    artifacts = {}
    shutil.copyfile(main, os.path.join(args.out, "main.tex"))
    artifacts["tex"] = "main.tex"

    # zip the editable project (tex/bib/cls/sty)
    zip_path = os.path.join(args.out, "latex_project.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in sorted(info.get("files", {})):
            abs_p = os.path.join(proj, rel)
            if os.path.isfile(abs_p):
                zf.write(abs_p, rel)
    artifacts["zip"] = "latex_project.zip"

    pdf = os.path.join(rep.get("build_dir", ""), rep.get("jobname", "main") + ".pdf")
    if os.path.exists(pdf):
        shutil.copyfile(pdf, os.path.join(args.out, "paper.pdf"))
        artifacts["pdf"] = "paper.pdf"
        if not args.no_preview:
            previews = render_preview(os.path.join(args.out, "paper.pdf"), args.out)
            artifacts["previews"] = [os.path.basename(p) for p in previews]

    # reproducibility record
    build_info = {
        "engine": rep.get("engine"),
        "jobname": rep.get("jobname"),
        "commands": rep.get("commands"),
        "rounds": rep.get("rounds"),
        "documentclass": info.get("documentclass"),
        "packages": info.get("packages"),
        "files": info.get("files"),
        "generated_at": t0.isoformat(),
    }
    C.write_json(os.path.join(args.out, "build_info.json"), build_info)
    artifacts["build_info"] = "build_info.json"
    with open(os.path.join(args.out, "reproduce.txt"), "w", encoding="utf-8") as fh:
        fh.write("engine: " + str(rep.get("engine")) + "\n")
        fh.write("jobname: " + str(rep.get("jobname")) + "\n")
        fh.write("commands:\n")
        for c in rep.get("commands", []):
            fh.write("  " + str(c) + "\n")
        fh.write("packages: " + ", ".join(info.get("packages") or []) + "\n")
        fh.write("documentclass: " + str(info.get("documentclass")) + "\n")
        fh.write("files (sha256):\n")
        for rel, meta in sorted((info.get("files") or {}).items()):
            fh.write(f"  {rel}  {meta['bytes']}  {meta['sha256'][:12]}\n")
    artifacts["reproduce"] = "reproduce.txt"

    # changes vs original
    original_text = C.read_tex(args.original) if args.original else ""
    fixed_text = C.read_tex(main)
    changes_lines = []
    if args.original and original_text != fixed_text:
        changes_lines = list(difflib.unified_diff(
            original_text.splitlines(), fixed_text.splitlines(),
            fromfile=os.path.basename(args.original), tofile="main.tex", lineterm=""))
    with open(os.path.join(args.out, "changes.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(changes_lines) + ("\n" if changes_lines else "(no source changes)\n"))
    artifacts["changes"] = "changes.txt"

    sources = {
        "citations": info.get("citations"),
        "references": info.get("references"),
        "labels": info.get("labels"),
        "bibliography": info.get("bibliography"),
        "files": {rel: meta["sha256"][:16] for rel, meta in (info.get("files") or {}).items()},
    }
    C.write_json(os.path.join(args.out, "sources.json"), sources)
    artifacts["sources"] = "sources.json"
    with open(os.path.join(args.out, "sources.txt"), "w", encoding="utf-8") as fh:
        fh.write("citations: " + ", ".join(sources["citations"]) + "\n")
        fh.write("references: " + ", ".join(sources["references"]) + "\n")
        fh.write("labels: " + ", ".join(sources["labels"]) + "\n")
        fh.write("bibliography: " + ", ".join(sources["bibliography"]) + "\n")

    uncertainty = []
    if rep.get("error_count"):
        uncertainty.append({"item": "compile_errors", "detail": f"{rep['error_count']} errors remain"})
    if rep.get("undefined_refs"):
        uncertainty.append({"item": "undefined_refs", "detail": rep["undefined_refs"]})
    if rep.get("undefined_cites"):
        uncertainty.append({"item": "undefined_cites", "detail": rep["undefined_cites"]})
    if val.get("warnings"):
        uncertainty.append({"item": "warnings", "detail": [w for w in val["warnings"]][:20]})
    if not rep.get("pdf_exists"):
        uncertainty.append({"item": "no_pdf", "detail": "no compiled PDF produced"})

    status = "success" if val.get("status") == "success" else "partial"
    result = {
        "case_id": case.get("case_id") or "",
        "status": status, "schema_version": SCHEMA_VERSION,
        "paper": C.paper_metadata(case),
        "main_tex": "main.tex",
        "compiled_pdf": artifacts.get("pdf"),
        "previews": artifacts.get("previews", []),
        "build": {"engine": rep.get("engine"), "commands": rep.get("commands"),
                  "rounds": rep.get("rounds"), "pdf_exists": rep.get("pdf_exists"),
                  "pages": rep.get("pages")},
        "errors": rep.get("errors", []),
        "warnings": val.get("warnings", []),
        "changes": changes_lines,
        "sources": sources,
        "uncertainty": uncertainty,
        "artifacts": artifacts,
        "runtime": {"generated_at": t0.isoformat(), "model_calls": 0},
        "output_contract": {"declared": {}, "filled": {}, "unmapped": []},
    }
    declared_raw = case.get("output_contract") or {}
    if isinstance(declared_raw, list):
        declared = {str(k): "" for k in declared_raw}
    elif isinstance(declared_raw, dict) and isinstance(declared_raw.get("fields"), list):
        declared = {str(k): "" for k in declared_raw["fields"]}
    elif isinstance(declared_raw, dict):
        declared = declared_raw
    else:
        declared = {}
    filled, unmapped = {}, []
    for key in declared:
        hit = None
        for alias in ALIASES.get(key, [key]):
            if alias in result:
                hit = alias; break
        if hit is None:
            unmapped.append(key)
        else:
            filled[key] = result[hit]
    result["output_contract"] = {"declared": declared, "filled": filled, "unmapped": unmapped}
    C.write_json(os.path.join(args.out, "result.json"), result)
    print({"status": status, "pdf": bool(artifacts.get("pdf")),
           "artifacts": artifacts})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
