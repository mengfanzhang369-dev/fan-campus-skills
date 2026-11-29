#!/usr/bin/env python3
"""Parse BibTeX/RIS/JSON libraries, normalize records and merge duplicates."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

TYPE_MAP = {
    "article": "journal", "inproceedings": "conference", "conference": "conference",
    "book": "book", "incollection": "chapter", "phdthesis": "thesis",
    "mastersthesis": "thesis", "techreport": "report", "misc": "other",
    "online": "web", "webpage": "web", "preprint": "preprint",
}


def _read_group(s: str, i: int) -> tuple[str, int]:
    """Read a {...} group starting at s[i] == '{'."""
    depth = 0
    start = i + 1
    while i < len(s):
        ch = s[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return s[start:i], i + 1
        i += 1
    return s[start:], len(s)


def _parse_fields(body: str) -> dict:
    fields = {}
    i = 0
    while i < len(body):
        m = re.search(r"([A-Za-z][A-Za-z0-9_-]*)\s*=\s*", body[i:])
        if not m:
            break
        name = m.group(1).lower()
        i += m.end()
        while i < len(body) and body[i].isspace():
            i += 1
        if i >= len(body):
            break
        if body[i] == "{":
            val, i = _read_group(body, i)
        elif body[i] == '"':
            j = i + 1
            buf = []
            while j < len(body) and body[j] != '"':
                if body[j] == "\\" and j + 1 < len(body):
                    buf.append(body[j:j+2]); j += 2
                else:
                    buf.append(body[j]); j += 1
            val = "".join(buf); i = j + 1
        else:
            j = body.find(",", i)
            if j == -1:
                j = len(body)
            val = body[i:j]; i = j
        fields[name] = C.norm_ws(val.replace("{", "").replace("}", ""))
        while i < len(body) and body[i] in ", \n\t":
            i += 1
    return fields


def parse_bibtex(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r"@(\w+)\s*\{", text):
        etype = m.group(1).lower()
        if etype in {"comment", "string", "preamble"}:
            continue
        body, _ = _read_group(text, m.end() - 1)
        if "," not in body:
            continue
        key, rest = body.split(",", 1)
        fields = _parse_fields(rest)
        out.append(_normalize({"key": key.strip(), "type": etype, **fields}, "bibtex"))
    return out


def parse_ris(text: str) -> list[dict]:
    out = []
    cur = {}
    for line in text.splitlines():
        m = re.match(r"^([A-Z0-9]{2})\s{2}-\s?(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), C.norm_ws(m.group(2))
        if tag == "TY":
            cur = {"type": val}
        elif tag == "ER":
            if cur:
                out.append(_normalize(cur, "ris")); cur = {}
        elif tag == "AU":
            cur.setdefault("authors", []).append(val)
        elif tag in {"TI", "T1"}:
            cur["title"] = val
        elif tag in {"JO", "JF", "T2"}:
            cur["journal"] = val
        elif tag in {"PY", "Y1"}:
            cur["year"] = val
        elif tag == "VL":
            cur["volume"] = val
        elif tag == "IS":
            cur["issue"] = val
        elif tag == "SP":
            cur["sp"] = val
        elif tag == "EP":
            cur["ep"] = val
        elif tag == "DO":
            cur["doi"] = val
        elif tag in {"PB", "UR", "AB", "SN"}:
            cur[{"PB": "publisher", "UR": "url", "AB": "abstract", "SN": "issn"}[tag]] = val
    if cur:
        out.append(_normalize(cur, "ris"))
    return out


def parse_json_lib(text: str) -> list[dict]:
    try:
        data = json.loads(text)
    except Exception:
        return []
    if isinstance(data, dict):
        data = data.get("items") or data.get("references") or data.get("records") or []
    if not isinstance(data, list):
        return []
    out = []
    for item in data:
        if isinstance(item, dict):
            out.append(_normalize(item, "json"))
    return out


def _norm_type(t: str) -> str:
    t = (t or "").lower()
    return TYPE_MAP.get(t, t or "other")


def _split_authors(value) -> list[dict]:
    if isinstance(value, list):
        raw = []
        for a in value:
            if isinstance(a, dict):
                fam = a.get("family") or a.get("name") or a.get("literal") or ""
                giv = a.get("given") or ""
                raw.append({"family": C.norm_ws(fam), "given": C.norm_ws(giv),
                            "raw": C.norm_ws(f"{fam}, {giv}" if giv else fam)})
            else:
                raw.append({"family": "", "given": "", "raw": C.norm_ws(str(a))})
        return [a for a in raw if a["raw"]]
    s = C.norm_ws(str(value or ""))
    if not s:
        return []
    parts = re.split(r"\s+and\s+", s)
    out = []
    for p in parts:
        p = C.norm_ws(p.strip(" {}"))
        if not p:
            continue
        if "," in p:
            fam, giv = p.split(",", 1)
            out.append({"family": C.norm_ws(fam), "given": C.norm_ws(giv), "raw": p})
        else:
            toks = p.split()
            fam = toks[-1] if toks else p
            giv = " ".join(toks[:-1])
            out.append({"family": fam, "given": giv, "raw": p})
    return out


def _normalize(item: dict, source: str) -> dict:
    low = {str(k).lower(): v for k, v in item.items()}
    authors = _split_authors(low.get("authors") or low.get("author") or low.get("au") or [])
    pages = low.get("pages") or ""
    if not pages and (low.get("sp") or low.get("ep")):
        pages = f"{low.get('sp','')}-{low.get('ep','')}".strip("-")
    year = C.year_of({"year": low.get("year") or low.get("date") or low.get("py")})
    title = C.norm_ws(str(low.get("title") or low.get("ti") or ""))
    journal = C.norm_ws(str(low.get("journal") or low.get("booktitle") or
                            low.get("journaltitle") or low.get("jo") or low.get("t2") or ""))
    doi = C.norm_doi(str(low.get("doi") or low.get("do") or ""))
    note = C.norm_ws(str(low.get("note") or ""))
    typ = _norm_type(str(low.get("type") or low.get("ty") or ""))
    if typ == "other" and "preprint" in note.lower():
        typ = "preprint"
    return {
        "key": C.norm_ws(str(low.get("key") or low.get("id") or low.get("citekey") or "")),
        "type": typ, "note": note,
        "title": title, "authors": authors, "year": year, "journal": journal,
        "volume": C.norm_ws(str(low.get("volume") or low.get("vl") or "")),
        "issue": C.norm_ws(str(low.get("issue") or low.get("number") or low.get("is") or "")),
        "pages": C.norm_ws(str(pages)).replace("--", "-"),
        "doi": doi,
        "publisher": C.norm_ws(str(low.get("publisher") or low.get("pb") or "")),
        "url": C.norm_ws(str(low.get("url") or low.get("ur") or "")),
        "abstract": C.norm_ws(str(low.get("abstract") or low.get("ab") or "")),
        "language": C.norm_ws(str(low.get("language") or low.get("lang") or "")),
        "source_format": source,
    }


def _merge_reason(a: dict, b: dict) -> tuple[float, str] | None:
    if a.get("doi") and a.get("doi") == b.get("doi"):
        return 1.0, "doi_exact"
    ta, tb = a.get("title") or "", b.get("title") or ""
    sim = C.title_sim(ta, tb)
    ya, yb = C.year_of(a), C.year_of(b)
    sa, sb = C.first_surname(a).lower(), C.first_surname(b).lower()
    if ta and tb and C.norm_title(ta) == C.norm_title(tb) and ya and yb and ya == yb:
        return 0.98, "title_year_exact"
    if sim >= 0.90 and sa and sa == sb and ya and yb and abs(ya - yb) <= 2:
        return sim, "title_author_year"
    if sim >= 0.85 and sa and sa == sb and {a.get("type"), b.get("type")} & {"preprint"}:
        return sim, "preprint_published"
    return None


def dedupe(records: list[dict]) -> tuple[list[dict], dict]:
    n = len(records)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx

    reasons = {}
    for i in range(n):
        for j in range(i + 1, n):
            r = _merge_reason(records[i], records[j])
            if r:
                union(i, j)
                reasons.setdefault(find(i), set()).add(r[1])
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    canonical, index_map, clusters = [], {}, []
    for root, idxs in groups.items():
        idxs.sort(key=lambda k: (-C.field_count(records[k]), records[k].get("orig_index", k)))
        base = dict(records[idxs[0]])
        base["orig_indices"] = [records[k].get("orig_index", k + 1) for k in idxs]
        base["merged_from"] = [records[k].get("key") or f"#{k+1}" for k in idxs]
        base["merge_reason"] = sorted(reasons.get(root, set()))
        base["merged_years"] = sorted({C.year_of(records[k]) for k in idxs
                                       if C.year_of(records[k])})
        for k in idxs[1:]:
            for f in ("title", "authors", "year", "journal", "volume", "issue",
                      "pages", "doi", "publisher", "url", "abstract", "language"):
                if not base.get(f) and records[k].get(f):
                    base[f] = records[k][f]
        base["id"] = f"r{len(canonical)+1:03d}"
        for k in idxs:
            index_map[str(records[k].get("orig_index", k + 1))] = base["id"]
        canonical.append(base)
        if len(idxs) > 1:
            clusters.append({"canonical_id": base["id"], "members": base["merged_from"],
                             "reason": base["merge_reason"], "title": base.get("title")})
    return canonical, {"index_map": index_map, "clusters": clusters,
                       "input_count": n, "canonical_count": len(canonical),
                       "duplicate_count": n - len(canonical)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    text = C.extract_text(args.library)
    ext = os.path.splitext(args.library)[1].lower()
    if ext == ".bib" or "@" in text[:200]:
        recs = parse_bibtex(text)
    elif ext == ".ris" or re.search(r"^TY\s{2}-", text, re.M):
        recs = parse_ris(text)
    elif ext == ".json" or text.lstrip().startswith(("[", "{")):
        recs = parse_json_lib(text)
    else:
        recs = parse_bibtex(text) or parse_ris(text) or parse_json_lib(text)
    for i, r in enumerate(recs, start=1):
        r["orig_index"] = i
        r["id"] = f"r{i:03d}"
    canonical, stats = dedupe(recs)
    out = {"source": args.library, "format": ext.lstrip("."),
           "records": canonical, "raw_count": len(recs), **stats}
    C.write_json(os.path.join(args.out, "library.json"), out)
    lines = ["# Duplicate merge report", "",
             f"input records: {stats['input_count']}",
             f"canonical records: {stats['canonical_count']}",
             f"merged duplicates: {stats['duplicate_count']}", ""]
    for c in stats["clusters"]:
        lines.append(f"- {c['canonical_id']}: {c['reason']} | {', '.join(c['members'])} | {c['title'][:100]}")
    with open(os.path.join(args.out, "dedupe_report.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print({k: stats[k] for k in ("input_count", "canonical_count", "duplicate_count")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
