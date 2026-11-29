#!/usr/bin/env python3
"""Extract the paper's text layer with page/paragraph/sentence locations.

    python3 scripts/extract.py --case /input/case.json --out /app/output

Outputs go to <out>/extraction/. The script only reads files; it does not
produce assertions or metadata that the input does not contain.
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
import npcommon as npc  # noqa: E402


def build_paragraphs(page: int, text: str) -> list[dict]:
    paras = []
    # paragraph boundaries are one or more blank lines; keep char offsets
    boundaries = [0]
    for m in re.finditer(r"\n[ \t]*\n+", text):
        boundaries.append(m.end())
    boundaries.append(len(text))
    idx = 0
    for i in range(len(boundaries) - 1):
        start, end = boundaries[i], boundaries[i + 1]
        block = text[start:end].strip()
        if not block:
            continue
        idx += 1
        paras.append({"page": page, "paragraph": idx,
                      "start_char": start, "end_char": end,
                      "text": npc.norm_ws(block)})
    return paras


def build_sentences(page: int, paragraph: int, para_start: int, para_text: str,
                    raw: str) -> list[dict]:
    out = []
    for sent, rel_start, rel_end in npc.split_sentences(para_text):
        out.append({
            "page": page, "paragraph": paragraph,
            "sentence_index": len(out) + 1,
            "start_char": para_start + rel_start,
            "end_char": para_start + rel_end,
            "text": npc.norm_ws(sent),
        })
    return out


def extract_pdf(pdf: str, out_dir: str, max_pages: int) -> dict:
    npages = npc.pdf_page_count(pdf)
    if npages == 0:
        return {"status": "failed", "reason": "pdfinfo reported zero pages", "pages": 0}
    pages_meta = []
    paragraphs = []
    sentences = []
    total_chars = 0
    empty_pages = 0
    for page in range(1, min(npages, max_pages) + 1):
        text = npc.strip_control(npc.pdftotext_page(pdf, page))
        total_chars += len(re.sub(r"\s", "", text))
        if not text.strip():
            empty_pages += 1
        paras = build_paragraphs(page, text)
        sent_list = []
        for para in paras:
            sents = build_sentences(page, para["paragraph"], para["start_char"],
                                    para["text"], text)
            para["sentences"] = [s["sentence_index"] for s in sents]
            sent_list.extend(sents)
            paragraphs.append({k: v for k, v in para.items() if k != "sentences"})
        sentences.extend(sent_list)
        pages_meta.append({"page": page, "chars": len(text),
                           "nonblank_chars": len(re.sub(r"\s", "", text)),
                           "paragraphs": len(paras), "sentences": len(sent_list),
                           "text": text})
    text_layer = total_chars >= 60 and empty_pages < max(1, min(npages, max_pages) // 2)
    return {"status": "success", "source": pdf, "pages": npages,
            "pages_extracted": len(pages_meta), "text_layer": text_layer,
            "total_nonblank_chars": total_chars, "empty_pages": empty_pages,
            "pages_meta": pages_meta, "paragraphs": paragraphs, "sentences": sentences}


def extract_text_file(path: str) -> dict:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except Exception as exc:
        return {"status": "failed", "reason": f"cannot read {path}: {type(exc).__name__}"}
    text = npc.strip_control(text)
    paras = build_paragraphs(1, text)
    sentences = []
    paragraphs = []
    for para in paras:
        sents = build_sentences(1, para["paragraph"], para["start_char"], para["text"], text)
        para["sentences"] = [s["sentence_index"] for s in sents]
        sentences.extend(sents)
        paragraphs.append({"page": 1, "paragraph": para["paragraph"],
                           "start_char": para["start_char"], "end_char": para["end_char"],
                           "text": para["text"]})
    return {"status": "success", "source": path, "pages": 1, "pages_extracted": 1,
            "text_layer": True, "total_nonblank_chars": len(re.sub(r"\s", "", text)),
            "empty_pages": 0,
            "pages_meta": [{"page": 1, "chars": len(text),
                            "nonblank_chars": len(re.sub(r"\s", "", text)),
                            "paragraphs": len(paras), "sentences": len(sentences),
                            "text": text}],
            "paragraphs": paragraphs, "sentences": sentences}


def write_extraction(out_dir: str, payload: dict) -> None:
    os.makedirs(out_dir, exist_ok=True)
    npc.write_json(os.path.join(out_dir, "extraction.json"),
                   {k: payload[k] for k in payload if k not in ("pages_meta", "paragraphs", "sentences")})
    npc.write_json(os.path.join(out_dir, "pages.json"), payload.get("pages_meta", []))
    npc.write_json(os.path.join(out_dir, "paragraphs.json"), payload.get("paragraphs", []))
    npc.write_json(os.path.join(out_dir, "sentences.json"), payload.get("sentences", []))
    npc.write_json(os.path.join(out_dir, "metadata.json"), payload.get("metadata", {}))
    # human-readable full text with location markers
    lines = ["# Paper text with locations", ""]
    for p in payload.get("pages_meta", []):
        lines.append(f"\n\n## page {p['page']}\n")
        lines.append(p["text"])
    with open(os.path.join(out_dir, "paper_text.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--max-pages", type=int, default=80)
    args = ap.parse_args()
    t0 = time.time()
    case = npc.read_json(args.case, {})
    base = os.path.dirname(os.path.abspath(args.case))
    materials, _hints = npc.find_materials(case, base)
    meta = npc.paper_metadata(case)
    out_dir = os.path.join(args.out, "extraction")
    os.makedirs(out_dir, exist_ok=True)

    payload = None
    if not materials:
        result = {"status": "failed", "case_id": case.get("case_id", os.path.basename(base)),
                  "reason": "no PDF or text material found under the input directory",
                  "metadata": meta, "uncertainty": []}
        npc.write_json(os.path.join(args.out, "extraction.json"), result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    for mat in materials:
        ext = os.path.splitext(mat)[1].lower()
        if ext == ".pdf":
            payload = extract_pdf(mat, out_dir, args.max_pages)
        else:
            payload = extract_text_file(mat)
        if payload.get("status") == "success":
            break
    if payload is None or payload.get("status") != "success":
        result = {"status": "failed", "case_id": case.get("case_id", os.path.basename(base)),
                  "reason": payload.get("reason", "extraction failed") if payload else "no material",
                  "metadata": meta}
        npc.write_json(os.path.join(args.out, "extraction.json"), result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    payload["case_id"] = case.get("case_id", os.path.basename(base))
    payload["metadata"] = meta
    payload["source_files"] = materials
    payload["elapsed_s"] = round(time.time() - t0, 2)
    write_extraction(out_dir, payload)
    # render pages when the text layer is absent (for model vision / human review)
    previews = []
    if not payload.get("text_layer") and payload.get("source", "").endswith(".pdf"):
        first = [p["page"] for p in payload["pages_meta"]][:6]
        previews = npc.render_pages(payload["source"], os.path.join(out_dir, "pages"), first)
        payload["previews"] = previews
    result = {"status": "success" if payload.get("text_layer") else "partial",
              "case_id": payload["case_id"], "source": payload.get("source"),
              "pages": payload.get("pages"), "pages_extracted": payload.get("pages_extracted"),
              "paragraphs": len(payload.get("paragraphs", [])),
              "sentences": len(payload.get("sentences", [])),
              "text_layer": payload.get("text_layer"),
              "metadata": meta, "previews": previews,
              "extraction_dir": out_dir, "elapsed_s": payload["elapsed_s"]}
    npc.write_json(os.path.join(args.out, "result_partial.json"), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "success" else 2


if __name__ == "__main__":
    raise SystemExit(main())
