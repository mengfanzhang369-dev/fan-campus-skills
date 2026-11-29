# Quality-assurance rules

These rules keep the output honest, editable and verifiable. They are enforced
where scripts can check them and stated as guidance where the model must judge.

## Never fabricate

- Do not invent content, numbers, formulas, citations or bibliographic entries.
- Do not claim a compile succeeded without a PDF.
- Do not report an official score, whiteboard result or benchmark the platform
  did not produce.
- Do not replace a missing font/package with a fake file; report the dependency.

## Source fidelity

- `\label`/`\cite` keys are the source's identifiers; change them only when they
  are the error.
- Formula symbols, subscripts/superscripts, table values and column alignment
  must match the original intent.
- A fix must preserve the manuscript's claims; it changes syntax, not facts.

## Verifiability

- `changes.txt` is a unified diff, so a reviewer sees exactly what changed.
- `sources.json` maps citations/references/labels to the project files and
  checksums, so each element can be traced.
- `build_info.json` records the commands, so the compile can be replayed.

## Honest partials

- `status: partial` when the PDF or diagnostics exist but errors or undefined
  items remain.
- `uncertainty` lists every remaining error, undefined reference/citation,
  warning and missing resource.
- When a scan-based figure or raster PDF is involved, state `OCR_required`
  rather than transcribing it.

## Pre-submission checklist

1. `python3 scripts/selftest.py` → all checks pass.
2. The Skill bundle contains only `.md`/`.txt`/`.json`/`.py`; no `.tex`, `.log`,
   `.pdf`, `.png`, `.tsv`, `.jsonl` or other unsupported resource.
3. `result.json` includes `case_id`, status, sources, changes and uncertainty.
4. The editable `.tex`, PDF and at least one preview exist for a successful run.
5. The reproducibility record lists engine, rounds, commands and checksums.
