#!/usr/bin/env python3
"""Audit scientific-PDF text/layout without inventing missing content.

Requires Python 3.10+ and Poppler (pdfinfo, pdftotext; pdftoppm optional).
The JSONL is a layout aid, not guaranteed reading order. Review flagged blocks
against rendered pages and plain/layout text before writing final results.
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path


def run(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    started = time.monotonic()
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
    elapsed = round(time.monotonic() - started, 3)
    if proc.returncode:
        raise RuntimeError(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr[:2000]}")
    return proc, elapsed


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def attr(node: ET.Element, name: str) -> float:
    try:
        return float(node.attrib.get(name, 0.0))
    except (TypeError, ValueError):
        return 0.0


def block_text(block: ET.Element) -> str:
    lines = []
    for node in block.iter():
        if local(node.tag) != "line":
            continue
        words = ["".join(w.itertext()) for w in node if local(w.tag) == "word"]
        text = " ".join(w for w in words if w).strip()
        if text:
            lines.append(text)
    if lines:
        return "\n".join(lines)
    words = ["".join(w.itertext()) for w in block.iter() if local(w.tag) == "word"]
    return " ".join(w for w in words if w).strip()


def normalized(text: str) -> str:
    return re.sub(r"\W+", "", unicodedata.normalize("NFKC", text)).lower()


def render_pages(pdf: Path, out_dir: Path, spec: str, warnings: list[str], commands: list[dict]) -> None:
    if not spec:
        return
    exe = shutil.which("pdftoppm")
    if not exe:
        warnings.append("pdftoppm unavailable; no page previews rendered")
        return
    pages = []
    for item in spec.split(","):
        try:
            if "-" in item:
                first, last = (int(x) for x in item.split("-", 1))
                pages.extend(range(first, last + 1))
            else:
                pages.append(int(item))
        except ValueError:
            raise SystemExit(f"invalid --render-pages item: {item}")
    target = out_dir / "previews"
    target.mkdir(exist_ok=True)
    for page in sorted(set(p for p in pages if p > 0)):
        prefix = target / f"page-{page:04d}"
        cmd = [exe, "-f", str(page), "-l", str(page), "-r", "150", "-png", "-singlefile", str(pdf), str(prefix)]
        _, elapsed = run(cmd)
        commands.append({"cmd": cmd, "elapsed_s": elapsed})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--render-pages", default="", help="comma list/ranges, e.g. 1,2,5-7")
    args = parser.parse_args()
    if not args.pdf.is_file():
        raise SystemExit(f"PDF not found: {args.pdf}")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for exe in ("pdfinfo", "pdftotext"):
        if not shutil.which(exe):
            raise SystemExit(f"required Poppler executable not found: {exe}")

    warnings, commands = [], []
    info, elapsed = run(["pdfinfo", str(args.pdf)])
    info_text = info.stdout
    (args.out_dir / "pdfinfo.txt").write_text(info_text, encoding="utf-8")
    commands.append({"cmd": ["pdfinfo", str(args.pdf)], "elapsed_s": elapsed})
    match = re.search(r"^Pages:\s+(\d+)", info_text, re.MULTILINE)
    declared_pages = int(match.group(1)) if match else None
    if declared_pages is None:
        warnings.append("could not parse declared page count from pdfinfo")
    if re.search(r"^Encrypted:\s+yes", info_text, re.MULTILINE):
        warnings.append("pdfinfo reports encryption; extraction may be incomplete")

    for mode, flag in (("layout", "-layout"), ("plain", "-raw")):
        cmd = ["pdftotext", "-enc", "UTF-8", flag, str(args.pdf), str(args.out_dir / f"{mode}.txt")]
        _, elapsed = run(cmd)
        commands.append({"cmd": cmd, "elapsed_s": elapsed})
    bbox_path = args.out_dir / "bbox.xhtml"
    cmd = ["pdftotext", "-enc", "UTF-8", "-bbox-layout", str(args.pdf), str(bbox_path)]
    _, elapsed = run(cmd)
    commands.append({"cmd": cmd, "elapsed_s": elapsed})
    render_pages(args.pdf, args.out_dir, args.render_pages, warnings, commands)

    root = ET.parse(bbox_path).getroot()
    pages = [n for n in root.iter() if local(n.tag) == "page"]
    page_records, all_blocks = [], []
    edge_text_pages = {}
    for page_index, page in enumerate(pages, 1):
        width, height = attr(page, "width"), attr(page, "height")
        gutter = width / 2
        candidates = []
        for block_index, block in enumerate(n for n in page.iter() if local(n.tag) == "block"):
            text = block_text(block)
            if not text:
                continue
            box = [attr(block, k) for k in ("xMin", "yMin", "xMax", "yMax")]
            x0, y0, x1, y1 = box
            center = (x0 + x1) / 2
            spans = x0 < gutter and x1 > gutter and (x1 - x0) > 0.55 * width
            column = "span" if spans else ("left" if center < gutter else "right")
            role = "body"
            if height and y1 < 0.10 * height:
                role = "header_candidate"
            elif height and y0 > 0.90 * height:
                role = "footer_candidate"
            record = {
                "id": f"p{page_index:04d}-b{block_index:04d}",
                "pdf_page": page_index,
                "block_index_on_page": block_index,
                "bbox": box,
                "column": column,
                "role": role,
                "text": text,
                "normalized_text": normalized(text),
                "needs_visual_review": bool(spans or role != "body"),
            }
            candidates.append(record)
            if record["normalized_text"]:
                edge_text_pages.setdefault(record["normalized_text"], []).append(page_index)

        nonspan = [b for b in candidates if b["column"] != "span"]
        col_top = min((b["bbox"][1] for b in nonspan), default=0.0)
        col_bottom = max((b["bbox"][3] for b in nonspan), default=height)
        top_span = [b for b in candidates if b["column"] == "span" and b["bbox"][1] <= col_top]
        bottom_span = [b for b in candidates if b["column"] == "span" and b["bbox"][1] > col_top]
        # Provisional order: top full-width, left column, right column, lower full-width.
        ordered = (
            sorted(top_span, key=lambda b: (b["bbox"][1], b["bbox"][0]))
            + sorted((b for b in nonspan if b["column"] == "left"), key=lambda b: (b["bbox"][1], b["bbox"][0]))
            + sorted((b for b in nonspan if b["column"] == "right"), key=lambda b: (b["bbox"][1], b["bbox"][0]))
            + sorted(bottom_span, key=lambda b: (b["bbox"][1], b["bbox"][0]))
        )
        for order, record in enumerate(ordered):
            record["provisional_reading_order"] = order
        all_blocks.extend(ordered)
        page_records.append({
            "pdf_page": page_index, "width": width, "height": height,
            "gutter_assumption": gutter, "block_count": len(candidates),
            "left_blocks": sum(b["column"] == "left" for b in candidates),
            "right_blocks": sum(b["column"] == "right" for b in candidates),
            "spanning_blocks": sum(b["column"] == "span" for b in candidates),
            "column_vertical_range": [col_top, col_bottom],
        })

    for block in all_blocks:
        hits = edge_text_pages.get(block["normalized_text"], [])
        if len(hits) >= 2 and block["role"] != "body":
            block["repeated_on_pages"] = hits
            block["needs_visual_review"] = True
    with (args.out_dir / "blocks.jsonl").open("w", encoding="utf-8") as handle:
        for block in all_blocks:
            handle.write(json.dumps(block, ensure_ascii=False) + "\n")

    versions = {}
    for exe in ("pdfinfo", "pdftotext"):
        proc = subprocess.run([exe, "-v"], text=True, capture_output=True)
        versions[exe] = (proc.stderr or proc.stdout).strip().splitlines()[:1]
    audit = {
        "input_pdf": str(args.pdf), "declared_pages": declared_pages,
        "parsed_pages": len(pages),
        "page_coverage": len(pages) == declared_pages if declared_pages is not None else None,
        "block_count": len(all_blocks), "pages": page_records, "commands": commands,
        "tool_versions": {"python": sys.version.split()[0], **versions},
        "warnings": warnings,
        "limits": [
            "coordinates and provisional order require visual review",
            "no blocks are deleted automatically",
            "word spacing may differ from print; compare with plain/layout text",
            "table cells, equations and OCR corrections are not inferred",
        ],
    }
    (args.out_dir / "audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("declared_pages", "parsed_pages", "page_coverage", "block_count", "warnings")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
