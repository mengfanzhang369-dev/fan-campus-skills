#!/usr/bin/env python3
"""Export the renumbered manuscript, reference lists and structured result."""
from __future__ import annotations

import argparse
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
import format_refs as F  # noqa: E402

SCHEMA_VERSION = "1.0"
ALIASES = {
    "case_id": ["case_id", "caseId", "id", "案例编号"],
    "manuscript": ["manuscript", "revised_manuscript", "稿件", "改稿", "正文"],
    "citations": ["citations", "citation_map", "引用", "引用映射"],
    "references": ["references", "bibliography", "reference_list", "参考文献", "文献表"],
    "numbering": ["numbering", "renumber", "编号", "编号更新"],
    "duplicates": ["duplicates", "dedupe", "去重", "重复条目"],
    "quality": ["quality", "validation", "质量", "校验"],
    "evidence": ["evidence", "sources", "证据", "来源"],
    "status": ["status", "运行状态", "状态"],
    "uncertainty": ["uncertainty", "uncertainties", "不确定性"],
    "artifacts": ["artifacts", "files", "产物", "文件"],
}


def write_docx(path: str, meta: dict, paragraphs: list[dict], references: list[str],
               citation_rows: list[dict], summary: dict) -> bool:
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
    doc.add_heading("Manuscript with synchronized citations", level=0)
    p = doc.add_paragraph()
    p.add_run(meta.get("title") or "(title not provided)").bold = True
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
        cells[0].text = str(k); cells[1].text = str(v)
    for para in paragraphs:
        if para.get("is_heading"):
            doc.add_heading(para["text"], level=2)
        else:
            doc.add_paragraph(para["text"])
    doc.add_heading("References", level=1)
    for ref in references:
        doc.add_paragraph(ref)
    if citation_rows:
        doc.add_heading("Citation map (first 40)", level=1)
        t = doc.add_table(rows=1, cols=4)
        try:
            t.style = "Light Grid Accent 1"
        except Exception:
            t.style = "Table Grid"
        for i, h in enumerate(("id", "raw", "status", "targets")):
            t.rows[0].cells[i].text = h
        for row in citation_rows[:40]:
            cells = t.add_row().cells
            cells[0].text = str(row.get("citation_id", ""))
            cells[1].text = str(row.get("raw", ""))
            cells[2].text = str(row.get("status", ""))
            cells[3].text = "; ".join(row.get("targets", []))
    doc.add_heading("Limits", level=1)
    doc.add_paragraph("This file was produced by deterministic scripts from the supplied manuscript "
                      "and library. Unresolved citations, missing metadata and weak claim matches are "
                      "listed in the issue report; human confirmation is still required.")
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
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir)
                  if f.startswith("report_preview") and f.endswith(".png"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--library", required=True)
    ap.add_argument("--match", required=True)
    ap.add_argument("--renumber", required=True)
    ap.add_argument("--validation", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()
    case = C.read_json(args.case, {})
    meta = C.paper_metadata(case)
    lib = C.read_json(args.library, {})
    match = C.read_json(args.match, {})
    ren = C.read_json(args.renumber, {})
    val = C.read_json(args.validation, {})
    paragraphs = C.read_json(os.path.join(args.out, "manuscript_renumbered.json"), [])
    records = lib.get("records", [])
    by_id = {r["id"]: r for r in records}
    number_by_id = {x["id"]: x["number"] for x in ren.get("records", [])}
    order = ren.get("order", [])
    ref_lines = []
    for rid in order:
        if rid in by_id:
            prefix = "" if ren.get("style") == "author_year" else f"[{number_by_id.get(rid, '?')}] "
            ref_lines.append(prefix + F.gbt(by_id[rid]))
    if not ref_lines:
        ref_lines = [f"[{i}] {F.gbt(by_id[rid])}" for i, rid in enumerate(order, start=1) if rid in by_id]

    # manuscript text
    lines = []
    for p in paragraphs:
        lines.append(("## " + p["text"]) if p.get("is_heading") else p["text"])
    manuscript_text = "\n\n".join(lines)
    manuscript_text += "\n\n## References\n\n" + "\n".join(ref_lines)
    with open(os.path.join(args.out, "manuscript_cited.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# {meta.get('title') or 'Manuscript'}\n\n")
        if meta.get("authors"):
            fh.write("; ".join(meta["authors"]) + "\n\n")
        fh.write(manuscript_text + "\n")

    citation_rows = []
    for m in match.get("records", []):
        citation_rows.append({"citation_id": m["citation_id"], "paragraph_id": m["paragraph_id"],
                              "raw": m["raw"], "status": m["status"],
                              "targets": m.get("targets", []),
                              "sentence": m.get("sentence", "")})
    with open(os.path.join(args.out, "citation_map.txt"), "w", encoding="utf-8") as fh:
        fh.write("citation_id\tparagraph\traw\tstatus\ttargets\tsentence\n")
        for m in citation_rows:
            fh.write("\t".join([m["citation_id"], m["paragraph_id"], m["raw"], m["status"],
                                ",".join(m["targets"]), m["sentence"].replace("\t", " ")]) + "\n")

    issues = []
    for e in val.get("errors", []):
        issues.append("ERROR " + json.dumps(e, ensure_ascii=False))
    for w in val.get("warnings", []):
        issues.append("WARN  " + json.dumps(w, ensure_ascii=False))
    for c in lib.get("clusters", []):
        issues.append("MERGE " + json.dumps(c, ensure_ascii=False))
    with open(os.path.join(args.out, "issues.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(issues) + ("\n" if issues else "no issues\n"))

    summary = {"citations": val.get("citation_count", 0), "matched": val.get("matched", 0),
               "missing": val.get("missing_count", 0), "ambiguous": val.get("ambiguous_count", 0),
               "references": len(order), "duplicates_merged": lib.get("duplicate_count", 0),
               "numbering_continuous": val.get("numbering_continuous", False),
               "metadata_completeness": (val.get("rates") or {}).get("metadata_completeness", 0),
               "claim_support": (val.get("rates") or {}).get("claim_support", 0)}
    report = [f"# Citation management report · {meta.get('title') or 'untitled'}", "",
              "| check | value |", "| --- | --- |"]
    for k, v in summary.items():
        report.append(f"| {k} | {v} |")
    report += ["", "## Duplicate merges", ""]
    if lib.get("clusters"):
        for c in lib["clusters"]:
            report.append(f"- `{c['canonical_id']}`: {c['reason']}; members {', '.join(c['members'])}")
    else:
        report.append("No duplicate clusters.")
    report += ["", "## Unresolved citations", ""]
    if match.get("missing") or match.get("ambiguous"):
        for m in (match.get("missing") or []) + (match.get("ambiguous") or []):
            report.append(f"- `{m['citation_id']}` {m['raw']} ({m['status']})")
    else:
        report.append("None.")
    report += ["", "## Method", "",
               "Citations are extracted with stable paragraph ids, resolved to canonical records, "
               "renumbered by first appearance, and checked for numbering continuity, metadata "
               "and claim-level token overlap. Flags are review prompts, not proof of correctness.", "",
               "## Limits", "",
               "- Claim support uses lexical overlap only; domain-specific paraphrase needs human review.",
               "- DOI syntax is checked; external existence is not claimed without a lookup.",
               "- Reference lists embedded only as scanned images cannot be parsed."]
    with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(report))

    # references.json with formatted variants
    refs = []
    for rid in order:
        if rid not in by_id:
            continue
        r = by_id[rid]
        refs.append({**r, "number": number_by_id.get(rid),
                     "gbt": F.gbt(r), "apa": F.apa(r),
                     "bibtex": F.bibtex(r), "ris": F.ris(r)})
    C.write_json(os.path.join(args.out, "references.json"), refs)

    artifacts = {}
    docx_path = os.path.join(args.out, "manuscript_cited.docx")
    if write_docx(docx_path, meta, paragraphs, ref_lines, citation_rows, summary):
        artifacts["docx"] = "manuscript_cited.docx"
        if not args.no_preview:
            previews = render_preview(docx_path, args.out)
            artifacts["previews"] = [os.path.basename(p) for p in previews]
            if os.path.exists(os.path.splitext(docx_path)[0] + ".pdf"):
                artifacts["pdf"] = "manuscript_cited.pdf"

    uncertainty = []
    if match.get("missing_count"):
        uncertainty.append({"item": "unresolved_citations", "detail": f"{match['missing_count']} markers unresolved"})
    if match.get("ambiguous_count"):
        uncertainty.append({"item": "ambiguous_citations", "detail": f"{match['ambiguous_count']} markers ambiguous"})
    if match.get("uncited_count"):
        uncertainty.append({"item": "uncited_records", "detail": f"{match['uncited_count']} library records not cited"})
    if (val.get("rates") or {}).get("metadata_completeness", 1) < 0.95:
        uncertainty.append({"item": "metadata_incomplete", "detail": "some records miss title/author/year/journal"})
    for k in ("title", "authors", "year", "doi"):
        if not meta.get(k):
            uncertainty.append({"item": f"metadata_{k}", "detail": "not supplied in case.json"})
    if not lib.get("records"):
        uncertainty.append({"item": "library", "detail": "no bibliography records parsed"})
    if val.get("warnings"):
        weak = [w for w in val["warnings"] if w.get("warning") == "weak_claim_match"]
        if weak:
            uncertainty.append({"item": "weak_claim_match", "detail": f"{len(weak)} citations have low lexical overlap"})

    status = "success" if val.get("status") == "success" else "partial"
    result = {
        "case_id": case.get("case_id") or "",
        "status": status, "schema_version": SCHEMA_VERSION,
        "paper": meta,
        "manuscript": manuscript_text,
        "citations": citation_rows,
        "references": refs,
        "numbering": ren,
        "duplicates": lib.get("clusters", []),
        "quality": {"summary": summary, "validation": val},
        "evidence": [{"citation_id": m["citation_id"], "paragraph_id": m["paragraph_id"],
                      "sentence": m.get("sentence", ""), "targets": m.get("targets", [])}
                     for m in citation_rows],
        "uncertainty": uncertainty,
        "changes": [{"action": "extracted", "paragraphs": len(paragraphs),
                     "citations": len(citation_rows)},
                    {"action": "deduped", "input": lib.get("input_count", 0),
                     "canonical": lib.get("canonical_count", 0)},
                    {"action": "renumbered", "assigned": ren.get("assigned", 0)}],
        "artifacts": artifacts,
        "runtime": {"seconds": 0, "model_calls": 0,
                    "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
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
    print({"status": status, "citations": len(citation_rows), "references": len(refs),
           "duplicates": len(lib.get("clusters", [])), "artifacts": artifacts})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
