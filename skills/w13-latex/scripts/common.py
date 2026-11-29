#!/usr/bin/env python3
"""Shared deterministic helpers for the LaTeX compile-and-fix workflow."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from typing import Any

CJK = re.compile(r"[\u4e00-\u9fff]")
PACKAGE_RE = re.compile(r"\\usepackage(?:\[[^\]]*\])?\s*\{([^}]+)\}")
DOC_RE = re.compile(r"\\documentclass(?:\[[^\]]*\])?\s*\{([^}]+)\}")
BIB_RE = re.compile(r"\\bibliography\s*\{([^}]+)\}")
BIBSTYLE_RE = re.compile(r"\\bibliographystyle\s*\{([^}]+)\}")
INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")
GRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\s*\{([^}]+)\}")
CITE_RE = re.compile(r"\\cite[a-zA-Z]*\s*\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:ref|eqref|pageref|autoref)\s*\{([^}]+)\}")
LABEL_RE = re.compile(r"\\label\s*\{([^}]+)\}")
TITLE_RE = re.compile(r"\\title\s*\{", re.S)
AUTHOR_RE = re.compile(r"\\author\s*\{", re.S)
BEGIN_DOC = re.compile(r"\\begin\{document\}")
END_DOC = re.compile(r"\\end\{document\}")


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def paper_metadata(case: dict) -> dict:
    c = case or {}
    meta = c.get("metadata") or c.get("paper") or {}
    if not isinstance(meta, dict):
        meta = {}
    authors = c.get("authors") or meta.get("authors") or meta.get("author")
    if isinstance(authors, str):
        authors = [a.strip() for a in re.split(r"[;,]", authors) if a.strip()]
    return {
        "title": c.get("title") or meta.get("title"),
        "authors": authors or [],
        "year": c.get("year") or meta.get("year"),
        "doi": c.get("doi") or meta.get("doi") or meta.get("DOI"),
        "venue": c.get("venue") or meta.get("venue") or meta.get("journal"),
        "metadata_source": "case_json" if any([c.get("title"), authors, c.get("year"), c.get("doi")]) else "unknown",
    }


def read_json(path: str, default: Any = None) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=str)


def sha256(path: str) -> str:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 16), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def run_cmd(cmd: list[str], cwd: str, timeout: int = 240) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           errors="replace", timeout=timeout)
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired:
        return -999, "", "timeout after %ds" % timeout
    except Exception as exc:  # noqa: BLE001
        return -998, "", f"{type(exc).__name__}: {exc}"


def _walk_values(node: Any) -> list[tuple[str, Any]]:
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            out.append((str(k), v)); out.extend(_walk_values(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(_walk_values(v))
    return out


def find_files(case: dict, base: str, exts: set[str]) -> tuple[list[str], dict[str, str]]:
    hints: dict[str, str] = {}
    for key, value in _walk_values(case):
        if not isinstance(value, str):
            continue
        for cand in (value, os.path.join(base, value), os.path.join("/input", value),
                     os.path.join(base, os.path.basename(value))):
            if os.path.isfile(cand):
                hints[os.path.abspath(cand)] = key
    files = []
    for cur, dirs, names in os.walk(base):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "output",
                                                "outputs", "build", "example_output"}]
        for name in names:
            p = os.path.abspath(os.path.join(cur, name))
            if os.path.splitext(name)[1].lower() in exts:
                files.append(p)
    return sorted(set(files), key=lambda p: hints.get(p, "")), hints


def find_main_tex(case: dict, base: str) -> str:
    texes, hints = find_files(case, base, {".tex"})
    preferred = [p for p in texes if hints.get(p) and any(
        k in hints[p].lower() for k in ("main", "tex", "paper", "manuscript", "source"))]
    if preferred:
        return preferred[0]
    with_doc = []
    for p in texes:
        try:
            if DOC_RE.search(open(p, encoding="utf-8", errors="replace").read()):
                with_doc.append(p)
        except Exception:
            continue
    if with_doc:
        return sorted(with_doc, key=lambda p: (os.path.basename(p).lower() != "main.tex", len(p)))[0]
    return texes[0] if texes else ""


def project_files(base: str) -> dict:
    exts = {".tex", ".bib", ".cls", ".sty", ".bst", ".pdf", ".png", ".jpg", ".jpeg", ".eps", ".pdf_tex"}
    files = {}
    for cur, dirs, names in os.walk(base):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "build", "output", "outputs"}]
        for name in names:
            if os.path.splitext(name)[1].lower() in exts:
                rel = os.path.relpath(os.path.join(cur, name), base)
                files[rel] = {"bytes": os.path.getsize(os.path.join(cur, name)),
                              "sha256": sha256(os.path.join(cur, name))}
    return files


def read_tex(path: str) -> str:
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    except Exception:
        return ""


def classify_error(msg: str) -> str:
    m = msg.lower()
    if "undefined control sequence" in m:
        return "undefined_command"
    if "not found" in m or "no file" in m:
        return "missing_file"
    if "option clash" in m:
        return "package_option_clash"
    if "missing $ inserted" in m or "missing \\$" in m:
        return "math_mode"
    if "extra }" in m or "too many }" in m or "missing }" in m or "runaway argument" in m:
        return "brace"
    if "file ended while scanning" in m or "emergency stop" in m:
        return "eof_brace"
    if "environment" in m and "undefined" in m:
        return "undefined_environment"
    if "missing \\begin" in m or "missing \\end" in m:
        return "environment"
    if "paragraph ended before" in m:
        return "paragraph_ended"
    if "not in outer par mode" in m:
        return "float_placement"
    if "no room for a new" in m:
        return "counter_overflow"
    if "double subscript" in m or "double superscript" in m:
        return "math_script"
    if "alignment tab" in m and "changed" in m:
        return "alignment"
    return "other"


def parse_log(log: str) -> dict:
    errors, warnings, missing_files = [], [], []
    # TeX errors are lines beginning with '!' followed by message
    lines = log.splitlines()
    for i, line in enumerate(lines):
        fm = re.match(r"^([^:\n]+):(\d+):\s*(.*)$", line)
        if fm and not re.match(r"(LaTeX Warning|Package|Overfull|Underfull|No file|Font|Dimension)", fm.group(3).strip()):
            msg = norm_ws(fm.group(3))
            errors.append({"message": msg, "file": os.path.basename(fm.group(1).strip("() ")),
                           "line": int(fm.group(2)), "category": classify_error(msg)})
            continue
        if line.startswith("!"):
            msg = norm_ws(line[1:])
            line_no = None
            file_ = ""
            for j in range(i + 1, min(i + 6, len(lines))):
                lm = re.match(r"l\.(\d+)", lines[j])
                if lm:
                    line_no = int(lm.group(1))
                fm = re.search(r"\(\./([^)]+\.(?:tex|cls|sty))", "\n".join(lines[max(0, i - 6):i + 1]))
                if fm:
                    file_ = fm.group(1)
            missing = re.search(r"File [`']([^'`]+)' not found", line) or \
                re.search(r"! I can't find file `([^']+)'", line)
            if missing:
                missing_files.append(norm_ws(missing.group(1)))
            errors.append({"message": msg, "file": file_, "line": line_no,
                           "category": classify_error(msg)})
        elif "LaTeX Error:" in line:
            msg = norm_ws(re.sub(r"^.*LaTeX Error:\s*", "", line))
            errors.append({"message": msg, "file": "", "line": None,
                           "category": classify_error(msg)})
        elif re.search(r"Overfull \\[hv]box", line):
            warnings.append({"type": "overfull_box", "message": norm_ws(line)})
        elif re.search(r"Underfull \\[hv]box", line):
            warnings.append({"type": "underfull_box", "message": norm_ws(line)})
        elif "LaTeX Warning:" in line or "Package" in line and "Warning:" in line:
            warnings.append({"type": "warning", "message": norm_ws(line)})

    undefined_refs, undefined_cites, multiply = [], [], []
    for m in re.finditer(r"Reference [`']([^'`]+)' on page \d+ undefined", log):
        undefined_refs.append(m.group(1))
    for m in re.finditer(r"Citation [`']([^'`]+)' on page \d+ undefined", log):
        undefined_cites.append(m.group(1))
    for m in re.finditer(r"Label [`']([^'`]+)' multiply defined", log):
        multiply.append(m.group(1))
    if "There were undefined references" in log:
        undefined_refs = list(dict.fromkeys(undefined_refs))
    if "There were undefined citations" in log:
        undefined_cites = list(dict.fromkeys(undefined_cites))
    return {"errors": errors, "warnings": warnings,
            "missing_files": sorted(set(missing_files)),
            "undefined_refs": sorted(set(undefined_refs)),
            "undefined_cites": sorted(set(undefined_cites)),
            "multiply_defined": sorted(set(multiply)),
            "error_count": len(errors),
            "warning_count": len(warnings)}


def page_count(pdf: str) -> int:
    if not shutil.which("pdfinfo"):
        return 0
    try:
        out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"^Pages:\s*(\d+)", out, re.M)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0
