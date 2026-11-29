#!/usr/bin/env python3
"""Produce sentence-level candidates from the extracted text.

These are a starting point for the model to refine into atomic assertions. The
seed itself is not a finished nanopublication: its predicate defaults to
"reports_value" and its subject/object are left unresolved so that nothing is
silently invented.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import npcommon as npc  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    sentences = npc.read_json(os.path.join(args.extraction, "sentences.json"), [])
    candidates = []
    for i, s in enumerate(sentences, start=1):
        candidates.append({
            "id": f"c{i}",
            "page": s["page"],
            "paragraph": s["paragraph"],
            "sentence_index": s["sentence_index"],
            "start_char": s["start_char"],
            "end_char": s["end_char"],
            "sentence": s["text"],
            "provisional_assertion": {
                "subject": {"text": None, "type": "entity"},
                "predicate": {"text": "reports", "relation": "reports_value", "iri": None},
                "object": {"text": s["text"], "type": "claim"},
            },
            "status": "needs_refinement",
        })
    npc.write_json(os.path.join(args.out, "candidates.json"), candidates)
    lines = ["# Candidate sentences (refine into atomic assertions)\n\n"]
    for c in candidates:
        lines.append(f"- **{c['id']}** (p{c['page']} ¶{c['paragraph']} s{c['sentence_index']}): {c['sentence']}\n")
    with open(os.path.join(args.out, "candidates.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(lines))
    print(f"wrote {len(candidates)} candidates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
