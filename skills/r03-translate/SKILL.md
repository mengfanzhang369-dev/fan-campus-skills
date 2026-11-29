---
name: bilingual-paper-translator
description: Translate a scientific paper into a paragraph-aligned bilingual version with a locked terminology glossary, stable page/paragraph ids, preserved numbers, units, formulas and citation markers, explicit negation/hedge handling, and a mechanical QA report. Use when a case supplies a paper PDF/text plus a translation task requiring terminology consistency, cross-page/cross-column completeness, bilingual alignment and traceable evidence.
---

# Bilingual paper translator

Turn a paper into a **paragraph-aligned bilingual result** that a reviewer can
check line by line. The Skill is built around four failure modes that generic
translation prompts do not control:

1. **术语漂移** — the same term gets different translations in title, abstract,
   body, figure captions and conclusion.
2. **漏段/错位** — long text crossing pages or columns loses, repeats or reorders
   paragraphs.
3. **关系失真** — numbers, units, formulas, citations, negation and hedges drift.
4. **不可核验** — a translation cannot be traced back to a specific paragraph,
   and uncertain passages are smoothed over instead of marked.

The deterministic scripts enforce structure and preservation; the calling model
does the translation. Scripts never invent a translation.

## When to use

Use when the task asks for any of: 文献翻译、双语对照、术语一致性、长文分段翻译、
译文核验、段落级对齐、翻译质量检查. Input is a PDF or text paper plus a case file.

Do not use for: OCR-only recovery without a translation request; literary
translation where terminology locking is irrelevant; summarisation instead of
translation.

## Inputs

| input | requirement |
| --- | --- |
| `/input/case.json` | `case_id`; optional `title`, `authors`, `year`, `doi`, `venue`, `source_lang`, `target_lang`, `paper` path |
| `/input/task.md` | task text; read it before choosing the target language |
| paper | PDF or UTF-8 text; PDF may have a text layer or be scanned |
| optional glossary | `glossary.txt` supplied by the case; otherwise build one |

`target_lang` defaults to `zh` only when the task is Chinese; otherwise read it
from the case. Do not guess metadata that is absent.

## Outputs (under `/app/output`)

| file | content |
| --- | --- |
| `result.json` | contract fields, status, uncertainty, artifacts |
| `translation.json` | full bilingual segments with page/paragraph ids |
| `bilingual.md` / `bilingual.txt` | human-readable and flat alignment |
| `glossary.txt` | locked glossary actually used |
| `validation_report.json` | coverage, term/number/citation/negation checks, flags |
| `quality_report.json` | local quality index (regression heuristic, not official) |
| `translation_report.md` | QA summary and flagged segments |
| `bilingual_report.docx` + `.pdf` + `report_preview-*.png` | editable report and real rendered preview |
| `extraction/` | segments, sentences, pages, source text with ids |

`result.json` must contain `case_id`, `status`, `paper`, `translation`,
`segments`, `glossary`, `evidence`, `quality`, `uncertainty`, `artifacts`, and
the declared `output_contract` fields.

## Workflow

### 1. Extract with stable ids

```bash
python3 scripts/extract.py --case /input/case.json --out /app/output
```

Read `extraction/extraction.json` first:

- `text_layer: false` → stop normal translation, report `OCR_required`, render
  pages, and only proceed if an OCR tool is available. Do not translate page
  numbers as if they were content.
- `column_aware: true` → blocks were ordered left column then right column.
- Each segment id is `p{page}.b{block}.{paragraph}`, e.g. `p3.b7.1`. **Never
  renumber, merge or split ids**; the id is the alignment key.

### 2. Generate term candidates

```bash
python3 scripts/terms.py --extraction /app/output/extraction --out /app/output
```

`terms_candidates.txt` is a candidate list, not a glossary. It includes
abbreviations, expansions, repeated phrases and domain words with page numbers.

### 3. Build and lock the glossary

Create `/app/work/glossary.txt` with exactly these columns:

```tsv
source	target	category	note
metformin	二甲双胍	drug	干预药物
HbA1c	HbA1c	biomarker	缩写保留原文
```

Rules:

- Select 15–40 domain terms that affect meaning: interventions, outcomes,
  diseases, methods, statistics, abbreviations.
- One source term → exactly one target. No synonyms, no “A/B” alternatives.
- Keep gene/protein names, trial names and standard abbreviations in Latin
  script when that is the field convention; write the Chinese full form on first
  occurrence and keep the abbreviation in the glossary.
- Lock before translating. If a term is changed later, re-run validation on the
  whole document.

```bash
python3 scripts/glossary.py --glossary /app/work/glossary.txt --out /app/work/glossary.json
```

Duplicate source terms with different targets are hard errors.

### 4. Translate segment by segment

