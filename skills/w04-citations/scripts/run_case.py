#!/usr/bin/env python3
"""Orchestrate citation extraction, dedupe, matching, renumbering and export."""
from __future__ import annotations

import argparse
import os
import re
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


def embedded_library(manuscript_text: str, out: str) -> str:
    """Fallback: parse a numbered reference list embedded in the manuscript."""
    m = re.search(r"(?im)^\s*(?:#+\s*)?(references|bibliography|参考文献)\s*$", manuscript_text)
    if not m:
        return ""
    tail = manuscript_text[m.end():]
    records, index_map = [], {}
    for nm in re.finditer(r"\[(\d+)\]\s*(.+?)(?=\s*\[\d+\]\s*|$)", tail, re.S):
        num, raw = int(nm.group(1)), C.norm_ws(nm.group(2))
        year = C.year_of({"year": raw})
        rec = {"id": f"r{num:03d}", "orig_index": num, "key": f"ref{num}",
               "type": "other", "title": raw, "authors": [], "year": year,
               "journal": "", "volume": "", "issue": "", "pages": "", "doi": "",
               "publisher": "", "url": "", "abstract": "", "language": "",
               "source_format": "embedded_text", "merged_from": [f"ref{num}"],
               "merged_reasons": []}
        records.append(rec); index_map[str(num)] = rec["id"]
    if not records:
        return ""
    path = os.path.join(out, "library.json")
    C.write_json(path, {"source": "embedded_reference_list", "format": "text",
                        "records": records, "raw_count": len(records),
                        "input_count": len(records), "canonical_count": len(records),
                        "duplicate_count": 0, "index_map": index_map, "clusters": []})
    return path


def write_fallback(out: str, case: dict, reason: str) -> None:
    """Always leave a readable result.json behind, even when the pipeline dies."""
    contract = case.get("output_contract") or {}
    declared = list(contract) if isinstance(contract, dict) else list(contract or [])
    filled = {k: None for k in declared}
    filled.update({"case_id": case.get("case_id", ""), "status": "failed"})
    C.write_json(os.path.join(out, "result.json"), {
        "case_id": case.get("case_id", ""), "status": "failed",
        "schema_version": "1.0", "manuscript": None, "citations": [], "references": [],
        "numbering": None, "duplicates": [], "quality": {"reason": reason},
        "uncertainty": [{"item": "pipeline_failed", "detail": reason}],
        "artifacts": {}, "output_contract": {"declared": declared, "filled": filled,
                                             "unmapped": [k for k, v in filled.items() if v is None]},
    })


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--manuscript", default="")
    ap.add_argument("--library", default="")
    ap.add_argument("--style", default="numeric", choices=["numeric", "author_year"])
    ap.add_argument("--target-style", default="gbt", choices=["gbt", "apa"])
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    try:
        case = C.read_json(args.case, {})
        materials, hints = C.find_materials(case, os.path.dirname(os.path.abspath(args.case)))
        manuscript = args.manuscript
        if not manuscript:
            preferred = [p for p in materials if hints.get(p) and any(
                k in hints[p].lower() for k in ("manuscript", "paper", "draft", "article", "source"))]
            manuscript = (preferred or [p for p in materials if not p.lower().endswith((".bib", ".ris"))] or materials or [""])[0]
        if not manuscript:
            write_fallback(args.out, case, "no manuscript file found")
            print("no manuscript"); return 1
        ex = run("extract.py", ["--case", args.case, "--out", args.out, "--manuscript", manuscript])
        if not os.path.exists(os.path.join(args.out, "extraction", "citations.json")):
            print(ex.stdout[-2000:]); print(ex.stderr[-1000:], file=sys.stderr)
            write_fallback(args.out, case, "extraction produced no citation index")
            return 1
        library = args.library
        if not library:
            preferred = [p for p in materials if hints.get(p) and any(
                k in hints[p].lower() for k in ("bib", "reference", "library", "citation"))]
            bibs = [p for p in materials if p.lower().endswith((".bib", ".ris", ".enw", ".nbib"))
                    or (p.lower().endswith(".json") and any(
                        k in os.path.basename(p).lower() for k in ("ref", "lib", "bib")))]
            library = (preferred or bibs or [""])[0]
        if not library:
            ms_rows = C.read_json(os.path.join(args.out, "extraction", "manuscript.json"), [])
            ms_text = "\n\n".join(p.get("text", "") for p in ms_rows)
            library = embedded_library(ms_text or C.extract_text(manuscript), args.out)
        if not library:
            C.write_json(os.path.join(args.out, "library.json"),
                         {"records": [], "raw_count": 0, "input_count": 0,
                          "canonical_count": 0, "duplicate_count": 0, "index_map": {}, "clusters": []})
            library = os.path.join(args.out, "library.json")
        else:
            run("bib.py", ["--library", library, "--out", args.out])
            library = os.path.join(args.out, "library.json")
        run("match.py", ["--extraction", os.path.join(args.out, "extraction"),
                         "--library", library, "--out", args.out])
        run("renumber.py", ["--extraction", os.path.join(args.out, "extraction"),
                            "--match", os.path.join(args.out, "match.json"),
                            "--library", library, "--out", args.out, "--style", args.style])
        run("format_refs.py", ["--library", library, "--renumber", os.path.join(args.out, "renumber.json"),
                               "--out", args.out, "--style", args.target_style])
        run("validate.py", ["--extraction", os.path.join(args.out, "extraction"),
                            "--library", library, "--match", os.path.join(args.out, "match.json"),
                            "--renumber", os.path.join(args.out, "renumber.json"), "--out", args.out])
        ex_args = ["--case", args.case, "--extraction", os.path.join(args.out, "extraction"),
                   "--library", library, "--match", os.path.join(args.out, "match.json"),
                   "--renumber", os.path.join(args.out, "renumber.json"),
                   "--validation", os.path.join(args.out, "validation_report.json"), "--out", args.out]
        if args.no_preview:
            ex_args.append("--no-preview")
        run("export.py", ex_args)
        result = C.read_json(os.path.join(args.out, "result.json"), {})
        print(f"status={result.get('status')} citations={len(result.get('citations', []))} "
              f"references={len(result.get('references', []))}")
        if args.strict and result.get("status") != "success":
            return 2
        return 0

    except Exception as exc:  # keep a readable result even on a crash
        write_fallback(args.out, C.read_json(args.case, {}), f"{type(exc).__name__}: {exc}")
        print(f"pipeline_failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
