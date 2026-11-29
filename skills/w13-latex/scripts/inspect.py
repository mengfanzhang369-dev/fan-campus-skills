#!/usr/bin/env python3
"""Inspect a LaTeX project: structure, packages, citations, refs and missing files."""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--main", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    case = C.read_json(args.case, {})
    base = os.path.dirname(os.path.abspath(args.case))
    main = args.main or C.find_main_tex(case, base)
    if not main or not os.path.isfile(main):
        res = {"status": "failed", "reason": "no main .tex found"}
        C.write_json(os.path.join(args.out, "inspect.json"), res)
        print(res)
        return 1
    main = os.path.abspath(main)
    proj = os.path.dirname(main)
    tex = C.read_tex(main)
    doc = C.DOC_RE.search(tex)
    packages = []
    for m in C.PACKAGE_RE.finditer(tex):
        packages.extend(x.strip() for x in m.group(1).split(",") if x.strip())
    bibs = []
    for m in C.BIB_RE.finditer(tex):
        bibs.extend(x.strip() for x in m.group(1).split(",") if x.strip())
    bibstyle = C.BIBSTYLE_RE.search(tex)
    inputs = []
    for m in C.INPUT_RE.finditer(tex):
        inputs.append(m.group(1).strip())
    graphics = [m.group(1).strip() for m in C.GRAPHICS_RE.finditer(tex)]
    cites = [k.strip() for m in C.CITE_RE.finditer(tex) for k in m.group(1).split(",") if k.strip()]
    refs = [k.strip() for m in C.REF_RE.finditer(tex) for k in m.group(1).split(",") if k.strip()]
    labels = [k.strip() for m in C.LABEL_RE.finditer(tex) for k in m.group(1).split(",") if k.strip()]

    bib_keys = set()
    for b in bibs:
        for cand in (os.path.join(proj, b + ".bib"), os.path.join(proj, b)):
            if os.path.isfile(cand):
                for em in re.finditer(r"@\w+\s*\{\s*([^,\s]+)", C.read_tex(cand)):
                    bib_keys.add(em.group(1).strip())
    cite_missing = sorted(set(cites) - bib_keys)
    ref_missing = sorted(set(refs) - set(labels))
    dup_labels = sorted({x for x in labels if labels.count(x) > 1})

    def exists_rel(rel: str, exts: tuple) -> bool:
        basepath = os.path.join(proj, rel)
        if os.path.isfile(basepath):
            return True
        for e in exts:
            if os.path.isfile(basepath + e):
                return True
        return False

    missing_inputs = [f for f in inputs if not exists_rel(f, (".tex",))]
    missing_graphics = [g for g in graphics if not exists_rel(g, (".pdf", ".png", ".jpg", ".jpeg", ".eps"))]
    missing_bibs = [b for b in bibs if not os.path.isfile(os.path.join(proj, b + ".bib")) and
                    not os.path.isfile(os.path.join(proj, b))]
    cls = doc.group(1) if doc else ""
    standard = {"article", "book", "report", "letter", "beamer", "memoir", "slides",
                "proc", "amsart", "amsbook", "amsproc", "scrartcl", "scrreprt", "scrbook"}
    missing_cls = cls and cls not in standard and not os.path.isfile(os.path.join(proj, cls + ".cls"))

    info = {
        "status": "success",
        "main": os.path.relpath(main, base) if main.startswith(base) else main,
        "project": os.path.relpath(proj, base) if proj.startswith(base) else proj,
        "documentclass": cls,
        "packages": sorted(set(packages)),
        "bibliography": bibs,
        "bibliographystyle": bibstyle.group(1) if bibstyle else "",
        "inputs": inputs,
        "graphics": graphics,
        "citations": sorted(set(cites)),
        "references": sorted(set(refs)),
        "labels": sorted(set(labels)),
        "has_document_begin": bool(C.BEGIN_DOC.search(tex)),
        "has_document_end": bool(C.END_DOC.search(tex)),
        "has_title": bool(C.TITLE_RE.search(tex)),
        "has_author": bool(C.AUTHOR_RE.search(tex)),
        "missing": {
            "cite_keys": cite_missing,
            "refs": ref_missing,
            "inputs": missing_inputs,
            "graphics": missing_graphics,
            "bibliography": missing_bibs,
            "documentclass_cls": [cls] if missing_cls else [],
            "duplicate_labels": dup_labels,
        },
        "files": C.project_files(proj),
    }
    C.write_json(os.path.join(args.out, "inspect.json"), info)
    lines = [f"main: {info['main']}", f"project: {info['project']}",
             f"documentclass: {cls or 'MISSING'}", f"packages: {', '.join(sorted(set(packages)))}",
             f"bibliography: {', '.join(bibs) or '-'}",
             f"citations: {len(set(cites))}  references: {len(set(refs))}  labels: {len(set(labels))}",
             "", "missing:", ""]
    for k, v in info["missing"].items():
        if v:
            lines.append(f"  {k}: {', '.join(v)}")
    lines.append("")
    lines.append("project files:")
    for f in sorted(info["files"]):
        lines.append(f"  {f}")
    with open(os.path.join(args.out, "project.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print({"status": "success", "main": info["main"], "documentclass": cls,
           "missing_cites": len(cite_missing), "missing_refs": len(ref_missing)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
