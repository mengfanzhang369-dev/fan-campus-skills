# nanopub-assertions

Turn a scientific paper into **nanopublications**: atomic, independently
verifiable claims, each bound to a minimal quoted evidence span with page and
paragraph location, plus source metadata and provenance, exported as
machine-readable JSON, RDF TriG, TSV and an editable evidence report.

This addresses the four requirements of the task: split finely (`拆得细`), match
evidence to each claim (`对得上`), keep the full chain traceable (`追得回`), and
emit a parseable structure (`读得懂`).

## Pipeline

```
extract ──► seed candidates ──► model refines assertions.json
        ──► validate evidence against source
        ──► quality-check ──► export JSON/TriG/TSV/MD/DOCX ──► result.json
```

- `extract.py` reads the PDF/text and records every page, paragraph, sentence and
  character offset. It renders pages to PNG only when the text layer is absent.
- `seed.py` lists every sentence as a candidate, so the model refines rather
  than starts from nothing.
- The calling model writes `assertions.json` (one claim per object, exact
  numbers, resolved subjects, controlled relation labels).
- `validate.py` checks that every evidence span is **verbatim present** in the
  source text; a fabricated quote fails the build.
- `quality.py` adds reproducible review flags (overbroad, weak overlap,
  polarity/modality conflict, duplicates, unmapped relation, pronoun subject).
- `export.py` writes JSON, standard TriG (assertion/provenance/pubinfo/head
  graphs), TSV, a Markdown report, and an editable DOCX report with a rendered
  preview.

## Measured synthetic evidence

These are regression observations on the synthetic paper, not contest results.

| check | result |
| --- | --- |
| valid 20-assertion set | `status: success`, 20 assertions, 0 validation errors, 0 warnings |
| evidence verified | every accepted assertion's span found verbatim (`exact_page`) |
| fabricated evidence span | caught: 1 `evidence_span_not_in_source` error |
| no-model fallback | `partial`, sentence-level `needs_review`, 0 schema errors |
| outputs present | `nanopublications.json`, `.trig`, `assertions.tsv`, `evidence_report.md`, `evidence_report.docx`, preview PNG |

Run the regression test:

```bash
python3 scripts/selftest.py
```

## Quick start

```bash
# one-shot (uses /app/work/assertions.json when present, otherwise candidates)
python3 scripts/run_case.py --case /input/case.json --task /input/task.md --out /app/output

# the recommended model workflow, step by step
python3 scripts/extract.py --case /input/case.json --out /app/output
python3 scripts/seed.py --extraction /app/output/extraction --out /app/output
# ... model writes /app/work/assertions.json ...
python3 scripts/run_case.py --case /input/case.json --out /app/output \
  --assertions /app/work/assertions.json
```

## Outputs

| file | purpose |
| --- | --- |
| `result.json` | structured case result with contract fields |
| `nanopublications.json` | full nanopublication set |
| `nanopublications.trig` | RDF TriG, four named graphs per assertion |
| `assertions.tsv` | flat reuse table |
| `evidence_report.md` | human-readable evidence report |
| `evidence_report.docx` + `report_preview-*.png` | editable report and preview |
| `validation_report.json`, `quality_report.json` | reproducible checks |

## Reuse

- `examples/sample_paper.txt` is a synthetic paper; `examples/assertions.json`
  is a **20-assertion** example against it; `examples/example_output/` is the
  actual pipeline output (text files only, marked `EXAMPLE ONLY`).
- `reference/relations.txt` is a controlled relation vocabulary; unknown
  predicates map to `related_to` and are flagged, never silently classified.
- `reference/schema.md` is the field dictionary enforced by `validate.py`.

## Design decisions

- **No invented metadata.** Title, authors, year and DOI come from `case.json`
  only; absent values stay empty and are reported.
- **No invented evidence.** A span must be a verbatim substring of the extracted
  text (exact or ≥0.88 fuzzy match). Otherwise the assertion is rejected.
- **Local IRIs by default.** External entity identifiers are used only when the
  source supplies them; otherwise local IRIs avoid asserting false identities.
- **Honest partial results.** Scanned PDFs without a text layer, unresolved
  references and unsupported claims are reported, not converted into facts.
- **Deterministic scripts.** No network, no model call and no stochastic step
  inside the scripts themselves.

## Limits

- Assertion decomposition is performed by the calling model following the rules
  in `SKILL.md` and `reference/`; the scripts enforce structure and evidence,
  not semantic truth.
- Table content is captured only to the extent `pdftotext -layout` extracts it;
  purely raster tables are marked for review rather than guessed.
- A scanned PDF without a text layer cannot be verified by the scripts and is
  reported as `partial` with `OCR_required`.

## Layout

```
SKILL.md                       agent-facing workflow and field rules
README.md                      this note
scripts/npcommon.py            text splitting, material discovery, relation vocab
scripts/extract.py             page/paragraph/sentence extraction
scripts/seed.py                sentence candidates
scripts/validate.py            schema + verbatim-evidence checks
scripts/quality.py             review flags
scripts/export.py              JSON/TriG/TSV/MD/DOCX/result
scripts/run_case.py            orchestration
scripts/selftest.py            regression tests
reference/                     schema, rules, vocab, RDF mapping
examples/                      synthetic paper, 20-assertion input, example output
```
