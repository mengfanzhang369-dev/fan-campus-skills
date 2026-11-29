# Quality checks

`validate.py` reports hard errors (a span that does not exist, an empty subject,
a duplicate id). `quality.py` reports **review prompts**, not errors: a flag asks
the author to re-check, it does not delete an assertion.

## Hard errors (validate.py)

| error | trigger |
| --- | --- |
| `missing_id` / `duplicate_id` | id absent or repeated |
| `invalid_status` | status outside the allowed set |
| `subject_text_empty` / `predicate_text_empty` / `object_text_empty` | required text missing |
| `invalid_polarity` / `invalid_modality` / `invalid_confidence` | enum violation |
| `accepted_assertion_has_no_evidence` | accepted but evidence list empty |
| `evidence_span_not_in_source` | span not found verbatim (exact or ≥0.88 fuzzy) in the page/document |

## Review prompts (quality.py)

| flag | meaning |
| --- | --- |
| `overbroad_object` | object text longer than 320 characters |
| `possibly_compound_object` | object contains more than two " and " joins |
| `weak_evidence_overlap` | content-word overlap between assertion and evidence < 0.18 |
| `polarity_conflict_with_evidence` | assertion positive but evidence has negation markers |
| `modality_conflict_with_evidence` | assertion asserted but evidence has hedge markers |
| `unmapped_relation` | predicate not matched by the controlled vocabulary |
| `duplicate_assertion` | same subject + relation + object appears more than once |
| `pronoun_subject` | subject is a bare pronoun |
| `subject_equals_object` | subject and object texts are identical |

## Source metadata prompts

`quality.py` also notes when `title`, `authors`, `year` or `DOI` are missing
from `case.json`. These are recorded, never filled with guessed values.

## How to act on a flag

1. Fix a `polarity_conflict` or `modality_conflict` by correcting the assertion
   or changing the evidence span.
2. Split an `overbroad_object` or `possibly_compound_object`.
3. Re-read the source when `weak_evidence_overlap` fires; choose a span that
   contains the claim's key terms.
4. Keep `duplicate_assertion` only if the same claim is genuinely repeated; then
   add a distinct qualifier or merge the entries.

## Reproducibility

The checks are deterministic functions of the extracted text and the assertion
fields. Re-running the pipeline on the same inputs gives the same flags.
