#!/usr/bin/env python3
"""Build the final machine-readable nanopublication output.

Inputs are the validated assertions, quality report, paper metadata and the
extracted text. Outputs are JSON, TriG (RDF), TSV, a Markdown report and, when
python-docx/LibreOffice are available, an editable DOCX report with a rendered
preview.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import npcommon as npc  # noqa: E402

SCHEMA_VERSION = "1.0"
NP = "http://www.nanopub.org/nschema#"


def _esc_turtle(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _is_literal_object(obj: dict) -> bool:
    t = (obj.get("type") or "").lower()
    text = (obj.get("text") or "").strip()
    return t in {"value", "literal", "metric", "number", "measurement", "claim"} or \
        bool(re.fullmatch(r"[+-]?\d+(?:\.\d+)?\s*(?:%|mg|g|ml|mm|nm|μ|days?|years?|times)?", text, re.I))


def object_ntriples(obj: dict, case_id: str, aid: str) -> str:
    if _is_literal_object(obj):
        return '"' + _esc_turtle(obj.get("text") or "") + '"'
    return "<" + npc.entity_iri(case_id, aid, "o", obj.get("text") or "") + ">"


def build_trig(case_id: str, meta: dict, nps: list[dict]) -> str:
    lines = [
        "@prefix np: <http://www.nanopub.org/nschema#> .",
        "@prefix prov: <http://www.w3.org/ns/prov#> .",
        "@prefix dct: <http://purl.org/dc/terms/> .",
        "@prefix pav: <http://purl.org/pav/> .",
        "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        f"@prefix npub: <http://purl.org/np/local/{npc.slug(case_id)}/> .",
        "",
    ]
    for np_ in nps:
        aid = np_["id"]
        ass = np_.get("assertion") or {}
        subj = ass.get("subject") or {}
        pred = ass.get("predicate") or {}
        obj = ass.get("object") or {}
        subj_iri = npc.entity_iri(case_id, aid, "s", subj.get("text") or "")
        pred_iri = npc.relation_iri(pred.get("relation") or "related_to")
        obj_nt = object_ntriples(obj, case_id, aid)
        lines.append(f"npub:Assertion_{aid} {{")
        lines.append(f"    <{subj_iri}> <{pred_iri}> {obj_nt} .")
        for q in ass.get("qualifiers") or []:
            qp = (q.get("predicate") or "has_qualifier")
            q_iri = npc.relation_iri(npc.slug(qp))
            qo = (q.get("object") or "").strip()
            lines.append(f"    <{subj_iri}> <{q_iri}> \"{_esc_turtle(qo)}\" .")
        if ass.get("polarity") == "negative":
            lines.append(f"    <{subj_iri}> <{npc.relation_iri('has_polarity')}> \"negative\" .")
        lines.append("}")
        lines.append("")
        prov = np_.get("provenance") or {}
        lines.append(f"npub:Provenance_{aid} {{")
        for i, ev in enumerate(np_.get("evidence") or []):
            ev_iri = f"npub:Evidence_{aid}_{i}"
            lines.append(f"    npub:Assertion_{aid} prov:wasDerivedFrom {ev_iri} .")
            lines.append(f"    {ev_iri} a prov:Entity ;")
            lines.append(f"        rdfs:label \"{_esc_turtle(ev.get('span') or '')}\" ;")
            if ev.get("page") is not None:
                lines.append(f"        npub:hasPage \"{ev.get('page')}\" ;")
            if ev.get("paragraph") is not None:
                lines.append(f"        npub:hasParagraph \"{ev.get('paragraph')}\" ;")
            lines.append(f"        npub:hasEvidenceType \"{ev.get('evidence_type', 'direct')}\" ;")
            lines.append(f"        npub:hasSufficiency \"{ev.get('sufficiency', 'sufficient')}\" .")
        lines.append(f"    npub:Assertion_{aid} npub:assertionStatus \"{np_.get('status','accepted')}\" .")
        lines.append("}")
        lines.append("")
        pub = np_.get("publication_info") or {}
        lines.append(f"npub:Pubinfo_{aid} {{")
        lines.append(f"    npub:Assertion_{aid} pav:createdBy \"{_esc_turtle(pub.get('creator','nanopub-skill'))}\" ;")
        lines.append(f"        dct:created \"{pub.get('published', datetime.date.today().isoformat())}\" ;")
        lines.append(f"        dct:license <{pub.get('license','http://creativecommons.org/licenses/by/4.0/')}> ;")
        lines.append(f"        npub:version \"{pub.get('version','1.0')}\" .")
        lines.append("}")
        lines.append("")
        lines.append(f"npub:Head_{aid} {{")
        lines.append(f"    npub:Head_{aid} a np:Nanopublication ;")
        lines.append(f"        np:hasAssertion npub:Assertion_{aid} ;")
        lines.append(f"        np:hasProvenance npub:Provenance_{aid} ;")
        lines.append(f"        np:hasPublicationInfo npub:Pubinfo_{aid} .")
        lines.append("}")
        lines.append("")
    return "\n".join(lines)


def build_tsv(nps: list[dict]) -> str:
    rows = ["id\tsubject\trelation\tobject\tpolarity\tmodality\tpage\tparagraph\tevidence_span\tconfidence\tstatus\tflags"]
    for np_ in nps:
        ass = np_.get("assertion") or {}
        subj = (ass.get("subject") or {}).get("text") or ""
        pred = (ass.get("predicate") or {})
        obj = (ass.get("object") or {}).get("text") or ""
        ev = (np_.get("evidence") or [{}])[0]
        conf = ass.get("confidence") or {}
        flags = ";".join(np_.get("flags") or [])
        cells = [np_["id"], subj, pred.get("relation", "related_to"), obj,
                 ass.get("polarity", "positive"), ass.get("modality", "asserted"),
                 str(ev.get("page", "")), str(ev.get("paragraph", "")),
                 ev.get("span", ""), conf.get("level", "unknown"), np_.get("status", ""), flags]
        rows.append("\t".join(c.replace("\t", " ").replace("\n", " ") for c in cells))
    return "\n".join(rows) + "\n"


def build_markdown(case_id: str, meta: dict, nps: list[dict], report: dict) -> str:
    out = [f"# Nanopublication evidence report — {case_id}", ""]
    out += [f"- title: {meta.get('title') or 'unknown'}",
            f"- authors: {', '.join(meta.get('authors') or []) or 'unknown'}",
            f"- year: {meta.get('year') or 'unknown'}",
            f"- DOI: {meta.get('doi') or 'unknown'}", ""]
    for np_ in nps:
        ass = np_.get("assertion") or {}
        subj = (ass.get("subject") or {}).get("text") or ""
        pred = (ass.get("predicate") or {})
        obj = (ass.get("object") or {}).get("text") or ""
        out.append(f"## {np_['id']} — {np_.get('status','')}")
        out.append(f"**{subj}** {pred.get('text','relates to')} → **{obj}**")
        out.append(f"- relation: `{pred.get('relation','related_to')}`; polarity: {ass.get('polarity','positive')}; modality: {ass.get('modality','asserted')}")
        for ev in np_.get("evidence") or []:
            out.append(f"- p{ev.get('page','?')} ¶{ev.get('paragraph','?')} [{ev.get('evidence_type','direct')}] «{ev.get('span','')}»")
        if np_.get("flags"):
            out.append(f"- flags: {', '.join(np_['flags'])}")
        out.append("")
    return "\n".join(out)


def build_docx(md_text: str, out_path: str) -> bool:
    try:
        import docx
    except Exception:
        return False
    doc = docx.Document()
    doc.add_heading("Nanopublication evidence report", level=0)
    for block in md_text.split("\n"):
        line = block.rstrip()
        if not line:
            continue
        if line.startswith("# "):
            doc.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=2)
        elif line.startswith("- "):
            doc.add_paragraph(line[2:], style="List Bullet")
        else:
            doc.add_paragraph(line)
    doc.save(out_path)
    return True


def render_preview(docx_path: str, out_dir: str) -> dict:
    soffice = shutil.which("soffice")
    if not soffice:
        return {"status": "unavailable", "reason": "soffice missing"}
    try:
        subprocess.run([soffice, "--headless", "--norestore", "--convert-to", "pdf",
                        "--outdir", out_dir, docx_path], check=True, capture_output=True, timeout=240)
    except Exception as exc:
        return {"status": "failed", "reason": f"{type(exc).__name__}"}
    pdf = os.path.join(out_dir, os.path.splitext(os.path.basename(docx_path))[0] + ".pdf")
    pngs = []
    if os.path.exists(pdf) and shutil.which("pdftoppm"):
        try:
            subprocess.run(["pdftoppm", "-png", "-r", "90", "-f", "1", "-l", "2",
                            pdf, os.path.join(out_dir, "report_preview")],
                           check=True, capture_output=True, timeout=120)
            pngs = sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir)
                          if f.startswith("report_preview") and f.endswith(".png"))
        except Exception:
            pass
    return {"status": "success", "pdf": pdf, "png": pngs}


def fill_contract(contract, values):
    if isinstance(contract, dict):
        fields = contract.get("fields") or list(contract.keys())
    elif isinstance(contract, list):
        fields = contract
    else:
        fields = []
    aliases = {
        "assertions": "assertions", "nanopublications": "nanopublications",
        "nanopublication": "nanopublications", "assertion": "assertions",
        "evidence": "evidence", "sources": "sources", "paper": "paper",
        "metadata": "paper", "answer": "answer", "result": "answer",
        "quality": "quality", "quality_report": "quality",
        "status": "status", "uncertainty": "uncertainty", "case_id": "case_id",
        "changes": "changes", "artifacts": "artifacts",
        "断言": "assertions", "证据": "evidence", "来源": "sources", "状态": "status",
        "不确定项": "uncertainty",
    }
    filled, unmapped = {}, []
    for f in fields:
        name = str(f.get("name") or f.get("field")) if isinstance(f, dict) else str(f)
        target = aliases.get(name.lower().strip())
        if target and target in values:
            filled[name] = values[target]
        else:
            unmapped.append(name)
    return filled, unmapped


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--assertions", required=True)
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--validation", required=True)
    ap.add_argument("--quality", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()
    t0 = time.time()

    case = npc.read_json(args.case, {})
    case_id = str(case.get("case_id") or os.path.splitext(os.path.basename(args.case))[0])
    meta = npc.read_json(os.path.join(args.extraction, "metadata.json"), npc.paper_metadata(case))
    extraction = npc.read_json(os.path.join(args.extraction, "extraction.json"), {})
    data = npc.read_json(args.assertions)
    assertions = data if isinstance(data, list) else data.get("assertions", [])
    validation = npc.read_json(args.validation, {})
    quality = npc.read_json(args.quality, {})
    val_by_id = {r["id"]: r for r in validation.get("results", [])}
    quality_by_id = {r["id"]: r for r in quality.get("results", [])}

    os.makedirs(args.out, exist_ok=True)
    nps = []
    for i, a in enumerate(assertions, start=1):
        aid = a.get("id") or f"a{i}"
        ass = a.get("assertion") or {}
        pred = ass.get("predicate") or {}
        rel = pred.get("relation")
        if not rel:
            rel, _reason, _mapped = npc.map_relation(pred.get("text") or "")
        pred["relation"] = rel
        pred.setdefault("iri", npc.relation_iri(rel))
        evidence = a.get("evidence") or []
        vr = val_by_id.get(aid, {})
        for j, ev in enumerate(evidence):
            evr = vr.get("evidence_results", [])[j] if j < len(vr.get("evidence_results", [])) else {}
            ev["evidence_verified"] = evr.get("evidence_verified", False)
            ev["match"] = evr.get("match", "none")
        flags = list(a.get("flags") or [])
        flags += list(quality_by_id.get(aid, {}).get("flags", []))
        flags += [w for w in vr.get("warnings", []) if w not in flags]
        flags = list(dict.fromkeys(flags))
        np_ = {
            "id": aid,
            "iri": f"http://purl.org/np/local/{npc.slug(case_id)}/{aid}",
            "status": a.get("status", "needs_review"),
            "assertion": {
                "subject": ass.get("subject") or {},
                "predicate": pred,
                "object": ass.get("object") or {},
                "qualifiers": ass.get("qualifiers") or [],
                "polarity": ass.get("polarity", "positive"),
                "modality": ass.get("modality", "asserted"),
                "confidence": ass.get("confidence") or {},
            },
            "evidence": evidence,
            "provenance": a.get("provenance") or {
                "method": "deepseek+nanopub-skill", "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
            "publication_info": a.get("publication_info") or {
                "creator": "nanopub-skill v1.0",
                "license": "http://creativecommons.org/licenses/by/4.0/",
                "version": "1.0",
                "published": datetime.date.today().isoformat()},
            "flags": flags,
            "errors": vr.get("errors", []),
        }
        nps.append(np_)

    err_count = validation.get("error_count", 0)
    accepted = sum(1 for n in nps if n["status"] == "accepted")
    text_layer = bool(extraction.get("text_layer", True))
    status = "failed" if not nps else ("success" if err_count == 0 and text_layer and accepted > 0 else "partial")

    uncertainty = []
    if not text_layer:
        uncertainty.append("PDF text layer absent or mostly empty; assertions must be reviewed against rendered pages (OCR/vision).")
    if err_count:
        uncertainty.append(f"{err_count} assertion-level validation errors remain; see validation_report.json.")
    flagged = quality.get("flagged_count", 0)
    if flagged:
        uncertainty.append(f"{flagged} assertions carry quality flags to re-check.")
    for k, v in {"title": "title", "authors": "authors", "year": "year", "doi": "DOI"}.items():
        if not meta.get(v):
            uncertainty.append(f"paper {k} not available in case.json; source metadata is incomplete.")

    trig = build_trig(case_id, meta, nps)
    md = build_markdown(case_id, meta, nps, quality)
    with open(os.path.join(args.out, "nanopublications.trig"), "w", encoding="utf-8") as fh:
        fh.write(trig)
    with open(os.path.join(args.out, "assertions.tsv"), "w", encoding="utf-8") as fh:
        fh.write(build_tsv(nps))
    with open(os.path.join(args.out, "evidence_report.md"), "w", encoding="utf-8") as fh:
        fh.write(md)

    preview = {"status": "skipped"}
    docx_path = os.path.join(args.out, "evidence_report.docx")
    if not args.no_preview and build_docx(md, docx_path):
        preview = render_preview(docx_path, args.out)

    artifacts = [
        {"path": "nanopublications.json", "kind": "nanopublications"},
        {"path": "nanopublications.trig", "kind": "rdf_trig"},
        {"path": "assertions.tsv", "kind": "assertions_table"},
        {"path": "evidence_report.md", "kind": "evidence_report"},
    ]
    if os.path.exists(docx_path):
        artifacts.append({"path": "evidence_report.docx", "kind": "editable_office_report"})
    if preview.get("pdf"):
        artifacts.append({"path": os.path.basename(preview["pdf"]), "kind": "report_preview_pdf"})
    artifacts += [{"path": os.path.basename(p), "kind": "report_preview_page"} for p in preview.get("png", [])]

    compact = []
    for n in nps:
        ass = n.get("assertion") or {}
        ev0 = (n.get("evidence") or [{}])[0]
        compact.append({
            "id": n["id"], "status": n["status"],
            "subject": (ass.get("subject") or {}).get("text"),
            "relation": (ass.get("predicate") or {}).get("relation", "related_to"),
            "object": (ass.get("object") or {}).get("text"),
            "polarity": ass.get("polarity", "positive"),
            "modality": ass.get("modality", "asserted"),
            "page": ev0.get("page"), "paragraph": ev0.get("paragraph"),
        })
    compact_evidence = [{"assertion_id": n["id"],
                         "evidence": [{"page": e.get("page"), "paragraph": e.get("paragraph"),
                                       "span": e.get("span"), "verified": e.get("evidence_verified")}
                                      for e in n["evidence"]]} for n in nps]
    result = {
        "case_id": case_id,
        "status": status,
        "schema_version": SCHEMA_VERSION,
        "paper": meta,
        "extraction_summary": {k: extraction.get(k) for k in
                               ("source", "pages", "pages_extracted", "paragraphs", "sentences", "text_layer")
                               if k in extraction},
        "nanopublications": nps,
        "assertions": compact,
        "evidence": compact_evidence,
        "answer": {"assertions": compact},
        "quality": {"summary": {k: quality.get(k) for k in ("assertion_count", "flagged_count", "flag_counts")},
                    "report": quality},
        "validation": {"schema_version": validation.get("schema_version"),
                       "ok": validation.get("ok_count"), "errors": validation.get("error_count"),
                       "warnings": validation.get("warning_count")},
        "sources": {"metadata": meta, "extraction": args.extraction,
                    "materials": extraction.get("source_files", [])},
        "uncertainty": uncertainty,
        "changes": [{"action": "validated_and_exported", "assertions": len(nps),
                     "validation_errors": err_count}],
        "artifacts": artifacts,
        "runtime": {"seconds": round(time.time() - t0, 2), "model_calls": 0,
                    "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
        "output_contract": {"declared": case.get("output_contract") or {}, "filled": {}, "unmapped": []},
    }
    filled, unmapped = fill_contract(result["output_contract"]["declared"], result)
    result["output_contract"]["filled"] = filled
    result["output_contract"]["unmapped"] = unmapped
    if unmapped:
        result["uncertainty"].append("unmapped output_contract fields: " + ", ".join(unmapped))

    npc.write_json(os.path.join(args.out, "nanopublications.json"),
                   {"schema_version": SCHEMA_VERSION, "case_id": case_id, "paper": meta,
                    "nanopublications": nps, "quality": quality, "uncertainty": uncertainty,
                    "status": status})
    npc.write_json(os.path.join(args.out, "result.json"), result)
    print(json.dumps({"case_id": case_id, "status": status, "assertions": len(nps),
                      "accepted": accepted, "validation_errors": err_count,
                      "quality_flags": flagged}, ensure_ascii=False, indent=2))
    return 0 if status in ("success", "partial") else 1


if __name__ == "__main__":
    raise SystemExit(main())
