#!/usr/bin/env python3
"""Completeness check for the introduction/related-work writing result.

Verifies the four required parts exist, background claims have a citation or
basis, contributions have evidence, and references carry metadata. Read-only:
writes a JSON report.

Usage:
    python3 check_intro.py --intro intro.json --out OUTDIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REQUIRED_KEYS = ["draft", "background", "related_work", "gap",
                 "contributions", "references"]
REF_METADATA = ["authors", "title", "year"]


def check(data: dict) -> dict:
    missing = [k for k in REQUIRED_KEYS if k not in data or not data[k]]

    claims = (data.get("background", {}) or {}).get("claims", [])
    claims_no_cite = [c.get("text", "?") for c in claims
                      if not str(c.get("citation", "")).strip()
                      and not str(c.get("basis", "")).strip()]

    contributions = data.get("contributions", [])
    contributions_no_evidence = [c.get("id", "?") for c in contributions
                                 if not (c.get("evidence") and c["evidence"])]

    refs = data.get("references", [])
    refs_no_metadata = [r.get("id", "?") for r in refs
                        if any(not r.get(k) for k in REF_METADATA)]

    # citation ids used in claims must exist in references
    ref_ids = {r.get("id") for r in refs}
    dangling_citations = sorted({
        c.get("citation") for c in claims
        if c.get("citation") and c["citation"] not in ref_ids
    })

    gap = data.get("gap", {}) or {}
    gap_no_derivation = not str(gap.get("derivation", "")).strip()

    ok = not (missing or claims_no_cite or contributions_no_evidence
              or refs_no_metadata or dangling_citations or gap_no_derivation)
    return {
        "status": "PASS" if ok else "FAIL",
        "ok": ok,
        "missing_elements": missing,
        "claims_without_citation_or_basis": len(claims_no_cite),
        "contributions_without_evidence": contributions_no_evidence,
        "references_without_metadata": refs_no_metadata,
        "dangling_citations": list(dangling_citations),
        "gap_without_derivation": gap_no_derivation,
        "counts": {"related_work_groups": len(data.get("related_work", [])),
                   "references": len(refs), "contributions": len(contributions)},
        "note": "Heuristic check only; presence of citation/evidence/metadata is "
                "checked, not whether each is correct.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check intro-result completeness.")
    ap.add_argument("--intro", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    data = json.loads(Path(args.intro).read_text(encoding="utf-8"))
    report = check(data)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "intro_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "ok": report["ok"],
                      "missing_elements": report["missing_elements"],
                      "dangling_citations": report["dangling_citations"],
                      "contributions_without_evidence": report["contributions_without_evidence"]},
                     ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