Write `/app/work/translations.json`:

```json
{
  "case_id": "case-001",
  "source_lang": "en",
  "target_lang": "zh",
  "segments": [
    {"id": "p1.b2.1", "target": "背景：……", "notes": "译法依据"},
    {"id": "p1.b9.1", "target": "", "status": "skipped",
     "skip_reason": "reference list: keep bibliographic entries as-is"}
  ]
}
```

Rules:

- One entry per extracted segment id; no missing, duplicate or unknown ids.
- Do not include a rewritten `source`; the validator compares it to the
  extracted text and rejects changes.
- Preserve **numbers, units, formulas, figure/table/equation numbers, citation
  markers, DOI and gene/protein symbols**. Chinese punctuation is fine; the
  numbers and markers are not.
- Preserve negation and modality: `did not` → 未/没有; `may/might/suggest` →
  可能/提示, not 证明/证实.
- References, acknowledgements and page numbers may be `skipped` with a
  concrete reason; prose paragraphs may not.
- Translate in page-sized chunks, save `translations.json` after each chunk, and
  keep ids stable. This survives the 64-request / 900-second budget.

A ready prompt template is in `reference/PROMPT.md`.

### 5. Validate and fix

```bash
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --translations /app/work/translations.json --glossary /app/work/glossary.txt
```

Or run the pieces:

```bash
python3 scripts/validate.py --translations /app/work/translations.json \
  --extraction /app/output/extraction --glossary /app/work/glossary.json --out /app/output
python3 scripts/quality.py --validation /app/output/validation_report.json \
  --glossary /app/work/glossary.json --out /app/output
```

Read `validation_report.json`:

- `status: success` requires coverage 100%, term consistency 100%, number,
  citation and negation retention 100%, and zero hard errors.
- Flags are review prompts. Fix the translation or explain the flag in
  `notes`; do not delete the flag by editing the report.

Common flags and fixes:

| flag | typical cause | fix |
| --- | --- | --- |
| `term_missing` | glossary target absent | use the locked target exactly |
| `number_missing` | number dropped or changed | restore the source number |
| `citation_missing:*` | `[n]`, `Fig. n`, `Table n`, `\cite{}` lost | restore marker/number |
| `formula_missing` | `$...$` or equation lost | keep formula verbatim |
| `negation_missing` | `not/without/no` became positive | restore 不/未/无/没有 |
| `hedge_strengthened` | `may` became 证明/证实 | use 可能/提示 |
| `untranslated` | target equals source | translate or mark skip with reason |
| `length_ratio_outlier` | omission or padding | check for missing clauses |
| `source_changed` | model rewrote source | remove the `source` field |

### 6. Export and inspect

`run_case.py` already exports. Confirm:

- `translation.json` segment count equals extraction segment count.
- `bilingual.md` alternates EN/ZH with the same ids.
- `bilingual_report.pdf` and `report_preview-*.png` exist and are readable.
- `result.json.status` is `success` or an honest `partial` with reasons.

## Glossary format

Tab-separated UTF-8 text, header required. `source` and `target` are required; `category` and
`note` are optional but recommended. Matching is case-insensitive and
whitespace-flexible with word boundaries; Chinese targets are substring
matched. Do not put regex in the glossary.

## Status and uncertainty

| status | meaning |
| --- | --- |
| `success` | all prose translated, glossary locked, all retention checks 100%, no hard errors |
| `partial` | some segments skipped/untranslated, missing glossary, OCR needed, or review flags remain |
| `failed` | no material, unreadable file, or no segments extracted |

`uncertainty` must list missing metadata, missing glossary, OCR/text-layer
problems, skipped segments and remaining flags. Never write an unsupported
number or a fabricated citation.

## Minimal example

```bash
python3 scripts/extract.py --case examples/case.json --out /tmp/demo
python3 scripts/terms.py --extraction /tmp/demo/extraction --out /tmp/demo
# copy examples/glossary.txt to /tmp/demo/glossary.txt
python3 scripts/run_case.py --case examples/case.json --out /tmp/demo \
  --translations examples/translations.json --glossary examples/glossary.txt
```

Expected: `status=success`, 9 segments, 8 translated + 1 skipped reference
list, 34 glossary hits, 31 numbers, 4 citations and 1 formula preserved. This is
a **synthetic example**, not an official case result.

## Limits

- Translation quality is the model's responsibility; scripts verify preservation,
  not literary quality.
- Columns are ordered from `pdftotext -bbox-layout`; heavily overlapping text
  boxes, rotated text and complex tables may still need manual ordering.
- Formulas and tables that are raster images have no text layer and are flagged,
  not guessed.
- Reference lists are normally skipped and kept in the original format.
- The local quality index is a regression heuristic; official scores come from
  the platform only.
