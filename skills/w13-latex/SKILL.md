---
name: latex-build-doctor
description: Compile, diagnose and repair a LaTeX manuscript project. Detect the main file, packages, citations, labels and missing resources; compile the required rounds (pdfLaTeX/XeLaTeX plus BibTeX/biber); parse errors to file, line and root-cause category; guide fixes; verify the repaired source compiles with no undefined references or citations; and export editable .tex, PDF, previews and a reproducible build record. Use when a case supplies a LaTeX project and asks for writing, compilation, template adaptation or error fixing.
---

# LaTeX build doctor

Turn a LaTeX project into a **compiled, editable, reproducible** manuscript. The
Skill does not stop at the first error: it runs the required compiler rounds,
collects every diagnostic with file and line, and checks that the fixed source
is structurally sound.

The workflow targets the four failure modes named in the task:

1. **编译得通** — compile the specified engine for the required rounds; locate
   errors by file/line/root cause instead of showing only the first message.
2. **改得对** — formulas, labels, citations, bibliography, figures and tables
   must both follow the source intent and satisfy the template.
3. **交得可用** — deliver editable `.tex` and the project files, not a PDF,
   screenshot or an uncompilable fragment.
4. **复现得了** — record engine, rounds, commands, packages and file checksums.

## When to use

Use for: LaTeX 源码写作与修改、公式/表格/引用编辑、模板适配、编译错误定位与修复、
可重复构建、交叉引用与参考文献收敛。

Do not use for: editing a Word manuscript; OCR of a scanned PDF (report the
limitation); summarising a paper instead of compiling it.

## Inputs

| input | requirement |
| --- | --- |
| `/input/case.json` | `case_id`; optional `main_tex`, `compiler`/`engine`, `template`, metadata |
| LaTeX project | `.tex` (with `\documentclass`), optional `.bib`, `.cls`, `.sty`, `.bst`, figures |
| `/input/task.md` | target template/style or required fields when present |

Engines: `pdflatex` (default), `xelatex` (selected automatically when the source
contains CJK), `lualatex`. Bibliography: `bibtex` for `\bibliography`, `biber`
for `biblatex`.

## Outputs (under `/app/output`)

| file | content |
| --- | --- |
| `result.json` | contract fields, status, build, errors, changes, sources, uncertainty |
| `main.tex` | editable repaired source |
| `latex_project.zip` | full editable project (tex/bib/cls/sty) |
| `paper.pdf` + `preview-*.png` | compiled product and rendered preview |
| `compile_report.json` | engine, rounds, commands, parsed errors/warnings |
| `error_report.txt` | human-readable diagnostics |
| `validate_report.json` | compile/ref/citation/structure checks |
| `build_info.json` + `reproduce.txt` | reproducible build record |
| `changes.txt` | unified diff original → repaired source |
| `sources.json` / `sources.txt` | citations, labels, bibliography and file checksums |
| `project.txt` / `inspect.json` | project structure and missing files |

## Workflow

### 1. Inspect the project

```bash
python3 scripts/inspect.py --case /input/case.json --out /app/output
```

Read `project.txt` and `inspect.json`: main file, `\documentclass`, packages,
`\bibliography`, `\input`/`\include`, graphics, `\cite` keys, `\label`/`\ref`,
and missing files (inputs, graphics, `.bib`, non-standard `.cls`).

### 2. Compile for the required rounds

```bash
python3 scripts/compile.py --main /path/to/main.tex --out /app/output
```

`compile.py` runs the engine, then `bibtex`/`biber` when a bibliography exists,
then the engine twice more, and parses the log into `error_report.txt`:

- errors with file and line, grouped by root-cause category;
- missing files, undefined references, undefined citations, multiply-defined
  labels;
- overfull/underfull boxes and package warnings.

### 3. Fix the source

Write the repaired file to `/app/work/main_fixed.tex`. Rules:

- Do not invent content, numbers, references or citations. Preserve the source's
  facts and `\label`/`\cite` keys.
- Fix the root cause: an undefined command, a missing `$`/brace, a wrong
  environment, a missing package, a bad `\ref`/`\cite` key, a missing file.
- Keep `\documentclass`, template-required fields and the bibliography intact.
- Split large changes into one pass at a time and recompile after each pass.

Fix guidance per category is in `reference/ERROR_CATEGORIES.md`.

### 4. Recompile the repaired source and verify

```bash
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --fixed /app/work/main_fixed.tex
```

`run_case.py` re-inspects, compiles, validates and exports. `result.json.status`
is `success` only when the PDF exists, there are no compile errors, and there are
no undefined references or citations.

### 5. Deliver

Confirm `main.tex` (editable), `paper.pdf`, `preview-*.png` and
`latex_project.zip` exist. `changes.txt` shows the source diff;
`build_info.json` records the engine, commands and file checksums.

## Error handling

| situation | action |
| --- | --- |
| no main `.tex` | report the missing file; do not invent one |
| `undefined_command` | find the misspelled command or missing `\usepackage` |
| `missing_file` | add the file/package or correct the path |
| `brace` / `math_mode` | balance `{}`, `$...$`, `\[...\]` |
| `undefined_environment` | check `\begin`/`\end` names |
| `package_option_clash` | resolve `\PassOptionsToPackage` or load once |
| `undefined_cites` | check `\cite` keys against the `.bib` |
| `undefined_refs` | check `\ref`/`\eqref` against `\label` |
| missing font (XeLaTeX) | report the font; do not replace it with a fake one |
| raster figure / scanned PDF | report `OCR_required`; do not transcribe |

## Status and uncertainty

| status | meaning |
| --- | --- |
| `success` | PDF produced, zero compile errors, no undefined refs/citations, structure complete |
| `partial` | PDF or diagnostics exist but errors/undefined items remain |
| `failed` | no main file, no PDF, or unreadable project |

`uncertainty` must list remaining errors, undefined items, warnings and missing
resources. Never report a compile as successful when the PDF is missing.

## Minimal example

```bash
python3 scripts/demo.py --out /tmp/latex-demo
```

`demo.py` materialises the synthetic `.tex`/`.bib` from the text-only
`examples/good/` and runs the full pipeline. This is an example only; see
`examples/example_output/` for the diagnostics and results. It does not contain
an official case answer.

## Limits

- Repair quality is the model's responsibility; the scripts compile, parse and
  verify, they do not rewrite prose.
- Engine selection is heuristic (CJK → XeLaTeX); an explicit `compiler` in
  `case.json` wins.
- `-file-line-error` output is parsed, but some package internals report line
  `1`; treat those as approximate.
- External package/font installation is outside the deterministic scripts; a
  missing package is reported, not fabricated.
- The local validation rates are regression diagnostics, not official scores.
