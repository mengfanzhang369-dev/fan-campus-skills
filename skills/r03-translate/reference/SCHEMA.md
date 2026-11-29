# Field dictionary v1.0

## `extraction/segments.json`

| field | type | meaning |
| --- | --- | --- |
| `id` | string | stable id `p{page}.b{block}.{paragraph}` |
| `page` | int | 1-based PDF page |
| `block` | int | reading-order block on that page |
| `paragraph` | int | sub-paragraph inside a block |
| `column` | string | `left`, `right`, `full` or `unknown` |
| `x0,y0,x1,y1` | float | PDF coordinates; `0` when unavailable |
| `text` | string | normalized source paragraph |
| `start_char`,`end_char` | int | offset in reconstructed page text |

## `translations.json`

| field | required | meaning |
| --- | --- | --- |
| `case_id` | no | copied from the case when known |
| `source_lang`,`target_lang` | no | ISO-like language codes |
| `segments` | yes | list of translated or skipped segments |
| `segments[].id` | yes | must equal an extraction segment id |
| `segments[].target` | yes unless skipped | translation text |
| `segments[].source` | no | omit it; if present it must equal the extracted text |
| `segments[].notes` | no | translation basis, ambiguity, reviewer note |
| `segments[].status` | no | `translated` or `skipped` |
| `segments[].skip_reason` | yes when skipped | concrete reason |

## `glossary.json`

| field | meaning |
| --- | --- |
| `version` | glossary format version, `1.0` |
| `entry_count` | number of locked entries |
| `entries[].source` | source term |
| `entries[].target` | locked target term |
| `entries[].category` | free label: drug, outcome, design, statistics, ... |
| `entries[].note` | optional usage note |
| `errors`,`warnings` | validation output |
| `status` | `success` or `failed` |

## `validation_report.json`

| field | meaning |
| --- | --- |
| `segment_count` | extracted segments |
| `translated`,`skipped` | counts |
| `coverage` | translated / (segments - skipped) |
| `errors` | hard errors: missing/duplicate/unknown id, empty target, source changed |
| `warnings` | skip without reason and segment-level review flags |
| `flag_counts` | flag name → count |
| `rates.term_consistency` | glossary hits whose locked target is present / all hits |
| `rates.number_retention` | source numbers present in target / all source numbers |
| `rates.citation_retention` | preserved citation markers / all markers |
| `rates.negation_retention` | source negations preserved / all negations |
| `totals` | raw numerators and denominators |
| `segments[]` | per-segment status, flags, terms, counts, length ratio |
| `status` | `success` only if coverage and all retention rates are 1.0 and no hard errors |

## `result.json`

| field | meaning |
| --- | --- |
| `case_id` | case identifier |
| `status` | `success`, `partial` or `failed` |
| `paper` | title, authors, year, doi, venue, languages |
| `translation`,`bilingual`,`segments` | paragraph-aligned rows |
| `glossary` | locked entries used |
| `evidence` | segment id, page, paragraph, source span |
| `quality` | summary, local quality index, full quality report |
| `validation` | status, error/warning counts, rates |
| `uncertainty` | list of `{item, detail}` |
| `artifacts` | generated file names |
| `output_contract` | declared, filled, unmapped contract fields |

## Segment row

| field | meaning |
| --- | --- |
| `id` | alignment key |
| `page`,`paragraph` | location |
| `column` | source column |
| `source` | source paragraph |
| `target` | translation, empty if not translated |
| `status` | `translated`, `skipped` or `untranslated` |
| `flags` | validator review flags |
| `terms` | glossary hits: `{source,target,present}` |
| `notes` | translator note |
