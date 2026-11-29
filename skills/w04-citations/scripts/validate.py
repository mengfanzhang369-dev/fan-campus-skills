#!/usr/bin/env python3
"""Validate citation resolution, numbering, metadata and claim-level support."""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

TOKEN = re.compile(r"[A-Za-z]{3,}|[\u4e00-\u9fff]{2,}")


def tokens(s: str) -> set[str]:
    return {t.lower() for t in TOKEN.findall(s or "")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--library", required=True)
    ap.add_argument("--match", required=True)
    ap.add_argument("--renumber", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    citations = C.read_json(os.path.join(args.extraction, "citations.json"), [])
    lib = C.read_json(args.library, {})
    match = C.read_json(args.match, {})
    ren = C.read_json(args.renumber, {})
    records = lib.get("records", [])
    by_id = {r["id"]: r for r in records}
    errors, warnings, issues = [], [], []
    checks_total = checks_ok = 0
    for r in records:
        missing = []
        for f in ("title", "authors", "year"):
            if not r.get(f):
                missing.append(f)
        if r.get("type") in {"journal", "conference"} and not r.get("journal"):
            missing.append("journal")
        required = 3 + (1 if r.get("type") in {"journal", "conference"} else 0)
        checks_total += required
        checks_ok += required - len(missing)
        if missing:
            warnings.append({"id": r["id"], "warning": "metadata_missing",
                             "fields": missing, "title": r.get("title")})
        doi = r.get("doi") or ""
        if doi and not C.DOI_RE.match(doi):
            errors.append({"id": r["id"], "error": "doi_invalid", "doi": doi})
        y = C.year_of(r)
        if y and not (1800 <= y <= 2100):
            errors.append({"id": r["id"], "error": "year_out_of_range", "year": y})
        if not r.get("title") or not r.get("authors"):
            warnings.append({"id": r["id"], "warning": "suspicious_record",
                             "detail": "missing title or authors"})

    # claim-level support
    support = 0
    for m in match.get("records", []):
        if m.get("status") != "matched":
            continue
        sent = tokens(m.get("sentence", ""))
        best = 0.0
        for rid in m.get("targets", []):
            rec = by_id.get(rid, {})
            rt = tokens((rec.get("title") or "") + " " + (rec.get("abstract") or ""))
            if rt:
                best = max(best, len(sent & rt) / len(rt))
        if best >= 0.08:
            support += 1
        else:
            warnings.append({"citation_id": m.get("citation_id"), "warning": "weak_claim_match",
                             "score": round(best, 4), "sentence": m.get("sentence", "")[:160],
                             "targets": m.get("targets", [])})
    matched = match.get("matched", 0)
    citation_count = match.get("citation_count", 0)
    resolution = matched / citation_count if citation_count else 0.0
    claim_support = support / matched if matched else 0.0
    numbering_ok = bool(ren.get("continuous")) and ren.get("assigned", 0) > 0
    if not numbering_ok:
        errors.append({"error": "numbering_not_continuous",
                       "assigned": ren.get("assigned"), "max": ren.get("max_number")})
    if match.get("missing_count", 0):
        errors.append({"error": "unresolved_citations", "count": match["missing_count"]})
    if match.get("ambiguous_count", 0):
        errors.append({"error": "ambiguous_citations", "count": match["ambiguous_count"]})
    metadata_rate = checks_ok / checks_total if checks_total else 0.0
    if metadata_rate < 0.95:
        warnings.append({"warning": "metadata_completeness_low", "rate": round(metadata_rate, 4)})
    status = "success" if (not errors and resolution >= 0.999 and numbering_ok and
                           metadata_rate >= 0.95 and matched > 0) else "partial"
    report = {"status": status,
              "citation_count": citation_count, "matched": matched,
              "missing_count": match.get("missing_count", 0),
              "ambiguous_count": match.get("ambiguous_count", 0),
              "uncited_count": match.get("uncited_count", 0),
              "record_count": len(records),
              "assigned_numbers": ren.get("assigned", 0),
              "numbering_continuous": numbering_ok,
              "rates": {"citation_resolution": round(resolution, 4),
                        "numbering_integrity": 1.0 if numbering_ok else 0.0,
                        "metadata_completeness": round(metadata_rate, 4),
                        "claim_support": round(claim_support, 4)},
              "errors": errors, "warnings": warnings,
              "error_count": len(errors), "warning_count": len(warnings)}
    C.write_json(os.path.join(args.out, "validation_report.json"), report)
    print({k: report[k] for k in ("status", "citation_count", "matched", "missing_count",
                                  "ambiguous_count", "assigned_numbers", "rates")})
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
