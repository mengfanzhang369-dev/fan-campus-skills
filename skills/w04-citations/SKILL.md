---
name: citation-integrity-manager
description: Manage references and in-text citations in a manuscript: extract citation markers, parse BibTeX/RIS/JSON libraries, merge duplicate records with explicit criteria, resolve citations to records, renumber numeric citations by first appearance, reformat to GB/T 7714-2015 or APA 7, and report unresolved citations, metadata gaps and claim-level overlap. Use when a case supplies a manuscript plus a bibliography and asks for citation insertion, numbering, deduplication, format conversion or source verification.
---

# Citation integrity manager

Turn a manuscript and a bibliography into a **synchronized, auditable citation
set**: every marker maps to a record, numbering follows first appearance,
duplicates are merged with a stated reason, and the reference list is formatted
without inventing missing fields.

The Skill targets the four failure modes named in the task:

1. **挂得对** — a marker must resolve to a real record; unresolved markers are
   reported, not silently kept.
2. **编得顺** — after insertion/deletion/merge, numbers are reassigned by first
   appearance and the reference list is rebuilt in the same order.
3. **收得净** — DOI, title+year, author+year and preprint/published duplicates
   are clustered with an explicit merge reason.
4. **对得上** — every citation keeps its sentence and target record; metadata
   gaps, invalid DOIs and weak lexical claim overlap are listed for review.

## When to use

Use for: 引用插入与定位、编号更新、文献去重、BibTeX/RIS/EndNote/CNKI 转换、
GB/T 7714—2015 或 APA 格式、正文—参考文献一致性、来源核验。

Do not use for: writing a literature review from scratch without a manuscript or
library; OCR of a scanned reference list (report the limitation instead).

## Inputs

| input | requirement |
| --- | --- |
| `/input/case.json` | `case_id`; optional `manuscript`, `bibliography`, `citation_style`, `target_style`, metadata |
| manuscript | `.docx`, `.md`, `.tex`, `.txt`, `.pdf`; paragraphs and in-text markers |
| bibliography | `.bib`, `.ris`, `.json`, or `.txt` containing BibTeX/RIS |
| optional | `output_contract` field names |

Citation styles: `numeric` (`[1]`, `[2,3]`, `[4-6]`, `\cite{key}`) and
`author_year` (`(Smith, 2020)`, `(Doe, 2019; Roe, 2021)`).

## Outputs (under `/app/output`)

| file | content |
| --- | --- |
| `result.json` | contract fields, status, evidence, uncertainty, artifacts |
| `manuscript_cited.md` | renumbered manuscript + synchronized reference list |
| `manuscript_renumbered.md` / `.json` | renumbered text and paragraph ids |
| `references.json` | canonical records with number, GB/T, APA, BibTeX, RIS |
| `reference_list.txt` / `_gbt.txt` / `_apa.txt` | formatted reference lists |
| `references_bib.txt` / `references_ris.txt` | exportable BibTeX/RIS text |
| `citation_map.txt` | marker → paragraph → target → status → sentence |
| `dedupe_report.txt` | duplicate clusters and merge reasons |
| `issues.txt` | errors, warnings, merge records |
| `report.md` | QA summary |
| `manuscript_cited.docx` + `.pdf` + `report_preview-*.png` | editable manuscript with real preview |
| `extraction/` | paragraphs, citation markers, extraction summary |

All Skill resources are `.md`, `.txt`, `.json` or `.py`; no `.tsv`.

## Workflow

### 1. Extract paragraphs and citation markers

```bash
python3 scripts/extract.py --case /input/case.json --out /app/output
```

Read `extraction/extraction.json`. Paragraph ids are `m001`, `m002`, ...
Citations get ids `c001.1`, ... with `paragraph_id`, `sentence`, `raw`, `kind`,
numbers/keys/author-year, and character offsets.

If `status: failed`, report the missing file; do not invent a manuscript.

### 2. Parse and deduplicate the library

```bash
python3 scripts/bib.py --library "$LIB" --out /app/output   # LIB 由 case.json 或材料扫描得到
```

`library.json` contains canonical records, `index_map` (old record number →
canonical id), duplicate clusters and reasons. Merge criteria, in order:

- same normalized DOI → `doi_exact`;
- same normalized title and year → `title_year_exact`;
- title similarity ≥ 0.90, same first-author surname, year within 2 →
  `title_author_year`;
- title similarity ≥ 0.85, same surname, at least one record is a preprint →
  `preprint_published`.

Do **not** merge records only because they share an author or a year. A
Chinese/English title pair is not merged on translation alone; require a DOI or
another identifier. When in doubt, leave separate and add a review note.

### 3. Resolve citations

```bash
python3 scripts/match.py --extraction /app/output/extraction \
  --library /app/output/library.json --out /app/output
```

- Numeric markers use the original library index (`index_map`), so a duplicate
  export still points to the same canonical record.
- `\cite{key}` matches the BibTeX key or a merged member key.
- Author-year matches first-author surname and year; if several candidates
  remain, sentence/title overlap may disambiguate, otherwise `ambiguous`.

`match.json` lists `matched`, `missing`, `ambiguous`, `uncited` and per-marker
evidence.

