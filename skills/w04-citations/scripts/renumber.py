#!/usr/bin/env python3
"""Renumber numeric citations by first appearance and rebuild the text."""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def fmt_numbers(nums: list[int]) -> str:
    nums = sorted(set(nums))
    if not nums:
        return ""
    # compress runs of three or more
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j+1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append(f"{nums[i]}-{nums[j]}")
        else:
            out.extend(str(n) for n in nums[i:j+1])
        i = j + 1
    return ",".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extraction", required=True)
    ap.add_argument("--match", required=True)
    ap.add_argument("--library", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--style", default="numeric", choices=["numeric", "author_year"])
    args = ap.parse_args()
    paragraphs = C.read_json(os.path.join(args.extraction, "manuscript.json"), [])
    citations = C.read_json(os.path.join(args.extraction, "citations.json"), [])
    match = C.read_json(args.match, {})
    lib = C.read_json(args.library, {})
    records = {r["id"]: r for r in lib.get("records", [])}
    by_cid = {m["citation_id"]: m for m in match.get("records", [])}
    by_pid = {}
    for c in citations:
        by_pid.setdefault(c["paragraph_id"], []).append(c)

    assigned = {}
    order = []
    for c in citations:
        m = by_cid.get(c["id"], {})
        if m.get("status") != "matched":
            continue
        for rid in m.get("targets", []):
            if rid not in assigned:
                assigned[rid] = len(assigned) + 1
                order.append(rid)
    index_map = lib.get("index_map", {})
    old_to_new = {str(old): assigned[rid] for old, rid in index_map.items() if rid in assigned}
    out_paras = []
    unresolved = []
    for p in paragraphs:
        text = p["text"]
        for c in sorted(by_pid.get(p["id"], []), key=lambda x: x["start"], reverse=True):
            m = by_cid.get(c["id"], {})
            if m.get("status") != "matched":
                unresolved.append({"citation_id": c["id"], "paragraph_id": p["id"],
                                   "raw": c["raw"], "status": m.get("status", "unmatched")})
                continue
            nums = [assigned[rid] for rid in m.get("targets", []) if rid in assigned]
            if not nums:
                unresolved.append({"citation_id": c["id"], "paragraph_id": p["id"],
                                   "raw": c["raw"], "status": "no_number"})
                continue
            replacement = f"[{fmt_numbers(nums)}]" if args.style == "numeric" else c["raw"]
            text = text[:c["start"]] + replacement + text[c["end"]:]
        out_paras.append({**p, "text": text})
    with open(os.path.join(args.out, "manuscript_renumbered.md"), "w", encoding="utf-8") as fh:
        for p in out_paras:
            if p.get("is_heading"):
                fh.write(f"\n## {p['text']}\n\n")
            else:
                fh.write(f"{p['text']}\n\n")
    if args.style == "author_year":
        order = sorted(order, key=lambda rid: ((C.first_surname(records.get(rid, {})) or "").lower(),
                                               C.year_of(records.get(rid, {})) or 0,
                                               records.get(rid, {}).get("title") or ""))
    C.write_json(os.path.join(args.out, "manuscript_renumbered.json"), out_paras)
    numbers = sorted(assigned.values())
    report = {"style": args.style, "assigned": len(assigned),
              "max_number": max(numbers) if numbers else 0,
              "continuous": numbers == list(range(1, len(numbers) + 1)),
              "order": order, "old_to_new": old_to_new,
              "unresolved": unresolved,
              "records": [{"id": rid, "number": assigned[rid],
                           "title": records.get(rid, {}).get("title", "")} for rid in order]}
    C.write_json(os.path.join(args.out, "renumber.json"), report)
    print({k: report[k] for k in ("style", "assigned", "max_number", "continuous")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
