#!/usr/bin/env python3
"""Validate a bilingual translation against the segmented source and glossary.

Hard errors: missing/duplicate/unknown segment ids, empty target, altered source.
Review warnings: glossary violation, lost number/unit/formula/citation/negation,
strengthened hedge, implausible length ratio, untranslated segment.

    python3 scripts/validate.py --translations work/translations.json \
        --extraction output/extraction --glossary work/glossary.json \
        --out output
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

UNIT_MAP = {
    "mg": ["毫克", "mg"], "kg": ["千克", "公斤", "kg"], "g": ["克", "g"],
    "ml": ["毫升", "ml", "mL"], "mL": ["毫升", "ml", "mL"], "L": ["升", "L"],
    "mm": ["毫米", "mm"], "cm": ["厘米", "cm"], "μm": ["微米", "μm", "um"],
    "um": ["微米", "μm", "um"], "nm": ["纳米", "nm"], "°C": ["摄氏度", "℃", "°C"],
    "h": ["小时", "h"], "min": ["分钟", "min"], "s": ["秒", "s"],
    "day": ["天", "日", "day"], "days": ["天", "日", "days"],
    "week": ["周", "星期", "week"], "weeks": ["周", "星期", "weeks"],
    "month": ["月", "month"], "months": ["月", "months"],
    "year": ["年", "year"], "years": ["年", "years"],
}
SKIP_UNITS = {"m", "g", "s", "h", "L"}


def load_translations(path: str) -> tuple[list[dict], list[str]]:
    data = C.read_json(path, None)
    errors = []
    if data is None:
        return [], ["translations_json_unreadable"]
    if isinstance(data, dict):
        segs = data.get("segments") or data.get("translations") or []
    elif isinstance(data, list):
        segs = data
    else:
        return [], ["translations_json_wrong_type"]
    if not isinstance(segs, list):
        return [], ["segments_not_list"]
    return segs, errors


def contains_term(text: str, term: str) -> bool:
    if not term:
        return False
    if re.search(r"[A-Za-z]", term):
        return bool(C.term_pattern(term).search(text or ""))
    return term in (text or "")


def citation_present(kind: str, marker: str, target: str) -> bool:
    t = target or ""
    compact_t = re.sub(r"\s+", "", t)
    m = re.sub(r"\s+", "", marker)
    if kind == "bracket":
        return m in compact_t
    if kind == "cite":
        return marker in t or m in compact_t
    if kind == "doi":
        return marker in t
    if kind in {"figure", "table", "equation"}:
        num = re.search(r"\d+", marker)
        if not num or num.group(0) not in t:
            return False
        if kind == "figure":
            return bool(re.search(r"图|Fig", t, re.I))
        if kind == "table":
            return bool(re.search(r"表|Table", t, re.I))
        return bool(re.search(r"式|Eq", t, re.I))
    if kind == "author_year":
        year = re.search(r"\d{4}", marker)
        return bool(year and year.group(0) in t)
    return m in compact_t


def check_segment(seg: dict, glossary: dict[str, str]) -> tuple[list[str], dict]:
    src = C.norm_ws(seg.get("source") or "")
    tgt = C.norm_ws(seg.get("target") or "")
    flags = []
    detail = {"term_total": 0, "term_hits": 0, "number_total": 0, "number_hits": 0,
              "citation_total": 0, "citation_hits": 0, "formula_total": 0, "formula_hits": 0,
              "negation_total": 0, "negation_hits": 0, "terms": []}
    if not tgt:
        return ["target_empty"], detail

    if len(src.split()) >= 4 and C.norm_ws(src).lower() == tgt.lower():
        flags.append("untranslated")

    # terminology
    hits = C.find_terms(src, glossary)
    for term_src, term_tgt in hits:
        detail["term_total"] += 1
        present = contains_term(tgt, term_tgt)
        if present:
            detail["term_hits"] += 1
        else:
            flags.append("term_missing")
        detail["terms"].append({"source": term_src, "target": term_tgt, "present": present})

    # numbers
    src_nums = C.digits(src); tgt_nums = set(C.digits(tgt))
    detail["number_total"] = len(src_nums)
    for n in src_nums:
        if n in tgt_nums:
            detail["number_hits"] += 1
        else:
            flags.append("number_missing")
    if "%" in src and not re.search(r"%|百分之", tgt):
        flags.append("percent_missing")

    # units
    for u in set(re.findall(r"\b(?:mg|kg|ml|mL|mm|cm|μm|um|nm|°C|days?|weeks?|months?|years?)\b", src)):
        if u in SKIP_UNITS:
            continue
        opts = UNIT_MAP.get(u, [u])
        if not any(o in tgt for o in opts):
            flags.append("unit_missing")

    # citations
    for kind, marker in C.citations(src):
        detail["citation_total"] += 1
        if citation_present(kind, marker, tgt):
            detail["citation_hits"] += 1
        else:
            flags.append(f"citation_missing:{kind}")

    # formulas
    for f in C.formulas(src):
        detail["formula_total"] += 1
        inner = f.strip("$").strip("\\()[]")
        compact_f, compact_t = re.sub(r"\s+", "", f), re.sub(r"\s+", "", tgt)
        if f in tgt or (inner and inner in tgt) or compact_f in compact_t:
            detail["formula_hits"] += 1
        else:
            flags.append("formula_missing")

    # negation / hedge
    if C.NEG_EN.search(src):
        detail["negation_total"] = 1
        if C.NEG_ZH.search(tgt):
            detail["negation_hits"] = 1
        else:
            flags.append("negation_missing")
    if C.HEDGE_EN.search(src) and C.ASSERT_ZH.search(tgt):
        flags.append("hedge_strengthened")

    # length sanity (English source vs Chinese target)
    ratio = len(re.sub(r"\s", "", tgt)) / max(1, len(re.sub(r"\s", "", src)))
    detail["length_ratio"] = round(ratio, 3)
    if ratio < 0.15 or ratio > 2.5:
        flags.append("length_ratio_outlier")

    return list(dict.fromkeys(flags)), detail


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--translations", required=True)
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--glossary", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    segments = C.read_json(os.path.join(args.extraction, "segments.json"), [])
    glossary_doc = C.read_json(args.glossary, {}) if args.glossary and os.path.exists(args.glossary) else {}
    glossary = {e["source"]: e["target"] for e in glossary_doc.get("entries", [])
                if e.get("source") and e.get("target")}
    trans, load_errors = load_translations(args.translations)
    src_by_id = {s["id"]: s for s in segments}
    errors, warnings = [], []
    by_id: dict[str, dict] = {}
    duplicates = []
    for i, t in enumerate(trans):
        tid = C.norm_ws(str(t.get("id") or t.get("segment_id") or ""))
        if not tid:
            errors.append({"index": i, "error": "segment_id_empty"}); continue
        if tid in by_id:
            duplicates.append(tid); continue
        by_id[tid] = t
    for tid in duplicates:
        errors.append({"id": tid, "error": "duplicate_segment"})
    unknown = [tid for tid in by_id if tid not in src_by_id]
    for tid in unknown:
        errors.append({"id": tid, "error": "unknown_segment"})

    results = []
    translated = skipped = 0
    totals = {"term_total": 0, "term_hits": 0, "number_total": 0, "number_hits": 0,
              "citation_total": 0, "citation_hits": 0, "formula_total": 0, "formula_hits": 0,
              "negation_total": 0, "negation_hits": 0}
    flag_counts: dict[str, int] = {}
    for seg in segments:
        tid = seg["id"]
        t = by_id.get(tid)
        if t is None:
            errors.append({"id": tid, "error": "missing_segment"})
            results.append({"id": tid, "status": "missing", "flags": ["missing_segment"]})
            continue
        src = C.norm_ws(t.get("source") or "")
        if src and C.norm_ws(src) != C.norm_ws(seg["text"]):
            errors.append({"id": tid, "error": "source_changed"})
        status = str(t.get("status") or "").lower()
        is_skip = bool(t.get("skip")) or status in {"skip", "skipped", "not_prose", "omitted"}
        if is_skip:
            reason = C.norm_ws(t.get("skip_reason") or t.get("reason") or "")
            if not reason:
                warnings.append({"id": tid, "warning": "skip_without_reason"})
            skipped += 1
            results.append({"id": tid, "status": "skipped", "skip_reason": reason,
                            "flags": ["skipped"]})
            continue
        merged = dict(t)
        merged["source"] = seg["text"]
        flags, detail = check_segment(merged, glossary)
        if not C.norm_ws(t.get("target") or ""):
            errors.append({"id": tid, "error": "target_empty"})
        else:
            translated += 1
        for k in totals:
            totals[k] += int(detail.get(k, 0) or 0)
        for f in flags:
            flag_counts[f] = flag_counts.get(f, 0) + 1
        results.append({"id": tid, "status": "translated", "flags": flags,
                        "page": seg["page"], "paragraph": seg["paragraph"], **detail})

    glossary_total = totals["term_total"]
    number_rate = totals["number_hits"] / totals["number_total"] if totals["number_total"] else 1.0
    citation_rate = totals["citation_hits"] / totals["citation_total"] if totals["citation_total"] else 1.0
    term_rate = totals["term_hits"] / glossary_total if glossary_total else 1.0
    negation_rate = totals["negation_hits"] / totals["negation_total"] if totals["negation_total"] else 1.0
    coverage = translated / max(1, len(segments) - skipped)

    # anchor integrity: cut the claimed span out of the page text again
    pages = C.read_json(os.path.join(args.extraction, "pages.json"), []) or []
    page_text = {int(p.get("page", i + 1)): p.get("text", "") for i, p in enumerate(pages)}
    anchor_total = anchor_hits = 0
    for seg in segments:
        start, end = seg.get("start_char"), seg.get("end_char")
        if seg.get("page") is None or start is None or end is None or not page_text:
            continue
        text = page_text.get(int(seg["page"]))
        if text is None:
            continue
        anchor_total += 1
        if C.norm_ws(text[int(start):int(end)]) == C.norm_ws(seg["text"]):
            anchor_hits += 1
        else:
            warnings.append({"id": seg["id"], "warning": "anchor_unresolved"})
    anchor_rate = anchor_hits / anchor_total if anchor_total else None

    report = {
        "schema_version": "1.0",
        "segment_count": len(segments), "translated": translated, "skipped": skipped,
        "coverage": round(coverage, 4),
        "error_count": len(errors), "warning_count": len(warnings),
        "errors": errors, "warnings": warnings,
        "flag_counts": flag_counts,
        "rates": {"term_consistency": round(term_rate, 4),
                  "number_retention": round(number_rate, 4),
                  "anchor_verified": round(anchor_rate, 4) if anchor_rate is not None else None,
                  "citation_retention": round(citation_rate, 4),
                  "negation_retention": round(negation_rate, 4)},
        "totals": totals,
        "glossary_entries": len(glossary),
        "segments": results,
    }
    report["status"] = "success" if (not errors and coverage >= 0.999 and
                                      term_rate >= 0.999 and number_rate >= 0.999 and
                                      citation_rate >= 0.999 and negation_rate >= 0.999) else "partial"
    C.write_json(os.path.join(args.out, "validation_report.json"), report)
    print(json.dumps({k: report[k] for k in ("status", "segment_count", "translated", "coverage",
                                             "error_count", "warning_count", "rates")},
                     ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
