#!/usr/bin/env python3
"""Extract manuscript paragraphs and in-text citation markers with stable ids."""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def read_manuscript(path: str) -> tuple[str, str]:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return C.extract_docx(path), "docx"
    if ext == ".pdf":
        return C.extract_pdf(path), "pdf"
    return C.extract_text(path), ext.lstrip(".") or "txt"


def is_heading(p: str) -> bool:
    s = p.strip()
    if s.startswith("#"):
        return True
    if len(s) <= 90 and not s.endswith((".", "。", ";", "；", ",", "，")) and \
            (s.isupper() or re.match(r"^\d+(?:\.\d+)*\s+\S", s) or
             re.match(r"^(Abstract|Introduction|Methods|Results|Discussion|Conclusion|"
                      r"References|Acknowledg|摘要|引言|方法|结果|讨论|结论|参考文献|致谢)", s, re.I)):
        return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manuscript", default="")
    args = ap.parse_args()
    case = C.read_json(args.case, {})
    base = os.path.dirname(os.path.abspath(args.case))
    materials, hints = C.find_materials(case, base)
    manuscript = args.manuscript
    if not manuscript:
        preferred = [p for p in materials if hints.get(p) and any(
            k in hints[p].lower() for k in ("manuscript", "paper", "draft", "article", "source"))]
        manuscript = (preferred or [p for p in materials if not p.lower().endswith(
            (".bib", ".ris"))] or materials or [""])[0]
    if not manuscript or not os.path.isfile(manuscript):
        res = {"status": "failed", "reason": "no manuscript file found", "materials": materials}
        C.write_json(os.path.join(args.out, "extraction", "extraction.json"), res)
        print(res)
        return 1
    text, fmt = read_manuscript(manuscript)
    paragraphs = C.split_paragraphs(text)
    if not paragraphs:
        res = {"status": "failed", "reason": "manuscript produced no paragraphs",
               "source": manuscript, "format": fmt}
        C.write_json(os.path.join(args.out, "extraction", "extraction.json"), res)
        print(res)
        return 1
    section = ""
    rows, citations = [], []
    for i, p in enumerate(paragraphs, start=1):
        pid = f"m{i:03d}"
        head = is_heading(p)
        if head:
            section = re.sub(r"^#+\s*", "", p).strip()
            p = section
        marks = C.extract_citations(p)
        for j, m in enumerate(marks, start=1):
            cid = f"c{i:03d}.{j}"
            citations.append({"id": cid, "paragraph_id": pid, "section": section,
                              "sentence": C.sentence_at(p, m["start"]),
                              "raw": m["raw"], "kind": m["kind"],
                              "numbers": m.get("numbers", []), "keys": m.get("keys", []),
                              "author_year": m.get("author_year", []),
                              "start": m["start"], "end": m["end"]})
        rows.append({"id": pid, "section": section, "text": p,
                     "is_heading": head, "citation_ids": [c["id"] for c in citations
                                                          if c["paragraph_id"] == pid]})
    ext_dir = os.path.join(args.out, "extraction")
    C.write_json(os.path.join(ext_dir, "manuscript.json"), rows)
    C.write_json(os.path.join(ext_dir, "citations.json"), citations)
    with open(os.path.join(ext_dir, "manuscript.txt"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(f"### {r['id']} [{r['section'] or '-'}]\n{r['text']}\n\n")
    summary = {"status": "success", "source": manuscript, "format": fmt,
               "paragraphs": len(rows), "citations": len(citations),
               "citation_kinds": {k: sum(1 for c in citations if c["kind"] == k)
                                  for k in ("numeric", "latex", "author_year")},
               "case_id": case.get("case_id", "")}
    C.write_json(os.path.join(ext_dir, "extraction.json"), summary)
    C.write_json(os.path.join(args.out, "result_partial.json"),
                 {**summary, "metadata": C.paper_metadata(case)})
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
