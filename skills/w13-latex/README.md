# latex-build-doctor

Compile, diagnose and repair LaTeX manuscripts. The Skill detects the project
structure, runs the required compiler rounds, parses every error to file and
line with a root-cause category, verifies the repaired source, and exports
editable `.tex`, PDF, previews and a reproducible build record.

## Pipeline

```
inspect ──► compile (engine + bibtex/biber + more rounds) ──► parse log
        ──► model fixes work/main_fixed.tex ──► recompile
        ──► validate ──► export .tex / PDF / PNG / zip + result.json
```

- `inspect.py` finds the main file, `\documentclass`, packages, bibliography,
  `\input`/`\include`, graphics, citations, labels and missing resources.
- `compile.py` runs pdfLaTeX/XeLaTeX with `-file-line-error`, adds BibTeX/biber
  when a bibliography exists, then reruns, and parses errors to file/line and
  category; undefined references and citations are collected separately.
- `validate.py` checks compile success, reference/citation integrity and document
  structure.
- `export.py` writes editable `main.tex`, `latex_project.zip`, `paper.pdf`,
  previews, `changes.txt`, `sources.json`, and the reproducibility record.
- `run_case.py` orchestrates the inspect→compile→validate→export loop and accepts
  `--fixed` for the repaired source.

All Skill resources use `.md`, `.txt`, `.json` or `.py`. No `.tex`, `.log`,
`.pdf`, `.png`, `.tsv` or `.jsonl` is shipped, because the platform's Skill
resource checker rejects such extensions in `outputs/`/`results/` before
evaluation. Runtime outputs (`.tex`, `.pdf`, `.png`, `.zip`) are generated, not
bundled.

## Measured synthetic evidence

These are regression observations on synthetic projects, not contest results.

| check | result |
| --- | --- |
| compilable project | pdfLaTeX + BibTeX, 0 errors, 0 undefined, `success` |
| broken project | `undefined_command` at `main.tex:8`, `missing` citation, `eq:missing` reference → `partial` |
| repair path | fixed `.tex` → recompile → `success`, unified diff of 18 lines |
| missing graphic | `missing_fig` reported by `inspect.py` |
| reproducibility | engine, commands, rounds, package list, file checksums recorded |
| regression suite | 14/14 checks pass (`scripts/selftest.py`) |
| preview | compiled PDF rendered to `preview-*.png` |

Run the suite:

```bash
python3 scripts/selftest.py
```

## Quick start

```bash
# initial compile and diagnostics
python3 scripts/run_case.py --case /input/case.json --out /app/output

# after the model writes /app/work/main_fixed.tex
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --fixed /app/work/main_fixed.tex
```

Or step by step:

```bash
python3 scripts/inspect.py --case /input/case.json --out /app/output
python3 scripts/compile.py --main /path/to/main.tex --out /app/output
# read error_report.txt, fix, then:
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --fixed /app/work/main_fixed.tex
```

## Outputs

| file | purpose |
| --- | --- |
| `result.json` | contract fields, status, build, errors, changes, uncertainty |
| `main.tex` | editable repaired source |
| `latex_project.zip` | full editable project |
| `paper.pdf` + `preview-*.png` | compiled product and preview |
| `compile_report.json` | engine, rounds, parsed diagnostics |
| `error_report.txt` | human-readable error list |
| `validate_report.json` | structural checks |
| `build_info.json` + `reproduce.txt` | reproducible build record |
| `changes.txt` | source diff |
| `sources.json` / `sources.txt` | citations, labels, bibliography, checksums |

## Design decisions

- **All diagnostics, not the first one.** `-interaction=nonstopmode` keeps going;
  the log is parsed for every error and grouped by category.
- **Fix, then verify.** The repair is a separate file; the fixed source is
  recompiled and validated, so the deliverable is the result of a closed loop.
- **Source, not screenshots.** The primary deliverable is editable `.tex`; the
  PDF and PNG are inspection artifacts.
- **Reproducible by record.** Engine, commands, rounds, packages and file
  checksums are saved; no hidden environment assumptions.
- **Honest partials.** Missing packages, fonts, graphics and undefined items are
  reported, never fabricated.

## Limits

- Repair quality is the model's responsibility; scripts compile and verify, they
  do not rewrite prose or formulas.
- Package/font installation is outside the deterministic scripts.
- Complex class files and custom templates may need manual review of required
  fields.
- External bibliography sources are not fetched; `.bib` files must be present.
- Official scores are platform-generated; local rates are regression diagnostics.

## Layout

```
SKILL.md                    agent-facing workflow and rules
README.md                   this note
scripts/common.py           project discovery, log parsing, error classification
scripts/inspect.py          structure, packages, citations, labels, missing files
scripts/compile.py          multi-round compile + log parse
scripts/validate.py         compile/ref/citation/structure checks
scripts/export.py           .tex/PDF/PNG/zip + result.json
scripts/run_case.py         orchestration
scripts/selftest.py         regression tests
reference/                  error categories, schema, reproducibility, templates, QA
examples/                   synthetic project, example outputs
```
