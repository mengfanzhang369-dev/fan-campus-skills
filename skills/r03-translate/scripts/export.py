#!/usr/bin/env python3
"""Export bilingual paragraph alignment, glossary-led report and result.json."""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

SCHEMA_VERSION = "1.0"
ALIASES = {
    "case_id": ["case_id", "caseId", "id", "案例编号", "案例id"],
    "translation": ["translation", "translations", "bilingual", "译文", "双语对照", "翻译结果"],
    "segments": ["segments", "paragraphs", "段落", "对齐段落"],
    "glossary": ["glossary", "terms", "术语表", "术语"],
    "evidence": ["evidence", "sources", "证据", "来源"],
    "quality": ["quality", "质量", "质量报告"],
    "status": ["status", "运行状态", "状态"],
    "uncertainty": ["uncertainty", "uncertainties", "不确定性"],
    "artifacts": ["artifacts", "files", "产物", "文件"],
    "paper": ["paper", "metadata", "论文", "文献信息"],
    "languages": ["languages", "language", "语言", "语言对"],
}


def write_docx(path: str, meta: dict, rows: list[dict], summary: dict) -> bool:
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.oxml.ns import qn
    except Exception:
        return False
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Noto Serif CJK SC"
    style.font.size = Pt(10.5)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), "Noto Serif CJK SC")
    doc.add_heading("Bilingual Translation Report", level=0)
    p = doc.add_paragraph()
    p.add_run(meta.get("title") or "(title not provided)").bold = True
    if meta.get("authors"):
        doc.add_paragraph("; ".join(meta["authors"]))
    line = " · ".join(str(x) for x in (meta.get("venue"), meta.get("year"), meta.get("doi")) if x)
    if line:
        doc.add_paragraph(line)

    table = doc.add_table(rows=1, cols=2)
    try:
        table.style = "Light Grid Accent 1"
    except Exception:
        table.style = "Table Grid"
    table.rows[0].cells[0].text = "Check"
    table.rows[0].cells[1].text = "Value"
    for k, v in summary.items():
        cells = table.add_row().cells
        cells[0].text = str(k)
        cells[1].text = str(v)

    doc.add_heading("Paragraph-aligned translation", level=1)
    for row in rows:
        doc.add_heading(f"{row['id']} · page {row['page']} · ¶{row['paragraph']}", level=3)
        p1 = doc.add_paragraph()
        r1 = p1.add_run("EN  " + row["source"])
        r1.italic = True
        r1.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
        p2 = doc.add_paragraph()
        p2.add_run("ZH  " + (row.get("target") or "[未翻译]"))
        if row.get("flags"):
            p3 = doc.add_paragraph()
            r3 = p3.add_run("flags: " + ", ".join(row["flags"]))
            r3.font.size = Pt(8)
            r3.font.color.rgb = RGBColor(0x99, 0x33, 0x00)
    doc.add_heading("Limits", level=1)
    doc.add_paragraph("This report was produced by a deterministic script from the segmented "
                      "source and the submitted translation. Flags are review prompts; they do "
                      "not replace human proofreading. Example outputs are labelled as such.")
    doc.save(path)
    return True


