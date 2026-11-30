#!/usr/bin/env python3
"""Completeness check for the literature knowledge graph result.

Verifies every entity and relation carries source_id/paragraph_id/quote,
relation endpoints exist, and at least three queries are present. Read-only:
writes a JSON report.

Usage:
    python3 check_graph.py --graph graph.json --out OUTDIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

EVIDENCE_FIELDS = ["source_id", "paragraph_id", "quote"]


def _has_evidence(item: dict) -> bool:
    return all(str(item.get(k, "")).strip() for k in EVIDENCE_FIELDS)


def check(data: dict) -> dict:
    entities = data.get("entities", [])
    relations = data.get("relations", [])
    entity_ids = {e.get("id") for e in entities}

    entities_no_evidence = [e.get("id", "?") for e in entities if not _has_evidence(e)]
    relations_no_evidence = [r.get("id", "?") for r in relations if not _has_evidence(r)]
    dangling_endpoints = [r.get("id", "?") for r in relations
                          if r.get("source") not in entity_ids
                          or r.get("target") not in entity_ids]
    queries = data.get("queries", [])
    # A query is valid if it returns results, or explains the absence via `unresolved`.
    queries_no_results = [q.get("id", "?") for q in queries
                          if not q.get("results") and not q.get("unresolved")]
    # Only require evidence for queries that actually return a result subgraph.
    queries_no_evidence = [q.get("id", "?") for q in queries
                           if q.get("results") and not q.get("evidence")]

    ok = (not entities_no_evidence and not relations_no_evidence
          and not dangling_endpoints and len(queries) >= 3
          and not queries_no_results and not queries_no_evidence)
    return {
        "status": "PASS" if ok else "FAIL",
        "ok": ok,
        "entities_without_evidence": entities_no_evidence,
        "relations_without_evidence": relations_no_evidence,
        "dangling_endpoints": dangling_endpoints,
        "query_count": len(queries),
        "queries_without_results": queries_no_results,
        "queries_without_evidence": queries_no_evidence,
        "note": "Heuristic check only; presence of evidence fields and query coverage is "
                "checked, not the correctness of each value.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check graph-result completeness.")
    ap.add_argument("--graph", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    data = json.loads(Path(args.graph).read_text(encoding="utf-8"))
    report = check(data)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "graph_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "ok": report["ok"],
                      "query_count": report["query_count"],
                      "entities_without_evidence": report["entities_without_evidence"],
                      "dangling_endpoints": report["dangling_endpoints"]},
                     ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
