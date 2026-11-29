---
name: nanopub-assertions
description: Turn a scientific paper into nanopublications: split the text into atomic, independently verifiable assertions, bind each to a minimal quoted evidence span with page and paragraph location, record source metadata and provenance, run mechanical quality checks, and export machine-readable JSON, RDF TriG, TSV and an editable evidence report. Use when a case supplies a paper PDF/text plus a task asking to extract, decompose, verify or structure claims with traceable evidence.
---

# nanopub-assertions

This Skill reads a paper and produces a **nanopublication set**: the smallest
publishable units of a claim, each with its assertion (subject–predicate–object),
the exact evidence span that supports it, where that span is in the paper, and
provenance/publication metadata. The output is machine-readable and can be
checked item by item back to the source.

It never invents a fact, a number, an author, a DOI or an evidence quote. If the
source does not state something, the assertion is marked `unverifiable` or the
gap is reported instead of being filled.

## Inputs

`/input/case.json` and `/input/task.md` are provided at runtime. The paper is a
PDF (normally with a text layer) or a `.txt`/`.md`/`.tex` file under `/input`.
Case keys are only hints; read the actual files.

Run the pipeline under `/app/work`; write final artifacts to `/app/output`.

## Step 1 — extract the source (always first)

```bash
python3 scripts/extract.py --case /input/case.json --out /app/output
python3 scripts/seed.py --extraction /app/output/extraction --out /app/output
```

`/app/output/extraction/` now contains:

- `pages.json` — one record per page with `page`, `text`;
- `paragraphs.json` — `page`, `paragraph`, `start_char`, `end_char`, `text`;
- `sentences.json` — `page`, `paragraph`, `sentence_index`, offsets, `text`;
- `paper_text.md` — the full text for reading;
- `metadata.json` — paper metadata from case.json only (`null`/empty if unknown);
- `candidates.md`, `candidates.json` — sentence-level starting points.

If `extraction.json → text_layer` is `false`, the PDF has little or no text
layer. Read the rendered pages in `extraction/pages/*.png` if available; state
`OCR_required` in `uncertainty` and do not guess the text.

## Step 2 — produce `assertions.json`

Read `paper_text.md` and `sentences.json`. Write a JSON list to
`/app/work/assertions.json` (create the directory first). Each item is exactly
this shape:

```json
{
  "id": "a1",
  "status": "accepted",
  "assertion": {
    "subject":  {"text": "Metformin", "type": "entity", "iri": null},
    "predicate": {"text": "reduced", "relation": "decreases", "iri": null},
    "object":   {"text": "HbA1c by 0.9%", "type": "value", "iri": null},
    "qualifiers": [
      {"predicate": "population", "object": "patients with type 2 diabetes"},
      {"predicate": "condition", "object": "over 24 weeks"}
    ],
    "polarity": "positive",
    "modality": "reported",
    "confidence": {"level": "high", "basis": "direct quote states the effect size and direction"}
  },
  "evidence": [
    {
      "span": "metformin reduced HbA1c by 0.9%",
      "page": 3,
      "paragraph": 2,
      "start_char": 140,
      "end_char": 175,
      "sentence_index": 4,
      "evidence_type": "direct",
      "sufficiency": "minimal_sufficient",
      "rationale": "the quoted clause states both the direction and the magnitude"
    }
  ],
  "provenance": {"method": "deepseek", "derived_from": ["p3.2.s4"]},
  "flags": []
}
```

Field rules:

- `id` — unique, stable (`a1`, `a2`, ...).
- `status` — `accepted` (evidence found), `needs_review` (uncertain), or
  `unverifiable` (source does not state it).
- `subject.text` / `object.text` — full noun phrases, never a bare pronoun
  (`it`, `this`, `they`). Resolve pronouns to the entity.
- `predicate.relation` — one label from `reference/relations.tsv`. Map the
  surface wording to the closest label; if none fits use `related_to` and add
  the flag `unmapped_relation`.
- `polarity` — `positive` or `negative`.
- `modality` — `asserted`, `reported`, `hypothesized`, `predicted`,
  `recommended`, or `unknown`.
- `confidence.basis` — why the evidence supports the assertion, in one clause.
- `evidence[].span` — **copy the exact wording from the source**. It must appear
  verbatim in `pages.json` (the validator checks this).
