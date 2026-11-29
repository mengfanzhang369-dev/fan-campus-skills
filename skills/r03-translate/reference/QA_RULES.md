# QA rules and flags

## Hard errors

| error | meaning |
| --- | --- |
| `missing_segment` | an extracted id has no translation entry |
| `duplicate_segment` | the same id appears twice |
| `unknown_segment` | translation id is not in the extraction |
| `target_empty` | translated entry has no target |
| `source_changed` | the translation entry rewrote the source text |
| `segment_id_empty` | entry has no id |

Hard errors block `status: success`.

## Retention checks

| flag | check | success threshold |
| --- | --- | --- |
| `term_missing` | locked target absent from target paragraph | 100% of glossary hits |
| `number_missing` | a source number is absent after comma/space normalization | 100% |
| `percent_missing` | source `%` has no `%`/百分之 in target | 100% |
| `unit_missing` | a source unit has no Chinese/Latin equivalent | 100% |
| `citation_missing:bracket` | `[n]` not preserved | 100% |
| `citation_missing:figure` | figure number or 图/Fig lost | 100% |
| `citation_missing:table` | table number or 表/Table lost | 100% |
| `citation_missing:equation` | equation number or 式/Eq lost | 100% |
| `citation_missing:cite` | `\cite{}` lost | 100% |
| `citation_missing:doi` | DOI lost | 100% |
| `formula_missing` | `$...$` or equation environment lost | 100% |
| `negation_missing` | source negation has no 不/未/无/没有/并非 | 100% |
| `hedge_strengthened` | `may/might/suggest` became 证明/证实 | review |
| `untranslated` | target equals a multi-word source | review |
| `length_ratio_outlier` | target/source character ratio < 0.15 or > 2.5 | review |
| `skip_without_reason` | skipped segment has no reason | review |

## Status

`validation_report.status = success` only when:

- zero hard errors;
- coverage = 1.0 (skipped non-prose excluded);
- term consistency, number retention, citation retention and negation
  retention are all 1.0.

Otherwise `partial`. Flags do not automatically make the result wrong, but they
must be reviewed or explained in `notes`.

## Local quality index

`quality.py` weights coverage 25, term consistency 25, number retention 20,
citation retention 15, negation retention 10, glossary presence 5. It is a
regression heuristic for this project, **not** an official contest score.

## Review workflow

1. Read `flag_counts`; fix the most frequent flag first.
2. Open `bilingual.md` at the flagged id and compare EN/ZH.
3. Fix the translation, not the source and not the report.
4. Re-run validation on the whole document, not only the edited segment.
5. Record residual uncertainty in `notes` and `result.uncertainty`.
