#!/usr/bin/env python3
"""Validate the compiled LaTeX result: compile status and structural integrity."""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inspect", required=True)
    ap.add_argument("--compile", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    info = C.read_json(args.inspect, {})
    rep = C.read_json(args.compile, {})
    errors, warnings = [], []

    if not rep.get("pdf_exists"):
        errors.append({"error": "no_pdf"})
    if rep.get("error_count", 0):
        errors.append({"error": "compile_errors", "count": rep["error_count"]})
    if rep.get("undefined_refs"):
        errors.append({"error": "undefined_references", "labels": rep["undefined_refs"]})
    if rep.get("undefined_cites"):
        errors.append({"error": "undefined_citations", "keys": rep["undefined_cites"]})
    if rep.get("missing_files"):
        errors.append({"error": "missing_files", "files": rep["missing_files"]})
    if rep.get("multiply_defined"):
        errors.append({"error": "multiply_defined_labels", "labels": rep["multiply_defined"]})
    miss = info.get("missing") or {}
    if miss.get("cite_keys"):
        errors.append({"error": "cite_key_not_in_bib", "keys": miss["cite_keys"]})
    if miss.get("refs"):
        errors.append({"error": "ref_without_label", "labels": miss["refs"]})
    if miss.get("inputs"):
        errors.append({"error": "missing_input", "files": miss["inputs"]})
    if miss.get("graphics"):
        errors.append({"error": "missing_graphics", "files": miss["graphics"]})
    if miss.get("bibliography"):
        errors.append({"error": "missing_bibliography", "files": miss["bibliography"]})
    if miss.get("duplicate_labels"):
        errors.append({"error": "duplicate_labels", "labels": miss["duplicate_labels"]})
    if not info.get("documentclass"):
        errors.append({"error": "no_documentclass"})
    if not info.get("has_document_begin"):
        errors.append({"error": "no_begin_document"})
    if not info.get("has_document_end"):
        errors.append({"error": "no_end_document"})

    if not info.get("has_title"):
        warnings.append({"warning": "no_title"})
    if not info.get("has_author"):
        warnings.append({"warning": "no_author"})
    overfull = (rep.get("warning_types") or {}).get("overfull_box", 0)
    if overfull:
        warnings.append({"warning": "overfull_boxes", "count": overfull})

    compile_ok = bool(rep.get("pdf_exists")) and rep.get("error_count", 0) == 0
    ref_ok = not rep.get("undefined_refs")
    cite_ok = not rep.get("undefined_cites") and not miss.get("cite_keys")
    structure_ok = not any(e["error"] in {"no_documentclass", "no_begin_document", "no_end_document"}
                           for e in errors)
    report = {
        "status": "success" if (compile_ok and ref_ok and cite_ok and not errors) else "partial",
        "pdf_exists": rep.get("pdf_exists", False),
        "pages": rep.get("pages", 0),
        "error_count": rep.get("error_count", 0),
        "warning_count": rep.get("warning_count", 0),
        "rates": {
            "compile_success": 1.0 if compile_ok else 0.0,
            "reference_integrity": 1.0 if ref_ok else 0.0,
            "citation_integrity": 1.0 if cite_ok else 0.0,
            "structure_completeness": 1.0 if structure_ok else 0.0,
        },
        "errors": errors,
        "warnings": warnings,
        "error_count": len(errors),
        "warning_count": len(warnings),
    }
    C.write_json(os.path.join(args.out, "validate_report.json"), report)
    print({"status": report["status"], "errors": len(errors),
           "warnings": len(warnings), "rates": report["rates"]})
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
