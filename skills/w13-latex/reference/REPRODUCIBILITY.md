# Reproducible build record

"复现得了" requires a third party to obtain the same product from the same
source and environment. The Skill writes two artifacts for that:

- `build_info.json` — machine-readable record
- `reproduce.txt` — human-readable commands and checksums

## What is recorded

| item | source |
| --- | --- |
| engine | `--engine` override, or CJK detection, else `pdflatex` |
| jobname | main file basename |
| commands | every engine/bibtex/biber invocation in order |
| rounds | per-round exit code and command |
| documentclass | `\documentclass` argument |
| packages | parsed `\usepackage` names |
| files | relative path → size and SHA-256 for tex/bib/cls/sty/figures |

## Round policy

- Pass 1: engine (nonstopmode, file-line-error).
- If `\bibliography{...}` is present and the package is not `biblatex`: run
  `bibtex <jobname>`; if `biblatex`: run `biber <jobname>`.
- Passes 2..N: engine again, so cross-references and citations converge.
- Default N = 3 when a bibliography exists, else 1; `--rounds` overrides.

The `.bib` files are copied into the build directory before BibTeX runs so the
build does not depend on the caller's `BIBINPUTS`.

## Engine selection

- Explicit `--engine` or `case.json.compiler` wins.
- Otherwise `xelatex` when the main source contains CJK characters, `pdflatex`
  otherwise.
- `lualatex` is available and can be selected explicitly.

## Replaying

```bash
# inside the project directory, with the recorded engine:
pdflatex -interaction=nonstopmode -file-line-error -output-directory=build main.tex
bibtex main          # run in build/, if a bibliography exists
pdflatex -interaction=nonstopmode -file-line-error -output-directory=build main.tex
pdflatex -interaction=nonstopmode -file-line-error -output-directory=build main.tex
```

The record does not claim package/font versions that the platform did not pin;
it records what the deterministic scripts can observe. Any unrecorded external
dependency is reported in `uncertainty` rather than assumed.
