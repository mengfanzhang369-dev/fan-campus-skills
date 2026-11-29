#!/usr/bin/env python3
"""Validate model-produced assertions against the extracted text.

Every evidence span must be present in the source text (exact after whitespace
normalisation, or a close fuzzy match). The script records whether each span was
found and where, so a hallucinated quote cannot pass silently.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import npcommon as npc  # noqa: E402

SCHEMA_VERSION = "1.0"
ALLOWED_STATUS = {"accepted", "needs_review", "unverifiable"}
ALLOWED_POLARITY = {"positive", "negative"}
ALLOWED_MODALITY = {"asserted", "reported", "hypothesized", "predicted", "recommended", "unknown"}
ALLOWED_CONFIDENCE = {"high", "medium", "low", "unknown"}
ALLOWED_EVIDENCE_TYPE = {"direct", "inference", "context"}
ALLOWED_SUFFICIENCY = {"minimal_sufficient", "sufficient", "partial", "insufficient"}
PRONOUN_RE = re.compile(r"^(it|this|that|these|those|he|she|they|the study|the paper)$", re.I)


def _norm(s):
    return npc.norm_ws(s)


def load_pages(extraction_dir: str) -> tuple[dict[str, str], dict[int, list[dict]]]:
    pages = npc.read_json(os.path.join(extraction_dir, "pages.json"), [])
    by_page: dict[int, str] = {}
    paragraphs_by_page: dict[int, list[dict]] = {}
    paragraphs = npc.read_json(os.path.join(extraction_dir, "paragraphs.json"), [])
    for p in pages:
        by_page[p["page"]] = _norm(p.get("text", ""))
    for p in paragraphs:
        paragraphs_by_page.setdefault(p["page"], []).append(p)
    return by_page, paragraphs_by_page


def verify_evidence(ev: dict, by_page: dict[str, str], paras_by_page: dict[int, list[dict]]):
    span = _norm(ev.get("span", ""))
    page = ev.get("page")
    out = {"evidence_verified": False, "match": "none", "matched_page": None,
           "matched_paragraph": None, "issues": []}
    if not span:
        out["issues"].append("empty_evidence_span")
        return out
    page_text = by_page.get(page, "") if isinstance(page, int) else ""
    if page_text and span in page_text:
        out.update({"evidence_verified": True, "match": "exact_page", "matched_page": page})
        return out
    best = None
    if isinstance(page, int):
        for para in paras_by_page.get(page, []):
            ratio = difflib.SequenceMatcher(None, span, _norm(para["text"])).ratio()
            if best is None or ratio > best[0]:
                best = (ratio, para["paragraph"])
        if best and best[0] >= 0.88:
            out.update({"evidence_verified": True, "match": "fuzzy_paragraph",
                        "matched_page": page, "matched_paragraph": best[1]})
            out["issues"].append("fuzzy_evidence_match")
            return out
    # try the whole document as a last resort for a page-independent quote
    joined = "\n".join(by_page[p] for p in sorted(by_page))
    if joined and span in joined:
        out.update({"evidence_verified": True, "match": "exact_document"})
        return out
    out["issues"].append("evidence_span_not_in_source")
    return out


def check_digits_in_span(obj_text: str, span: str) -> bool:
    digits = set(re.findall(r"\d+(?:\.\d+)?", obj_text or ""))
    span_digits = set(re.findall(r"\d+(?:\.\d+)?", span or ""))
    return not digits or digits.issubset(span_digits)


def validate(assertions: list[dict], extraction_dir: str) -> dict:
    by_page, paras_by_page = load_pages(extraction_dir)
    results = []
    seen_ids: set[str] = set()
    for a in assertions:
        errors, warnings = [], []
        aid = a.get("id")
        if not aid:
            errors.append("missing_id")
        elif aid in seen_ids:
            errors.append(f"duplicate_id:{aid}")
        else:
            seen_ids.add(aid)
        if a.get("status") not in ALLOWED_STATUS:
            errors.append(f"invalid_status:{a.get('status')}")
        assertion = a.get("assertion") or {}
        subj = assertion.get("subject") or {}
        pred = assertion.get("predicate") or {}
        obj = assertion.get("object") or {}
        subj_text = (subj.get("text") or "").strip()
        pred_text = (pred.get("text") or "").strip()
        obj_text = (obj.get("text") or "").strip()
        if not subj_text:
            errors.append("subject_text_empty")
        if not pred_text:
            errors.append("predicate_text_empty")
        if not obj_text:
            errors.append("object_text_empty")
        rel = pred.get("relation")
        if not rel:
            rel, reason, mapped = npc.map_relation(pred_text)
            warnings.append(f"relation_auto_mapped:{reason}")
        if rel == "related_to":
            warnings.append("unmapped_relation")
        if assertion.get("polarity", "positive") not in ALLOWED_POLARITY:
            errors.append(f"invalid_polarity:{assertion.get('polarity')}")
        if assertion.get("modality", "asserted") not in ALLOWED_MODALITY:
            errors.append(f"invalid_modality:{assertion.get('modality')}")
        conf = assertion.get("confidence") or {}
        if conf.get("level", "unknown") not in ALLOWED_CONFIDENCE:
            errors.append(f"invalid_confidence:{conf.get('level')}")
        if not conf.get("basis"):
            warnings.append("confidence_basis_missing")
        if PRONOUN_RE.match(subj_text):
            warnings.append("pronoun_subject")
        if _norm(subj_text) == _norm(obj_text):
            warnings.append("subject_equals_object")

        evidence = a.get("evidence") or []
        ev_results = []
        if a.get("status") == "accepted" and not evidence:
            errors.append("accepted_assertion_has_no_evidence")
        for ev in evidence:
            evr = verify_evidence(ev, by_page, paras_by_page)
            if ev.get("page") is None or not isinstance(ev.get("page"), int):
                warnings.append("evidence_page_missing_or_invalid")
            if ev.get("evidence_type") not in ALLOWED_EVIDENCE_TYPE:
                warnings.append(f"evidence_type_unmapped:{ev.get('evidence_type')}")
            if ev.get("sufficiency") not in ALLOWED_SUFFICIENCY:
                warnings.append(f"evidence_sufficiency_unmapped:{ev.get('sufficiency')}")
            if not evr["evidence_verified"]:
                errors.append("evidence_span_not_in_source")
            elif not check_digits_in_span(obj_text, ev.get("span", "")):
                warnings.append("object_value_not_in_evidence_span")
            evr["evidence_index"] = len(ev_results)
            ev_results.append(evr)

        ok = not errors
        results.append({
            "id": aid, "ok": ok, "errors": errors, "warnings": warnings,
            "evidence_results": ev_results,
            "normalized": {"subject": _norm(subj_text), "predicate": _norm(pred_text),
                           "object": _norm(obj_text), "relation": rel},
        })
    report = {
        "schema_version": SCHEMA_VERSION,
        "assertion_count": len(assertions),
        "ok_count": sum(1 for r in results if r["ok"]),
        "error_count": sum(1 for r in results if not r["ok"]),
        "warning_count": sum(len(r["warnings"]) for r in results),
        "results": results,
    }
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assertions", required=True)
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    data = npc.read_json(args.assertions)
    assertions = data if isinstance(data, list) else data.get("assertions", [])
    if not isinstance(assertions, list):
        print("assertions file must be a JSON list or {\"assertions\": [...]}")
        return 2
    report = validate(assertions, args.extraction)
    os.makedirs(args.out, exist_ok=True)
    npc.write_json(os.path.join(args.out, "validation_report.json"), report)
    print(json.dumps({"assertion_count": report["assertion_count"],
                      "ok": report["ok_count"], "errors": report["error_count"],
                      "warnings": report["warning_count"]}, ensure_ascii=False, indent=2))
    return 1 if report["error_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
