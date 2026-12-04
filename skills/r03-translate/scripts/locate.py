#!/usr/bin/env python3
"""Walk a finished translation back to the exact characters of the source page.

The report claims a page, a paragraph and a character span for every segment.
This script takes those claims and cuts them out of the extracted page text
again, so a reviewer can see the quote instead of trusting the report:

    python3 scripts/locate.py --verify                     # check every anchor
    python3 scripts/locate.py --id p3.b2.1                 # show one segment
    python3 scripts/locate.py --id p3.b2.1 --sentence 2    # show one sentence
    python3 scripts/locate.py --grep metformin             # which segments use it

Exit code is 0 when every anchor resolves and 1 when one does not.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def load(output: str, extraction: str) -> tuple[dict, dict[int, str]]:
    result = C.read_json(os.path.join(output, "result.json"), {}) or {}
    anchors_path = os.path.join(output, "anchors.json")
    anchors = C.read_json(anchors_path, {}) or {}
    pages = C.read_json(os.path.join(extraction, "pages.json"), []) or []
    page_text = {int(p.get("page", i + 1)): p.get("text", "") for i, p in enumerate(pages)}
    by_id = {a["id"]: a for a in anchors.get("segments", [])}
    if not by_id:
        for row in result.get("translation") or result.get("segments") or []:
            spans = C.sentence_spans(row.get("source") or "")
            by_id[row["id"]] = {"id": row["id"], "page": row.get("page"),
                                "paragraph": row.get("paragraph"),
                                "start_char": (row.get("anchor") or {}).get("start_char"),
                                "end_char": (row.get("anchor") or {}).get("end_char"),
                                "sentence_count": len(spans), "sentences": spans}
    return {"result": result, "anchors": by_id, "pages": page_text}, page_text


def resolve(doc: dict, seg_id: str) -> tuple[str, dict | None]:
    seg = doc["anchors"].get(seg_id)
    if not seg:
        return "missing_id", None
    page = seg.get("page")
    text = doc["pages"].get(int(page)) if page is not None else None
    if text is None:
        return "missing_page", seg
    start, end = seg.get("start_char"), seg.get("end_char")
    if start is None or end is None:
        return "missing_offsets", seg
    quote = text[int(start):int(end)]
    source = next((r.get("source") or "" for r in
                   (doc["result"].get("translation") or doc["result"].get("segments") or [])
                   if r.get("id") == seg_id), "")
    if C.norm_ws(quote) == C.norm_ws(source) and quote:
        return "verified", seg
    # offsets drifted: try to find the same text once, so the report can say so
    probe = C.norm_ws(source)[:80]
    if probe and probe in C.norm_ws(text):
        return "offset_drift", seg
    return "mismatch", seg


def show(doc: dict, seg_id: str, sentence: int | None, state: str, seg: dict) -> None:
    row = next((r for r in (doc["result"].get("translation") or doc["result"].get("segments") or [])
                if r.get("id") == seg_id), {})
    print(f"id={seg_id} page={seg.get('page')} paragraph={seg.get('paragraph')} "
          f"span=[{seg.get('start_char')},{seg.get('end_char')}) anchor={state}")
    if not sentence:
        print(f"target: {row.get('target') or '(none)'}")
    for sp in seg.get("sentences") or []:
        if sentence and sp["i"] != sentence:
            continue
        print(f"  s{sp['i']} [{sp['start']},{sp['end']}): {sp['text']}")
    if sentence:
        print(f"target: {row.get('target') or '(none)'}")
        print("note: sentence spans are source-side; the target is paragraph-level. "
              "Read the target paragraph against the sentence you asked for.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default="/app/output")
    ap.add_argument("--extraction", default="")
    ap.add_argument("--id", default="")
    ap.add_argument("--sentence", type=int, default=0)
    ap.add_argument("--grep", default="")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    extraction = args.extraction or os.path.join(args.output, "extraction")
    doc, _ = load(args.output, extraction)
    if not doc["anchors"]:
        print("no anchors found: run export.py first (writes anchors.json)", file=sys.stderr)
        return 1

    if args.grep:
        needle = args.grep.lower()
        hits = [a for a in doc["anchors"].values()
                if needle in " ".join(s["text"] for s in a.get("sentences") or []).lower()]
        for a in hits:
            print(f"{a['id']}  page={a['page']} paragraph={a['paragraph']}  "
                  f"sentences={a.get('sentence_count')}")
        print(f"{len(hits)} segment(s) contain {args.grep!r}")
        return 0 if hits else 1

    if args.id:
        state, seg = resolve(doc, args.id)
        if seg is None:
            print(f"unknown segment id: {args.id}", file=sys.stderr)
            return 1
        show(doc, args.id, args.sentence or None, state, seg)
        return 0 if state == "verified" else 1

    counts: dict[str, int] = {}
    for seg_id in doc["anchors"]:
        state, _ = resolve(doc, seg_id)
        counts[state] = counts.get(state, 0) + 1
        if state != "verified":
            print(f"{seg_id}: {state}")
    total = sum(counts.values())
    ok = counts.get("verified", 0)
    print(f"anchors_verified={ok}/{total} " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
