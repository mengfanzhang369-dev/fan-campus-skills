# bilingual-paper-translator

Translate a scientific paper into a **paragraph-aligned bilingual result** with
a locked glossary, stable page/paragraph ids, preserved numbers, units,
formulas and citations, and a mechanical QA report.

The Skill targets the four failure modes named in the task: terminology drift,
lost or reordered paragraphs across pages/columns, distorted relations (numbers,
negation, hedging), and untraceable translations.

## Pipeline

```
extract ──► term candidates ──► translator locks glossary
        ──► translator writes translations.json
        ──► validate (coverage, terms, numbers, citations, formulas, negation, anchors)
        ──► quality summary ──► bilingual MD + tab-separated text + DOCX/PDF/PNG + result.json
        ──► locate: cut every claimed span out of the page text again
```

- `extract.py` parses `pdftotext -bbox-layout` blocks, orders left/right columns,
  keeps headers/footers at the edges, and assigns `p{page}.b{block}.{paragraph}`
  ids with character offsets. It falls back to `pdftotext -layout` when boxes are
  unavailable.
- `terms.py` proposes abbreviations, expansions, repeated phrases and domain
  words with page numbers. Targets are deliberately empty: the translator fills
  them, the script does not invent translations.
- `glossary.py` locks one target per source and rejects conflicting duplicates.
- `validate.py` checks that every segment is covered exactly once, every locked
  term is used, numbers, units, formulas, citations and negation survive, and
  every claimed page/offset span still resolves against the page text.
- `quality.py` aggregates coverage and retention rates into a local index.
- `locate.py` re-cuts a segment or a single sentence out of the extracted page
  text by its recorded offsets, so a reviewer can read the quote the report
  claims instead of trusting it.
- `export.py` writes bilingual Markdown and tab-separated text, a locked glossary, a DOCX report
  with a real PDF/PNG preview, and `result.json`.

## Measured synthetic evidence

These are regression observations on a synthetic paper
(`examples/sample_paper.txt`), not contest results.

| check | result |
| --- | --- |
| 9 extracted segments | 8 translated, 1 reference list skipped |
| coverage | 1.0 |
| glossary hits | 34/34 locked targets present (`term_consistency=1.0`) |
| numbers | 31/31 preserved (`number_retention=1.0`) |
| citations | 4/4 preserved (`citation_retention=1.0`) |
| formulas | 1/1 preserved |
| negation | 4/4 preserved (`negation_retention=1.0`) |
| anchors | 9/9 segments re-cut from the page text byte-for-byte (`anchor_verified=1.0`, `locate.py --verify`) |
| hard errors | 0 |
| regression suite | 14/14 checks pass (`scripts/selftest.py`) |
| two-column order | left header/body → right header/body → footer page number |
| scanned PDF | `text_layer=false`, page previews rendered, no invented text |

The regression suite deliberately breaks the translation and confirms the
validator catches term drift, lost numbers, lost citations, lost formulas, lost
negation, missing segments and altered source text.

Run it:

```bash
python3 scripts/selftest.py
```

## Quick start

```bash
python3 scripts/extract.py --case /input/case.json --out /app/output
python3 scripts/terms.py --extraction /app/output/extraction --out /app/output

# translator creates /app/work/glossary.txt, then:
python3 scripts/glossary.py --glossary /app/work/glossary.txt --out /app/work/glossary.json

# translator creates /app/work/translations.json, then:
python3 scripts/validate.py --translations /app/work/translations.json \
  --extraction /app/output/extraction --glossary /app/work/glossary.json --out /app/output

# fix what the flags name, re-validate, then export once:
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --translations /app/work/translations.json --glossary /app/work/glossary.txt
```

`run_case.py` also accepts the translations/glossary from `/app/work` without
explicit flags.

## Outputs

| file | purpose |
| --- | --- |
| `result.json` | contract fields, status, uncertainty, artifacts |
| `translation.json` | full bilingual segment set |
| `anchors.json` | page / paragraph / character span and sentence split for every segment |
| `bilingual.md` / `bilingual.txt` | paragraph-aligned EN/ZH |
| `glossary.txt` | locked glossary |
| `validation_report.json` | coverage, retention rates, per-segment flags |
| `quality_report.json` | local quality index |
| `translation_report.md` | QA summary and flagged ids |
| `bilingual_report.docx` + `.pdf` + `report_preview-*.png` | editable report and real preview |

## Comparing baseline and Skill runs

`compare.py` turns two existing runs on the same case into a delta table:

```bash
python3 scripts/compare.py --base baseline/validation_report.json \
  --skill skill/validation_report.json --out comparison.json
```

It reports coverage, term consistency, number/citation/negation retention and
the delta. It does **not** invent a baseline; the official comparison is
generated by the platform. The controlled A/B protocol (fixed model, budget,
prompt skeleton, three repetitions) and the metric definitions are in
`reference/BASELINE.md`.

## Design decisions

- **Glossary before translation.** The target term is locked once and enforced
  on every occurrence; consistency is a checked invariant, not a prompt wish.
- **Ids are never renumbered.** Cross-page paragraphs become two ids; merging
  them would destroy locatability.
- **Anchors are re-checked, not asserted.** `validate.py` cuts the claimed span
  out of the page text again; `locate.py` does the same on demand for one
  segment or one sentence, so "this translation corresponds to that sentence"
  is a runnable check rather than a claim.
- **Preservation over fluency.** Numbers, units, formulas, citation markers and
  negation are checked mechanically; style is left to the translator.
- **Honest skips.** Reference lists and page numbers are skipped with reasons,
  not silently translated or dropped.
- **No invented metadata or translations.** Missing title/DOI/glossary/OCR
  become uncertainty entries, not plausible guesses.
- **Deterministic scripts.** No network, no model call and no stochastic step
  inside the scripts.

## Limits

- Translation quality is the model's responsibility; the scripts verify
  preservation and completeness, not literary merit.
- Column ordering relies on block boxes; overlapping, rotated or complex
  multi-column layouts may still need manual review.
- Raster formulas/tables have no text layer and are reported, not guessed.
- Reference lists are normally kept in the original format.
- The local quality index is a regression heuristic, not an official score.

## Layout

```
SKILL.md                    agent-facing workflow and rules
README.md                   this note
scripts/common.py           extraction, column order, term/number/citation helpers
scripts/extract.py          segments with ids and offsets
scripts/terms.py            candidate terminology
scripts/glossary.py         glossary locking
scripts/validate.py         coverage + retention checks
scripts/quality.py          local quality summary
scripts/export.py           bilingual JSON/MD/tab-separated text/DOCX/PDF/PNG + result.json
scripts/run_case.py         orchestration
scripts/compare.py          baseline vs skill delta
scripts/locate.py           re-cut a segment or sentence from the page text
scripts/selftest.py         regression tests
reference/                  prompt, schema, glossary, segmentation, QA, errors, BASELINE.md (A/B protocol)
examples/                   synthetic paper, glossary, translation, example output
```