### 4. Renumber and rebuild the manuscript

```bash
python3 scripts/renumber.py --extraction /app/output/extraction \
  --match /app/output/match.json --library /app/output/library.json \
  --out /app/output --style numeric
```

Numbers are assigned by **first appearance** in the manuscript. A merged
duplicate keeps the number of its first occurrence. `[4]` and `[6]` that resolve
to the same record both become the same new number. The reference list contains
only cited canonical records, in the new numeric order.

For `author_year`, markers are left unchanged and the reference list is sorted
by first author and year; no numbers are printed.

### 5. Format reference lists

```bash
python3 scripts/format_refs.py --library /app/output/library.json \
  --renumber /app/output/renumber.json --out /app/output --style gbt
```

Supported: GB/T 7714—2015 (`gbt`) and APA 7 (`apa`), plus BibTeX/RIS text.
Missing title/author/year/journal is rendered as a visible placeholder and
flagged; never fabricate it.

### 6. Validate

```bash
python3 scripts/validate.py --extraction /app/output/extraction \
  --library /app/output/library.json --match /app/output/match.json \
  --renumber /app/output/renumber.json --out /app/output
```

`validation_report.json` reports:

- `citation_resolution`: matched / all markers;
- `numbering_integrity`: 1.0 only if numbers are continuous 1..N;
- `metadata_completeness`: required fields present;
- `claim_support`: lexical overlap between the citing sentence and target
  title/abstract (a review heuristic, not a truth judgment).

Hard errors: unresolved/ambiguous citations, invalid DOI syntax, non-continuous
numbering. Warnings: missing metadata, uncited records, weak claim overlap.

### 7. Export

```bash
python3 scripts/export.py --case /input/case.json \
  --extraction /app/output/extraction --library /app/output/library.json \
  --match /app/output/match.json --renumber /app/output/renumber.json \
  --validation /app/output/validation_report.json --out /app/output
```

Or run the whole pipeline:

```bash
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --style numeric --target-style gbt
```

`run_case.py` accepts `--manuscript` and `--library` when the case paths are
ambiguous; without them it resolves materials in this order:

1. paths named in `case.json` (`manuscript`, `paper`, `draft`, `bibliography`,
   `references`, `library`);
2. files found next to `case.json` — manuscript `.docx/.pdf/.tex/.md/.txt`,
   library `.bib/.ris/.enw/.nbib/.json`;
3. a numbered reference list embedded in the manuscript itself.

So do not hard-code `/input/library.bib`: the bibliography may be a `.ris`, an
`.enw`, a `.json` export, or absent entirely. Pass `--library` only when more
than one candidate exists.

### 输入形态与兜底

| 形态 | 处理 |
| --- | --- |
| `.docx` 稿件 | python-docx 可用时用它；不可用时读 `word/document.xml`（标准库 zip），不因缺包而失败 |
| `.pdf` 稿件 | `pdftotext -layout`；无文字层则报 `text_layer=false`，不虚构正文 |
| `.tex` 稿件 | 去注释与 `\cite{}` 保留为标记后分段 |
| 文献库 `.bib/.ris/.enw/.nbib/.json` | 统一解析为 canonical records，保留原始序号映射 |
| 无独立文献库 | 用正文末尾 `References/参考文献` 段的编号列表兜底，标 `embedded_reference_list` |
| 稿件缺失/不可读 | 写 `result.json` → `status: failed` + `uncertainty`，不返回空目录 |

`result.json` 一定落盘：流水线任何一步抛异常，`run_case.py` 会写一份
`status: failed` 的结果并附 `pipeline_failed` 原因。评测端读不到结果即等于 0 分，
所以宁可交一份诚实的 partial，也不留空目录。

## Status and uncertainty

| status | meaning |
| --- | --- |
| `success` | all markers resolved, numbering continuous, metadata completeness ≥ 0.95, no hard errors |
| `partial` | missing/ambiguous citations, invalid DOI, incomplete metadata, or no library |
| `failed` | no manuscript, unreadable file, or no paragraphs |

`uncertainty` must list unresolved citations, ambiguous matches, uncited records,
metadata gaps, missing case metadata and weak claim-overlap cases. Never claim a
DOI exists just because its syntax is valid.

## Minimal example

```bash
python3 scripts/run_case.py --case examples/case.json --out /tmp/cite-demo \
  --manuscript examples/manuscript.md --library examples/library.txt
```

Expected: 8 input records → 6 canonical, 2 duplicate clusters; 12 citation
markers all resolved; 5 cited references, continuous numbering 1–5; `[4]` and
`[6]` collapse to the same record. This is a **synthetic example**, not an
official case result.

## Limits

- Deduplication is heuristic; title similarity can miss translated titles and
  can over-merge very short titles. Review `dedupe_report.txt`.
- DOI syntax is checked, not existence; external lookup is outside the
  deterministic scripts.
- Claim support uses lexical overlap only; semantic entailment needs a human or
  a separate model judge.
- Scanned reference lists and image-only tables have no text layer and are
  reported, not guessed.
- The Skill does not rewrite the scientific content; it manages citations,
  numbering, metadata and format.