- `evidence[].page` / `paragraph` / `sentence_index` — the location from
  `sentences.json`/`paragraphs.json`; `start_char`/`end_char` are offsets within
  that page's text.

### Atomicity rules

- One assertion = one independently true/false claim.
- Split coordinated clauses that share a subject: "X increased A and decreased B"
  becomes two assertions.
- Keep a condition or population as a `qualifier`, not a separate vague claim.
- Numbers, percentages, p-values and effect directions must be copied exactly;
  do not round or paraphrase them.
- Do not put a whole abstract or paragraph into one `object`.

### Evidence binding rules

- Quote the **minimal sufficient** span that supports the assertion; prefer one
  clause over a whole sentence when the clause is enough.
- `evidence_type`: `direct` (the span states the claim), `inference` (the claim
  follows from more than one span — then list each span and set
  `sufficiency` to `sufficient` only when they jointly support it), or
  `context` (background).
- If no span supports the assertion, set `status: unverifiable` and leave
  `evidence: []`; never invent a quote.
- Do not change a "may/could/suggests" statement into a definitive `asserted`
  claim; keep the hedge and set `modality` accordingly.

## Step 3 — validate and quality-check

```bash
python3 scripts/validate.py --assertions /app/work/assertions.json \
  --extraction /app/output/extraction --out /app/output
python3 scripts/quality.py --assertions /app/work/assertions.json \
  --metadata /app/output/extraction/metadata.json --out /app/output
```

`validate.py` checks the schema, uniqueness, and that every evidence span is
verbatim present in the extracted text. Read `validation_report.json`; fix every
`errors` item and re-run. `warnings` are review prompts, not failures.

## Step 4 — export and finalise

```bash
python3 scripts/run_case.py --case /input/case.json --task /input/task.md \
  --out /app/output --assertions /app/work/assertions.json
```

This writes to `/app/output`:

| file | content |
| --- | --- |
| `result.json` | case id, status, paper, assertions, evidence, quality, uncertainty, contract fields |
| `nanopublications.json` | full structured nanopublication set |
| `nanopublications.trig` | RDF TriG: assertion/provenance/pubinfo/head named graphs |
| `assertions.tsv` | flat table for reuse |
| `evidence_report.md` | human-readable evidence report |
| `evidence_report.docx` | editable Office report (when python-docx present) |
| `report_preview-*.png` | rendered preview of the report |
| `validation_report.json`, `quality_report.json` | checks |

## Budget and failure handling

- **Save early.** Write `/app/work/assertions.json` after the first 10–15
  assertions, then extend it. If time is running out, finalise what exists; a
  partial set with honest status beats nothing.
- Work in batches of one page or one section per model turn; do not regenerate
  the whole paper.
- If the paper is a scanned image with no text layer, report `OCR_required` and
  produce what you can from the rendered pages; do not fabricate text.
- If a claim is ambiguous or two sources conflict, mark `needs_review` and put
  the reason in `flags` and `uncertainty`.
- If metadata (title/authors/year/DOI) is missing, leave it empty and record it
  in `uncertainty`; never guess a DOI or author list.

## Status

- `success` — extraction has a text layer, at least one `accepted` assertion,
  and zero validation errors.
- `partial` — some assertions exist but there are validation errors, quality
  flags, or a missing text layer.
- `failed` — no paper found, no assertions, or export failed.

## Minimal example

```bash
python3 scripts/run_case.py --case examples/case.json --out /tmp/np_example
cat /tmp/np_example/result.json
```

The example is synthetic and is marked as such; it is not an official case.

## Dependencies

Python 3.9+ standard library; `pdftotext`, `pdfinfo`, `pdftoppm` for PDFs;
optional `python-docx` and LibreOffice for the DOCX report and preview. No
network or model call is made by the scripts themselves.

## Limits

- Assertion decomposition itself is done by the calling model following the
  rules above; the scripts enforce structure and evidence, not semantic truth.
- External entity IRIs (gene IDs, ontology terms) are filled only when the paper
  or case supplies them; otherwise local IRIs are used and never invented.
- A scanned PDF without a text layer cannot be reliably verified by the scripts;
  it is reported as `partial` with `OCR_required`.
