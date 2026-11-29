#!/usr/bin/env python3
"""Resolve in-text citation markers to canonical library records."""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--library", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    citations = C.read_json(os.path.join(args.extraction, "citations.json"), [])
    lib = C.read_json(args.library, {})
    records = lib.get("records", [])
    index_map = lib.get("index_map", {})
    by_id = {r["id"]: r for r in records}
    by_key = {}
    for r in records:
        for k in [r.get("key")] + list(r.get("merged_from") or []):
            if k:
                by_key[str(k).lower()] = r["id"]

    resolved, missing, ambiguous = [], [], []
    used = set()
    for c in citations:
        targets, unresolved, amb = [], [], []
        if c["kind"] == "numeric":
            for n in c.get("numbers", []):
                rid = index_map.get(str(n))
                if rid:
                    targets.append(rid)
                else:
                    unresolved.append(f"number:{n}")
        elif c["kind"] == "latex":
            for k in c.get("keys", []):
                rid = by_key.get(k.lower())
                if rid:
                    targets.append(rid)
                else:
                    unresolved.append(f"key:{k}")
        elif c["kind"] == "author_year":
            for part in c.get("author_year", []):
                cands = [r for r in records
                         if C.first_surname(r).lower() == part["author"].lower()
                         and (C.year_of(r) == part["year"]
                              or part["year"] in (r.get("merged_years") or []))]
                if len(cands) == 1:
                    targets.append(cands[0]["id"])
                elif len(cands) > 1:
                    ranked = sorted(cands, key=lambda r: -C.title_sim(c.get("sentence", ""), r.get("title", "")))
                    if len(ranked) > 1 and C.title_sim(c.get("sentence", ""), ranked[0].get("title", "")) >= 0.30:
                        targets.append(ranked[0]["id"])
                    else:
                        amb.append({"author": part["author"], "year": part["year"],
                                    "candidates": [r["id"] for r in cands]})
                else:
                    unresolved.append(f"author_year:{part['author']}{part['year']}")
        targets = list(dict.fromkeys(targets))
        if amb:
            status = "ambiguous"
        elif unresolved or not targets:
            status = "missing"
        else:
            status = "matched"
        entry = {"citation_id": c["id"], "paragraph_id": c["paragraph_id"],
                 "section": c.get("section", ""), "sentence": c.get("sentence", ""),
                 "raw": c["raw"], "kind": c["kind"], "targets": targets,
                 "status": status, "unresolved": unresolved, "ambiguous": amb,
                 "evidence": [{"id": rid, "title": by_id[rid].get("title"),
                               "doi": by_id[rid].get("doi")} for rid in targets]}
        resolved.append(entry)
        used.update(targets)
        if status == "missing":
            missing.append(entry)
        if status == "ambiguous":
            ambiguous.append(entry)

    uncited = [{"id": r["id"], "title": r.get("title"), "doi": r.get("doi")}
               for r in records if r["id"] not in used]
    result = {"citation_count": len(citations), "matched": sum(1 for x in resolved if x["status"] == "matched"),
              "missing_count": len(missing), "ambiguous_count": len(ambiguous),
              "uncited_count": len(uncited), "records": resolved,
              "missing": missing, "ambiguous": ambiguous, "uncited": uncited,
              "record_count": len(records)}
    C.write_json(os.path.join(args.out, "match.json"), result)
    print({k: result[k] for k in ("citation_count", "matched", "missing_count",
                                  "ambiguous_count", "uncited_count", "record_count")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
