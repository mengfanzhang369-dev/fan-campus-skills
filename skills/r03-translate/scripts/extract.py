#!/usr/bin/env python3
"""Extract paragraph segments with stable ids, page/column locations and offsets.

    python3 scripts/extract.py --case /input/case.json --out /app/output

Column-aware block ordering is used when pdftotext -bbox-layout is available;
otherwise it falls back to page text split by blank lines. The original file is
never modified.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def build_pages(pdf: str, max_pages: int) -> tuple[list[dict], dict]:
    npages = C.pdf_page_count(pdf)
    bbox = C._bbox_pages(pdf)
    pages = []
    total = 0
    empty = 0
    for p in range(1, min(npages, max_pages) + 1):
        segs = C.page_segments(pdf, p, bbox_pages=bbox)
        page_text_parts = []
        offset = 0
        for i, s in enumerate(segs, start=1):
            s["id"] = f"p{p}.b{s['block']}.{s['paragraph']}"
            s["start_char"] = offset
            s["end_char"] = offset + len(s["text"])
            offset += len(s["text"]) + 2
            page_text_parts.append(s["text"])
        page_text = "\n\n".join(page_text_parts)
        nonblank = len(re.sub(r"\s", "", page_text))
        total += nonblank
        if not page_text.strip():
            empty += 1
        pages.append({"page": p, "width": bbox[p-1]["width"] if bbox and p <= len(bbox) else 0,
                      "height": bbox[p-1]["height"] if bbox and p <= len(bbox) else 0,
                      "text": page_text, "chars": len(page_text), "nonblank_chars": nonblank,
                      "segment_count": len(segs), "segments": segs})
    text_layer = total >= 60 and empty < max(1, min(npages, max_pages) // 2)
    return pages, {"pages": npages, "pages_extracted": len(pages), "text_layer": text_layer,
                   "total_nonblank_chars": total, "empty_pages": empty,
                   "column_aware": bool(bbox)}


def build_text_pages(path: str) -> tuple[list[dict], dict]:
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except Exception as exc:
        return [], {"pages": 0, "pages_extracted": 0, "text_layer": False,
                    "error": f"{type(exc).__name__}: {exc}"}
    text = C.strip_control(text)
    blocks = [b.strip() for b in re.split(r"\n[ \t]*\n+", text) if b.strip()]
    segs = []
    offset = 0
    for i, b in enumerate(blocks, start=1):
        t = C.norm_ws(b)
        segs.append({"id": f"p1.b{i}.1", "page": 1, "block": i, "paragraph": 1,
                     "column": "full", "x0": 0, "y0": 0, "x1": 0, "y1": 0,
                     "text": t, "start_char": offset, "end_char": offset + len(t)})
        offset += len(t) + 2
    page_text = "\n\n".join(s["text"] for s in segs)
    pages = [{"page": 1, "width": 0, "height": 0, "text": page_text,
              "chars": len(page_text), "nonblank_chars": len(re.sub(r"\s", "", page_text)),
              "segment_count": len(segs), "segments": segs}]
    return pages, {"pages": 1, "pages_extracted": 1, "text_layer": True,
                   "total_nonblank_chars": len(re.sub(r"\s", "", page_text)),
                   "empty_pages": 0, "column_aware": False}


def write_outputs(out_dir: str, pages: list[dict], summary: dict, meta: dict,
                  source_files: list[str]) -> tuple[int, int]:
    ext_dir = os.path.join(out_dir, "extraction")
    os.makedirs(ext_dir, exist_ok=True)
    segments = []
    sentences = []
    for pg in pages:
        for s in pg["segments"]:
            segments.append({k: v for k, v in s.items()})
            for j, sent in enumerate(C.split_sentences(s["text"]), start=1):
                sentences.append({"id": f"{s['id']}.s{j}", "segment_id": s["id"],
                                  "page": pg["page"], "paragraph": s["paragraph"],
                                  "sentence_index": j, "text": sent})
    C.write_json(os.path.join(ext_dir, "segments.json"), segments)
    C.write_json(os.path.join(ext_dir, "sentences.json"), sentences)
    C.write_json(os.path.join(ext_dir, "pages.json"),
                 [{k: v for k, v in pg.items() if k != "segments"} for pg in pages])
    C.write_json(os.path.join(ext_dir, "metadata.json"), meta)
    C.write_json(os.path.join(ext_dir, "extraction.json"),
                 {**summary, "source_files": source_files,
                  "segments": len(segments), "sentences": len(sentences)})
    lines = ["# Source text with stable segment ids", ""]
    for pg in pages:
        lines.append(f"\n## page {pg['page']}\n")
        for s in pg["segments"]:
            lines.append(f"\n### {s['id']} (page {s['page']}, {s['column']})\n\n{s['text']}")
    with open(os.path.join(ext_dir, "source_text.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(lines))
    return len(segments), len(sentences)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--max-pages", type=int, default=80)
    args = ap.parse_args()
    t0 = time.time()
    case = C.read_json(args.case, {})
    base = os.path.dirname(os.path.abspath(args.case))
    materials, hints = C.find_materials(case, base)
    meta = C.paper_metadata(case)
    if not materials:
        res = {"status": "failed", "case_id": case.get("case_id", ""),
               "reason": "no PDF/text material found", "metadata": meta}
        C.write_json(os.path.join(args.out, "extraction.json"), res)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1
    preferred = [p for p in materials if hints.get(p) and any(
        k in hints[p].lower() for k in ("paper", "pdf", "manuscript", "article", "source", "file"))]
    source = (preferred or materials)[0]
    if source.lower().endswith(".pdf"):
        pages, summary = build_pages(source, args.max_pages)
    else:
        pages, summary = build_text_pages(source)
    summary.update({"case_id": case.get("case_id", os.path.basename(base)),
                    "source": source, "metadata": meta,
                    "elapsed_s": round(time.time() - t0, 2)})
    nseg, nsent = write_outputs(args.out, pages, summary, meta, materials)
    summary["segments"], summary["sentences"] = nseg, nsent
    previews = []
    if not summary.get("text_layer") and source.lower().endswith(".pdf"):
        previews = C.render_pages(source, os.path.join(args.out, "extraction", "pages"),
                                  [p["page"] for p in pages][:6])
    res = {"status": "success" if summary.get("text_layer") else "partial",
           "case_id": summary["case_id"], "source": source,
           "pages": summary.get("pages"), "pages_extracted": summary.get("pages_extracted"),
           "segments": summary.get("segments"), "sentences": summary.get("sentences"),
           "text_layer": summary.get("text_layer"), "column_aware": summary.get("column_aware"),
           "metadata": meta, "previews": previews}
    C.write_json(os.path.join(args.out, "result_partial.json"), res)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["status"] == "success" else 2


if __name__ == "__main__":
    raise SystemExit(main())
