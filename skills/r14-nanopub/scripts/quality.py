#!/usr/bin/env python3
"""Heuristic quality checks on assertions and their evidence.

These are reproducible flags, not proof of correctness. A flag asks the model or
a human to re-check; it never deletes an assertion.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import npcommon as npc  # noqa: E402

STOP = {"the", "and", "for", "with", "was", "were", "are", "has", "have", "had",
        "that", "this", "these", "those", "from", "into", "using", "between",
        "than", "after", "before", "over", "under", "through", "during", "also"}
NEGATION = re.compile(r"\b(not|no|neither|nor|without|absence|absent|failed to|fail to)\b", re.I)
HEDGE = re.compile(r"\b(may|might|could|suggests|suggesting|suggest|possibly|likely|appears|appeared|potential)\b", re.I)


def tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(t) > 2 and t not in STOP}


def check_assertion(a: dict, meta: dict, seen: set[tuple]) -> tuple[list[str], list[str]]:
    flags, notes = [], []
    assertion = a.get("assertion") or {}
    subj = (assertion.get("subject") or {}).get("text") or ""
    obj = (assertion.get("object") or {}).get("text") or ""
    rel = (assertion.get("predicate") or {}).get("relation") or "related_to"
    modality = assertion.get("modality", "asserted")
    polarity = assertion.get("polarity", "positive")
    evidence = a.get("evidence") or []
    joined_evidence = " ".join(e.get("span", "") for e in evidence)

    # atomicity
    if len(npc.norm_ws(obj)) > 320:
        flags.append("overbroad_object")
    if obj.lower().count(" and ") > 2:
        flags.append("possibly_compound_object")

    # evidence lexical support
    a_tok = tokens(subj + " " + obj)
    e_tok = tokens(joined_evidence)
    if e_tok:
        overlap = len(a_tok & e_tok) / max(1, min(len(a_tok), len(e_tok)))
        if overlap < 0.18:
            flags.append("weak_evidence_overlap")

    # polarity / modality agreement with the evidence wording
    if polarity == "positive" and NEGATION.search(joined_evidence):
        flags.append("polarity_conflict_with_evidence")
    if modality == "asserted" and HEDGE.search(joined_evidence):
        flags.append("modality_conflict_with_evidence")

    if rel == "related_to":
        flags.append("unmapped_relation")

    # duplicates
    key = (npc.norm_ws(subj).lower(), rel, npc.norm_ws(obj).lower())
    if key in seen:
        flags.append("duplicate_assertion")
    else:
        seen.add(key)

    # source completeness (only when the case metadata is absent)
    if not meta.get("title"):
        notes.append("paper_title_missing")
    if not meta.get("authors"):
        notes.append("paper_authors_missing")
    if not meta.get("year"):
        notes.append("paper_year_missing")
    if not meta.get("doi"):
        notes.append("paper_doi_missing")

    return flags, notes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assertions", required=True)
    ap.add_argument("--metadata", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    data = npc.read_json(args.assertions)
    assertions = data if isinstance(data, list) else data.get("assertions", [])
    meta = npc.read_json(args.metadata, {})
    seen: set[tuple] = set()
    per = []
    flag_counts: dict[str, int] = {}
    for a in assertions:
        flags, notes = check_assertion(a, meta, seen)
        for f in flags:
            flag_counts[f] = flag_counts.get(f, 0) + 1
        per.append({"id": a.get("id"), "flags": flags, "notes": notes})
    report = {
        "assertion_count": len(assertions),
        "flagged_count": sum(1 for p in per if p["flags"]),
        "flag_counts": flag_counts,
        "results": per,
        "flags_are_review_prompts_not_errors": True,
    }
    os.makedirs(args.out, exist_ok=True)
    npc.write_json(os.path.join(args.out, "quality_report.json"), report)
    print(f"flagged {report['flagged_count']}/{report['assertion_count']} assertions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