def render_preview(docx_path: str, out_dir: str, pages: int = 2) -> list[str]:
    if not shutil.which("soffice"):
        return []
    try:
        subprocess.run(["soffice", "--headless", "--norestore", "--convert-to", "pdf",
                        "--outdir", out_dir, docx_path], check=True, capture_output=True,
                       timeout=180, env={**os.environ, "HOME": "/tmp"})
    except Exception:
        return []
    pdf = os.path.splitext(docx_path)[0] + ".pdf"
    if not os.path.exists(pdf) or not shutil.which("pdftoppm"):
        return []
    prefix = os.path.join(out_dir, "report_preview")
    try:
        subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", str(pages),
                        pdf, prefix], check=True, capture_output=True, timeout=120)
    except Exception:
        return [pdf]
    return sorted([os.path.join(out_dir, f) for f in os.listdir(out_dir)
                   if f.startswith("report_preview") and f.endswith(".png")])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--translations", required=True)
    ap.add_argument("--glossary", default="")
    ap.add_argument("--validation", required=True)
    ap.add_argument("--quality", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()
    t0 = datetime.datetime.now(datetime.timezone.utc)
    case = C.read_json(args.case, {})
    meta = C.paper_metadata(case)
    segs = C.read_json(os.path.join(args.extraction, "segments.json"), [])
    ext = C.read_json(os.path.join(args.extraction, "extraction.json"), {})
    trans_doc = C.read_json(args.translations, {})
    if isinstance(trans_doc, dict):
        tlist = trans_doc.get("segments") or trans_doc.get("translations") or []
    elif isinstance(trans_doc, list):
        tlist = trans_doc
    else:
        tlist = []
    tmap = {str(t.get("id") or t.get("segment_id")): t for t in tlist}
    glossary = C.read_json(args.glossary, {}) if args.glossary and os.path.exists(args.glossary) else {}
    entries = glossary.get("entries", [])
    gmap = {e["source"]: e["target"] for e in entries}
    validation = C.read_json(args.validation, {})
    quality = C.read_json(args.quality, {})
    vby = {s["id"]: s for s in validation.get("segments", [])}

    rows = []
    for s in segs:
        t = tmap.get(s["id"], {})
        target = C.norm_ws(t.get("target") or "")
        status = str(t.get("status") or ("translated" if target else "untranslated"))
        if t.get("skip") or status.lower() in {"skip", "skipped", "not_prose", "omitted"}:
            status = "skipped"
        v = vby.get(s["id"], {})
        flags = list(v.get("flags") or [])
        terms = v.get("terms") or []
        anchor = {"page": s["page"], "start_char": s.get("start_char"),
                  "end_char": s.get("end_char")}
        rows.append({"id": s["id"], "page": s["page"], "paragraph": s["paragraph"],
                     "column": s.get("column", "unknown"), "source": s["text"],
                     "target": target, "status": status, "flags": flags,
                     "terms": terms, "anchor": anchor,
                     "notes": C.norm_ws(t.get("notes") or "")})

    # sentence-level anchors, written next to result.json so the file stays readable
    anchors = []
    for s in segs:
        spans = C.sentence_spans(s.get("text") or "")
        anchors.append({"id": s["id"], "page": s["page"], "paragraph": s["paragraph"],
                        "start_char": s.get("start_char"), "end_char": s.get("end_char"),
                        "sentence_count": len(spans), "sentences": spans})

    summary = {
        "segments": len(rows),
        "translated": sum(1 for r in rows if r["target"] and r["status"] != "skipped"),
        "skipped": sum(1 for r in rows if r["status"] == "skipped"),
        "coverage": validation.get("coverage", 0),
        "term_consistency": (validation.get("rates") or {}).get("term_consistency", 0),
        "number_retention": (validation.get("rates") or {}).get("number_retention", 0),
        "citation_retention": (validation.get("rates") or {}).get("citation_retention", 0),
        "negation_retention": (validation.get("rates") or {}).get("negation_retention", 0),
        "validation_errors": validation.get("error_count", 0),
        "flagged_segments": sum(1 for r in rows if r["flags"] and r["flags"] != ["skipped"]),
        "glossary_entries": len(entries),
    }
    uncertainty = []
    if ext.get("text_layer") is False:
        uncertainty.append({"item": "source_text_layer", "detail": "no usable text layer; OCR/manual review required"})
    if not entries:
        uncertainty.append({"item": "glossary", "detail": "no locked glossary supplied; terminology consistency not enforced"})
    for k in ("title", "authors", "year", "doi"):
        if not meta.get(k):
            uncertainty.append({"item": f"metadata_{k}", "detail": "not supplied in case.json"})
    if summary["validation_errors"]:
        uncertainty.append({"item": "validation_errors", "detail": f"{summary['validation_errors']} hard errors; see validation_report.json"})
    if validation.get("flag_counts"):
        uncertainty.append({"item": "review_flags", "detail": validation["flag_counts"]})
    if summary["skipped"]:
        uncertainty.append({"item": "skipped_segments", "detail": f"{summary['skipped']} segments marked skipped with reasons"})

    status = "success" if (validation.get("status") == "success" and quality.get("status") == "success"
                           and ext.get("text_layer", True)) else "partial"
    artifacts = {}

    # full translation.json
    translation = {"case_id": case.get("case_id") or ext.get("case_id", ""),
                   "schema_version": SCHEMA_VERSION, "paper": meta,
                   "languages": {"source": meta.get("source_lang", "en"), "target": meta.get("target_lang", "zh")},
                   "glossary": entries, "summary": summary,
                   "segments": rows, "uncertainty": uncertainty}
    C.write_json(os.path.join(args.out, "translation.json"), translation)
    artifacts["translation_json"] = "translation.json"

    # bilingual.md
    lines = [f"# Bilingual translation · {meta.get('title') or 'untitled'}", ""]
    lines.append(f"- source: {meta.get('source_lang','en')} → target: {meta.get('target_lang','zh')}")
    lines.append(f"- segments: {summary['segments']} · translated: {summary['translated']} · skipped: {summary['skipped']}")
    lines.append(f"- coverage: {summary['coverage']} · term consistency: {summary['term_consistency']}")
    lines.append("")
    for r in rows:
        lines.append(f"\n## {r['id']} · page {r['page']} · ¶{r['paragraph']}")
        lines.append(f"\n**EN** {r['source']}")
        lines.append(f"\n**ZH** {r['target'] or '[未翻译]'}")
        if r["terms"]:
            lines.append("\n> terms: " + "; ".join(f"{t['source']}→{t['target']}" for t in r["terms"]))
        if r["flags"]:
            lines.append("\n> flags: " + ", ".join(r["flags"]))
        if r["notes"]:
            lines.append(f"\n> note: {r['notes']}")
    with open(os.path.join(args.out, "bilingual.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    artifacts["bilingual_md"] = "bilingual.md"

    # bilingual.txt
    with open(os.path.join(args.out, "bilingual.txt"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["id", "page", "paragraph", "status", "source", "target", "terms", "flags", "notes"])
        for r in rows:
            w.writerow([r["id"], r["page"], r["paragraph"], r["status"], r["source"], r["target"],
                        "; ".join(f"{t['source']}={t['target']}" for t in r["terms"]),
                        ",".join(r["flags"]), r["notes"]])
    artifacts["bilingual_txt"] = "bilingual.txt"

    # locked glossary
    with open(os.path.join(args.out, "glossary.txt"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["source", "target", "category", "note"])
        for e in entries:
            w.writerow([e.get("source", ""), e.get("target", ""), e.get("category", ""), e.get("note", "")])
    artifacts["glossary_txt"] = "glossary.txt"

    # report.md
    rep = [f"# Translation QA report · {meta.get('title') or 'untitled'}", "",
           "| check | value |", "| --- | --- |"]
    for k, v in summary.items():
        rep.append(f"| {k} | {v} |")
    rep += ["", "## Flagged segments", ""]
    flagged = [r for r in rows if r["flags"] and r["flags"] != ["skipped"]]
    if not flagged:
        rep.append("No review flags.")
    for r in flagged[:40]:
        rep.append(f"- `{r['id']}` page {r['page']} ¶{r['paragraph']}: {', '.join(r['flags'])}")
    rep += ["", "## Method", "",
            "Source blocks were extracted with column-aware order and stable paragraph ids. "
            "The glossary was locked before translation; each target paragraph is checked for "
            "locked terms, numbers, units, formulas, citations and negation. Flags are review "
            "prompts, not proof of correctness.", "",
            "## Limits", "",
            "- Local quality index is a regression heuristic, not an official score.",
            "- Formulas and tables that are raster images cannot be verified from the text layer.",
            "- Human proofreading is still required for style and domain nuance."]
    with open(os.path.join(args.out, "translation_report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rep))
    artifacts["report_md"] = "translation_report.md"

    docx_path = os.path.join(args.out, "bilingual_report.docx")
    if write_docx(docx_path, meta, rows, summary):
        artifacts["docx"] = "bilingual_report.docx"
        if not args.no_preview:
            previews = render_preview(docx_path, args.out)
            artifacts["previews"] = [os.path.basename(p) for p in previews]
            if os.path.exists(os.path.splitext(docx_path)[0] + ".pdf"):
                artifacts["pdf"] = "bilingual_report.pdf"

    C.write_json(os.path.join(args.out, "anchors.json"),
                 {"case_id": translation["case_id"], "segments": anchors})
    artifacts["anchors_json"] = "anchors.json"

    # result.json
    result = {
        "case_id": translation["case_id"], "status": status, "schema_version": SCHEMA_VERSION,
        "paper": meta, "languages": translation["languages"],
        "translation": rows, "bilingual": rows, "segments": rows,
        "glossary": entries,
        "evidence": [{"segment_id": r["id"], "page": r["page"], "paragraph": r["paragraph"],
                      "start_char": r["anchor"]["start_char"], "end_char": r["anchor"]["end_char"],
                      "sentence_count": next((a["sentence_count"] for a in anchors
                                              if a["id"] == r["id"]), None),
                      "source_span": r["source"]} for r in rows],
        "quality": {"summary": summary, "local_quality_index": quality.get("local_quality_index"),
                    "report": quality},
        "validation": {"status": validation.get("status"), "errors": validation.get("error_count"),
                       "warnings": validation.get("warning_count"), "rates": validation.get("rates")},
        "uncertainty": uncertainty,
        "changes": [{"action": "extracted", "segments": len(segs)},
                    {"action": "glossary_locked", "entries": len(entries)},
                    {"action": "validated", "coverage": validation.get("coverage")},
                    {"action": "exported", "at": t0.isoformat()}],
        "artifacts": artifacts,
        "runtime": {"seconds": round((datetime.datetime.now(datetime.timezone.utc) - t0).total_seconds(), 2),
                    "model_calls": 0, "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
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
    if isinstance(declared, dict):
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
    print(json.dumps({"status": status, "segments": len(rows), "translated": summary["translated"],
                      "coverage": summary["coverage"], "validation": validation.get("status"),
                      "quality": quality.get("local_quality_index"), "artifacts": artifacts},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
