# citation-integrity-manager

Manage references and in-text citations in a manuscript: extract markers, parse
BibTeX/RIS/JSON libraries, merge duplicates with explicit criteria, resolve every
citation to a canonical record, renumber by first appearance, format GB/T
7714—2015 or APA 7, and export an editable manuscript with a synchronized
reference list.

## Pipeline

```
extract manuscript ──► parse/dedupe library ──► resolve citations
                   ──► renumber by first appearance ──► format GB/T / APA
                   ──► validate ──► DOCX/PDF/PNG + result.json
```

- `extract.py` reads DOCX/MD/TEX/TXT/PDF, assigns `m001` paragraph ids, and records
  numeric, LaTeX and author-year markers with sentence and offsets.
- `bib.py` parses BibTeX, RIS and JSON; normalizes DOI/title/year/authors; merges
  DOI, title+year, author+year and preprint/published duplicates; keeps an
  `index_map` from old record numbers to canonical ids.
- `match.py` resolves numeric indices, cite keys and author-year pairs; reports
  missing and ambiguous markers instead of guessing.
- `renumber.py` assigns numbers by first appearance, collapses duplicate exports,
  and rebuilds the manuscript text.
- `format_refs.py` writes GB/T 7714—2015, APA 7, BibTeX and RIS text.
- `validate.py` checks resolution, numbering continuity, metadata completeness
  and lexical claim overlap.
- `export.py` writes `result.json`, Markdown/JSON text outputs, a DOCX
  manuscript with a real PDF/PNG preview, citation map and issue report.

All resources use `.md`, `.txt`, `.json` or `.py`; no `.tsv` is shipped, because
the platform's Skill resource checker rejects that extension before evaluation.

## Measured synthetic evidence

These are regression observations on `examples/manuscript.md` and
`examples/library.txt`, not contest results.

| check | result |
| --- | --- |
| library input | 8 records → 6 canonical, 2 duplicate clusters |
| DOI duplicate | `smith2020` + `smith2020dup` merged by exact DOI |
| preprint/published | `lee2018preprint` + `lee2019` merged by title/author/year |
| citations | 12/12 resolved, 0 missing, 0 ambiguous |
| renumbering | continuous 1–5; `[4]` and `[6]` collapse to the same record |
| references | 5 cited records; 1 uncited record flagged |
| metadata completeness | 1.0 |
| regression suite | 14/14 checks pass (`scripts/selftest.py`) |
| missing citation | out-of-range `[9]` produces `partial` + `unresolved_citations` |
| author-year | `(Smith, 2020)` style resolves; reference list unnumbered |
| invalid DOI | `doi_invalid` error raised |
| preview | DOCX → PDF → PNG renders the manuscript and citation table |

Run the suite:

```bash
python3 scripts/selftest.py
```

## Quick start

**一条命令跑完整流水线**，产出可编辑稿件 + 同步文献表 + 证据：

```bash
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --style numeric --target-style gbt   # 材料由 case.json 或目录扫描解析
```

脚本从 `case.json` 或目录扫描解析 manuscript/library，无独立文献库时回退到
正文末尾的编号文献表；任何一步失败都留 `status: failed` 的 `result.json`。
主交付物是 `manuscript_cited.md`/`.docx`（可编辑稿件）与 `manuscript_cited.pdf`
+ 预览 PNG；`result.json` 是证据层。脚本跑不通才走 `SKILL.md` 的手工兜底。

## Outputs

| file | purpose |
| --- | --- |
| `result.json` | contract fields, status, evidence, uncertainty |
| `manuscript_cited.md` | renumbered manuscript + reference list |
| `references.json` | canonical records with GB/T, APA, BibTeX, RIS |
| `reference_list.txt` | selected target style |
| `citation_map.txt` | marker → paragraph → target → status → sentence |
| `dedupe_report.txt` | duplicate clusters and reasons |
| `issues.txt` | errors, warnings, merge records |
| `manuscript_cited.docx` + `.pdf` + `report_preview-*.png` | editable manuscript and real preview |

## Design decisions

- **First appearance wins.** Numeric numbers are reassigned in reading order, and
  duplicate exports collapse to the earliest number.
- **Merge reasons are explicit.** Every cluster records DOI/title/year/preprint
  evidence; no silent merge.
- **No invented metadata.** Missing title/author/year/journal becomes a visible
  placeholder and a warning.
- **No false certainty.** DOI syntax is not existence; claim support is lexical
  overlap, not semantic entailment.
- **Deterministic scripts.** No network, no model call and no stochastic step
  inside the scripts.

## Limits

- Deduplication is heuristic; translated titles and very short titles need review.
- Author-year matching can be ambiguous when authors share surname/year; the
  script reports it instead of guessing.
- Scanned reference lists and image-only tables cannot be parsed.
- Citation insertion into uncited claims is a writing decision; the Skill
  validates and synchronizes existing markers, and can report uncited claims but
  does not invent a citation.
- Official scores are platform-generated; the local rates are regression
  diagnostics.

## Layout

```
SKILL.md                    agent-facing workflow and rules
README.md                   this note
scripts/common.py           parsing, normalization, citation extraction
scripts/extract.py          manuscript paragraphs and markers
scripts/bib.py              BibTeX/RIS/JSON parse + dedupe
scripts/match.py            marker → record resolution
scripts/renumber.py         first-appearance numbering
scripts/format_refs.py      GB/T, APA, BibTeX, RIS
scripts/validate.py         resolution/numbering/metadata/claim checks
scripts/export.py           documentation, DOCX/PDF/PNG, result.json
scripts/run_case.py         orchestration
scripts/compare.py          baseline vs skill delta
scripts/selftest.py         regression tests
reference/                  schema, dedupe, citation, formatting, QA, errors
examples/                   synthetic manuscript, library, author-year variant, example output
```
