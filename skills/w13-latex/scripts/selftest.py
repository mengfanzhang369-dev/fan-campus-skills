#!/usr/bin/env python3
"""Regression tests on synthetic LaTeX projects.

Covers a compilable project, an error-laden project (undefined command,
citation and reference), the fixed-file repair path, missing files and the
reproducibility record. No official case or score is used.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import common as C  # noqa: E402


def run(script: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          capture_output=True, text=True, timeout=300)


def write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


GOOD_TEX = r"""\documentclass{article}
\usepackage{amsmath,booktabs}
\usepackage{graphicx}
\title{A LaTeX Compilation Test}
\author{Test Author}
\begin{document}
\maketitle
\section{Introduction}
We cite \cite{smith2020} and reference \ref{eq:x}.
\begin{equation}\label{eq:x}
  E = mc^2
\end{equation}
\begin{table}[h]
\centering
\begin{tabular}{cc}
\toprule
A & B\\
\midrule
1 & 2\\
\bottomrule
\end{tabular}
\caption{Test table}
\end{table}
\bibliographystyle{plain}
\bibliography{refs}
\end{document}
"""
GOOD_BIB = r"""@article{smith2020, author={Smith, John}, title={A test article}, journal={Journal of Tests}, year={2020}}
"""
BROKEN_TEX = r"""\documentclass{article}
\usepackage{amsmath}
\title{A Broken Document}
\author{Author}
\begin{document}
\maketitle
\section{Intro}
Undefined command \foo and cite \cite{missing} and ref \ref{eq:missing}.
\begin{equation} E = mc^2 \end{equation}
\end{document}
"""
FIXED_TEX = r"""\documentclass{article}
\usepackage{amsmath}
\title{A Fixed Document}
\author{Author}
\begin{document}
\maketitle
\section{Intro}
Fixed text with cite \cite{smith2020} and ref \ref{eq:x}.
\begin{equation}\label{eq:x} E = mc^2 \end{equation}
\bibliographystyle{plain}
\bibliography{refs}
\end{document}
"""


def main() -> int:
    checks = []
    tmp = tempfile.mkdtemp(prefix="latex-selftest-")
    good = os.path.join(tmp, "good"); os.makedirs(good)
    write(os.path.join(good, "main.tex"), GOOD_TEX)
    write(os.path.join(good, "refs.bib"), GOOD_BIB)
    write(os.path.join(good, "case.json"), json.dumps(
        {"case_id": "latex-good", "title": "A LaTeX Compilation Test",
         "authors": ["Test Author"], "main_tex": "main.tex"}))

    g_out = os.path.join(tmp, "good_out")
    run("run_case.py", ["--case", os.path.join(good, "case.json"), "--out", g_out])
    gr = C.read_json(os.path.join(g_out, "result.json"), {})
    gc = C.read_json(os.path.join(g_out, "compile_report.json"), {})
    gv = C.read_json(os.path.join(g_out, "validate_report.json"), {})
    checks.append(("good_status", gr.get("status") == "success", gr.get("status")))
    checks.append(("good_pdf", bool(gr.get("compiled_pdf")), gr.get("compiled_pdf")))
    checks.append(("good_no_errors", gc.get("error_count") == 0 and not gc.get("undefined_cites"), (gc.get("error_count"), gc.get("undefined_cites"))))
    checks.append(("good_validate", gv.get("status") == "success", gv.get("status")))
    checks.append(("good_preview", bool(gr.get("previews")), gr.get("previews")))
    bi = C.read_json(os.path.join(g_out, "build_info.json"), {})
    checks.append(("reproducibility", bool(bi.get("engine") and bi.get("commands")), (bi.get("engine"), bi.get("commands"))))

    broken = os.path.join(tmp, "broken"); os.makedirs(broken)
    write(os.path.join(broken, "main.tex"), BROKEN_TEX)
    write(os.path.join(broken, "refs.bib"), GOOD_BIB)
    write(os.path.join(broken, "case.json"), json.dumps(
        {"case_id": "latex-broken", "title": "A Broken Document", "main_tex": "main.tex"}))
    b_out = os.path.join(tmp, "broken_out")
    run("run_case.py", ["--case", os.path.join(broken, "case.json"), "--out", b_out])
    bc = C.read_json(os.path.join(b_out, "compile_report.json"), {})
    bv = C.read_json(os.path.join(b_out, "validate_report.json"), {})
    br = C.read_json(os.path.join(b_out, "result.json"), {})
    checks.append(("broken_partial", br.get("status") == "partial", br.get("status")))
    checks.append(("broken_command", any(e.get("category") == "undefined_command" for e in bc.get("errors", [])), bc.get("errors")))
    checks.append(("broken_cite", "missing" in (bc.get("undefined_cites") or []), bc.get("undefined_cites")))
    checks.append(("broken_ref", "eq:missing" in (bc.get("undefined_refs") or []), bc.get("undefined_refs")))
    errs = [e.get("error") for e in bv.get("errors", [])]
    checks.append(("broken_validate_errors", bool(errs), errs))

    f_out = os.path.join(tmp, "fixed_out")
    write(os.path.join(tmp, "fixed.tex"), FIXED_TEX)
    run("run_case.py", ["--case", os.path.join(broken, "case.json"), "--out", f_out,
                        "--fixed", os.path.join(tmp, "fixed.tex")])
    fr = C.read_json(os.path.join(f_out, "result.json"), {})
    checks.append(("fixed_success", fr.get("status") == "success", fr.get("status")))
    checks.append(("fixed_diff", len(fr.get("changes", [])) > 0, len(fr.get("changes", []))))

    # missing graphics file
    miss = os.path.join(tmp, "miss"); os.makedirs(miss)
    write(os.path.join(miss, "main.tex"), r"""\documentclass{article}
\usepackage{graphicx}
\begin{document}
\includegraphics{missing_fig}
\end{document}
""")
    write(os.path.join(miss, "refs.bib"), GOOD_BIB)
    write(os.path.join(miss, "case.json"), json.dumps(
        {"case_id": "latex-miss", "main_tex": "main.tex"}))
    m_out = os.path.join(tmp, "miss_out")
    run("run_case.py", ["--case", os.path.join(miss, "case.json"), "--out", m_out])
    mi = C.read_json(os.path.join(m_out, "inspect.json"), {})
    checks.append(("missing_graphics", "missing_fig" in (mi.get("missing", {}).get("graphics") or []), mi.get("missing")))

    ok = all(c[1] for c in checks)
    for name, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {detail}")
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(checks),
                      "failed": [c[0] for c in checks if not c[1]],
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
