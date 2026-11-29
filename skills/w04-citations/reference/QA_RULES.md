# QA rules

## Hard errors

| error | meaning |
| --- | --- |
| `unresolved_citations` | at least one marker has no record |
| `ambiguous_citations` | surname/year matches several records |
| `doi_invalid` | DOI does not match `10.\d{4,9}/...` |
| `year_out_of_range` | year outside 1800–2100 |
| `numbering_not_continuous` | assigned numbers are not exactly 1..N |

## Warnings

| warning | meaning |
| --- | --- |
| `metadata_missing` | title/authors/year/journal missing |
| `suspicious_record` | missing title or authors |
| `weak_claim_match` | sentence–title/abstract overlap < 0.08 |
| `metadata_completeness_low` | completeness < 0.95 |
| `uncited_records` | library records not cited (reported, not an error) |

## Rates

- `citation_resolution` = matched markers / all markers.
- `numbering_integrity` = 1.0 iff numbers are exactly 1..N.
- `metadata_completeness` = present required fields / required fields.
- `claim_support` = matched citations with lexical overlap ≥ 0.08 / matched.

`claim_support` is a **lexical review heuristic**, not a truth judgment. A low
score means “read this sentence and its source”, not “the citation is wrong”.

## Status

`success` requires: no hard errors, resolution ≥ 0.999, continuous numbering,
metadata completeness ≥ 0.95, and at least one matched citation.

Otherwise `partial`. The result still contains the manuscript and references, but
the limits are listed in `uncertainty`.

## Review workflow

1. Open `issues.txt`; fix hard errors first.
2. Check `dedupe_report.txt` for a wrong merge or a missed duplicate.
3. Check `citation_map.txt` for markers resolved to an unexpected record.
4. Read weak-claim sentences against the target title/abstract.
5. Re-run the whole pipeline; do not edit `library.json` or `result.json` by hand.
