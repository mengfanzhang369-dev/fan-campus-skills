#!/usr/bin/env python3
"""Format canonical records as GB/T 7714-2015, APA 7, BibTeX and RIS text."""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

TYPE_LABEL = {"journal": "J", "conference": "C", "book": "M", "chapter": "M",
              "thesis": "D", "report": "R", "web": "EB/OL", "preprint": "J/OL",
              "other": "Z"}


def initials(given: str) -> str:
    parts = re.findall(r"[A-Za-z]+", given or "")
    return " ".join(p[0].upper() for p in parts)


def gbt_authors(rec: dict) -> str:
    authors = rec.get("authors") or []
    names = []
    chinese = False
    for a in authors:
        fam = a.get("family") or a.get("raw") or ""
        giv = a.get("given") or ""
        if C.CJK.search(fam + giv):
            chinese = True
            names.append(f"{fam}{giv}".strip())
        else:
            names.append(f"{fam} {initials(giv)}".strip())
    if len(names) > 3:
        return ", ".join(names[:3]) + (", 等" if chinese else ", et al.")
    return ", ".join(names)


def apa_authors(rec: dict) -> str:
    authors = rec.get("authors") or []
    names = []
    for a in authors:
        fam = a.get("family") or a.get("raw") or ""
        giv = a.get("given") or ""
        if C.CJK.search(fam + giv):
            names.append(f"{fam}{giv}".strip())
        else:
            ini = ". ".join(p[0].upper() for p in re.findall(r"[A-Za-z]+", giv))
            names.append(f"{fam}, {ini}." if ini else fam)
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + ", & " + names[-1]


def pages_gbt(pages: str) -> str:
    return (pages or "").replace("–", "-")


def gbt(rec: dict) -> str:
    label = TYPE_LABEL.get(rec.get("type"), "Z")
    authors = gbt_authors(rec)
    title = rec.get("title") or "[题名缺失]"
    journal = rec.get("journal") or rec.get("publisher") or ""
    year = rec.get("year") or "[年份缺失]"
    vol = rec.get("volume") or ""
    iss = rec.get("issue") or ""
    pages = pages_gbt(rec.get("pages"))
    vi = vol + (f"({iss})" if iss else "")
    tail = f"{vi}: {pages}" if (vi and pages) else (vi or pages)
    s = f"{authors}. {title}[{label}]."
    if journal:
        s += f" {journal}, {year}"
        if tail:
            s += f", {tail}"
        s += "."
    else:
        s += f" {year}."
    if rec.get("doi"):
        s += f" DOI: {rec['doi']}."
    return re.sub(r"\s+", " ", s).strip()


def apa(rec: dict) -> str:
    authors = apa_authors(rec) or "[作者缺失]"
    year = rec.get("year") or "n.d."
    title = rec.get("title") or "[Title missing]"
    journal = rec.get("journal") or ""
    vol = rec.get("volume") or ""
    iss = rec.get("issue") or ""
    pages = (rec.get("pages") or "").replace("-", "–")
    s = f"{authors} ({year}). {title}."
    if journal:
        s += f" {journal}"
        if vol:
            s += f", {vol}"
            if iss:
                s += f"({iss})"
        if pages:
            s += f", {pages}"
        s += "."
    if rec.get("doi"):
        s += f" https://doi.org/{rec['doi']}"
    return re.sub(r"\s+", " ", s).strip()


def bibtex(rec: dict) -> str:
    etype = {"journal": "article", "conference": "inproceedings", "book": "book",
             "chapter": "incollection", "thesis": "phdthesis", "report": "techreport",
             "web": "misc", "preprint": "misc"}.get(rec.get("type"), "misc")
    key = rec.get("key") or rec.get("id") or "ref"
    fields = [("title", rec.get("title")), ("year", rec.get("year")),
              ("journal", rec.get("journal")), ("volume", rec.get("volume")),
              ("number", rec.get("issue")), ("pages", rec.get("pages")),
              ("doi", rec.get("doi")), ("publisher", rec.get("publisher")),
              ("url", rec.get("url"))]
    authors = " and ".join(
        (f"{a.get('family','')}, {a.get('given','')}".strip(", ") if a.get("family") else a.get("raw", ""))
        for a in rec.get("authors") or [])
    lines = [f"@{etype}{{{key},"]
    if authors:
        lines.append(f"  author = {{{authors}}},")
    for k, v in fields:
        if v:
            lines.append(f"  {k} = {{{v}}},")
    lines.append("}")
    return "\n".join(lines)


def ris(rec: dict) -> str:
    ty = {"journal": "JOUR", "conference": "CONF", "book": "BOOK", "chapter": "CHAP",
          "thesis": "THES", "report": "RPRT", "web": "ELEC", "preprint": "UNPB"}.get(rec.get("type"), "GEN")
    lines = [f"TY  - {ty}"]
    for a in rec.get("authors") or []:
        lines.append(f"AU  - {a.get('family','')}, {a.get('given','')}".strip(", "))
    if rec.get("title"):
        lines.append(f"TI  - {rec['title']}")
    if rec.get("journal"):
        lines.append(f"JO  - {rec['journal']}")
    if rec.get("year"):
        lines.append(f"PY  - {rec['year']}")
    if rec.get("volume"):
        lines.append(f"VL  - {rec['volume']}")
    if rec.get("issue"):
        lines.append(f"IS  - {rec['issue']}")
    if rec.get("pages"):
        a, _, b = rec["pages"].partition("-")
        lines.append(f"SP  - {a}")
        if b:
            lines.append(f"EP  - {b}")
    if rec.get("doi"):
        lines.append(f"DO  - {rec['doi']}")
    lines.append("ER  -")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", required=True)
    ap.add_argument("--renumber", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--style", default="gbt", choices=["gbt", "apa"])
    args = ap.parse_args()
    lib = C.read_json(args.library, {})
    ren = C.read_json(args.renumber, {})
    by_id = {r["id"]: r for r in lib.get("records", [])}
    order = [rid for rid in ren.get("order", []) if rid in by_id]
    if ren.get("style") == "author_year":
        order.sort(key=lambda rid: ((C.first_surname(by_id[rid]) or "").lower(),
                                    C.year_of(by_id[rid]) or 0, by_id[rid].get("title") or ""))
    gbt_lines, apa_lines = [], []
    for i, rid in enumerate(order, start=1):
        rec = by_id[rid]
        prefix = "" if ren.get("style") == "author_year" else f"[{i}] "
        gbt_lines.append(prefix + gbt(rec))
        apa_lines.append(f"{apa(rec)}")
    with open(os.path.join(args.out, "reference_list_gbt.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(gbt_lines) + ("\n" if gbt_lines else ""))
    with open(os.path.join(args.out, "reference_list_apa.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(apa_lines) + ("\n" if apa_lines else ""))
    chosen = gbt_lines if args.style == "gbt" else apa_lines
    with open(os.path.join(args.out, "reference_list.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(chosen) + ("\n" if chosen else ""))
    with open(os.path.join(args.out, "references_bib.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n\n".join(bibtex(by_id[rid]) for rid in order) + ("\n" if order else ""))
    with open(os.path.join(args.out, "references_ris.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n\n".join(ris(by_id[rid]) for rid in order) + ("\n" if order else ""))
    print({"style": args.style, "references": len(order)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
