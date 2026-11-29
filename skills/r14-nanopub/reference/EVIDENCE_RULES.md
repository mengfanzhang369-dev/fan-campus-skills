# Evidence binding rules

Every accepted assertion must point to the smallest source text that supports
it, and that text must be locatable by page and paragraph. This is the "对得上"
and "追得回" requirement.

## Choosing the span

1. Quote the **minimal sufficient** span. One clause is better than a whole
   sentence when the clause is enough.
2. The span must be copied **verbatim** from `pages.json`. Whitespace may be
   collapsed; wording may not change.
3. The span must contain the assertion's numbers and direction. If the object is
   "HbA1c by 0.9%", the span must include both "HbA1c" and "0.9%".
4. `page` and `paragraph` come from `paragraphs.json`/`sentences.json`; offsets
   are within the page text.

## Direct vs inference

- `direct`: the quoted span states the claim itself.
- `inference`: the claim follows from two or more spans, or from a span plus
  background the source gives elsewhere. List **every** span used, set
  `sufficiency` to `sufficient` only when they jointly support the claim, and
  write the reasoning in `rationale`.
- `context`: the span is background, not the claim's own support. A `context`
  span alone is not enough for an `accepted` assertion.

## When there is no supporting span

- Set `status: unverifiable` and `evidence: []`.
- Add a `flag` such as `not_reported`, `insufficient_evidence`, or
  `conflicting_sources`, and explain in `uncertainty`.
- Never invent a quote. The validator checks that every span is verbatim in the
  extracted text; a fabricated span fails the build.

## Negation and hedging

- If the source says "did not reduce", the assertion polarity is `negative`, and
  the evidence span must include the negation wording.
- If the source hedges ("may reduce"), keep `modality` hedged. Turning a hedge
  into an asserted fact is a factual error.

## Cross-chart and cross-table evidence

- If a number lives in a table or figure caption, the span is the caption or
  cell text as extracted by `pdftotext -layout`. Record the page/paragraph of
  the caption; do not copy a rendered pixel as "text".
- If the text layer does not contain the table content, mark it
  `OCR_required`/`needs_review` instead of guessing.
