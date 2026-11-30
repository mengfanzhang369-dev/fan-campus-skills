#!/usr/bin/env python3
"""Anchor completeness check for structured reading notes.

Verifies that every outline entry, every required card field and every
knowledge note carries a non-empty anchor (at least a section). Read-only:
writes a JSON report.

Usage:
    python3 check_anchors.py --notes notes.json --out OUTDIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

CARD_KEYS = ["research_question", "data", "methods", "findings", "conclusions", "limitations"]


def _anchor_ok(anchor) -> bool:
    return isinstance(anchor, dict) and bool(str(anchor.get("section", "")).strip())


def check(notes: dict) -> dict:
    unanchored_outline = [o.get("id", "?") for o in notes.get("outline", [])
                          if not _anchor_ok(o.get("anchor"))]
    unanchored_notes = [n.get("id", "?") for n in notes.get("notes", [])
                        if not _anchor_ok(n.get("anchor"))]

    card = notes.get("card", {}) or {}
    missing_card = [k for k in CARD_KEYS if k not in card or not card[k]]
    unanchored_card = []
    for k in CARD_KEYS:
        v = card.get(k)
        if isinstance(v, list):
            for i, item in enumerate(v):
                if not _anchor_ok((item or {}).get("anchor")):
                    unanchored_card.append(f"{k}[{i}]")
        elif isinstance(v, dict):
            if not _anchor_ok(v.get("anchor")):
                unanchored_card.append(k)

    ok = not (unanchored_outline or unanchored_notes or missing_card or unanchored_card)
    return {
        "status": "PASS" if ok else "FAIL",
        "ok": ok,
        "missing_card_fields": missing_card,
        "unanchored_outline": unanchored_outline,
        "unanchored_card": unanchored_card,
        "unanchored_notes": unanchored_notes,
        "counts": {"outline": len(notes.get("outline", [])),
                   "notes": len(notes.get("notes", []))},
        "note": "Heuristic check only; anchor presence is checked, not whether the "
                "anchor points to the correct location.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check anchor completeness of reading notes.")
    ap.add_argument("--notes", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    data = json.loads(Path(args.notes).read_text(encoding="utf-8"))
    report = check(data)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "anchor_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "ok": report["ok"],
                      "missing_card_fields": report["missing_card_fields"],
                      "unanchored_notes": report["unanchored_notes"]},
                     ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
