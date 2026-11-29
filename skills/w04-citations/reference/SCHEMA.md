# Field dictionary v1.0

## `library.json`

| field | meaning |
| --- | --- |
| `records[]` | canonical records |
| `records[].id` | canonical id `r001` |
| `records[].orig_indices` | original 1-based indices merged into this record |
| `records[].merged_from` | original keys / ids |
| `records[].merge_reason` | `doi_exact`, `title_year_exact`, `title_author_year`, `preprint_published` |
| `records[].key` | BibTeX key or source key |
| `records[].type` | journal, conference, book, chapter, thesis, report, web, preprint, other |
| `records[].title` | title |
| `records[].authors` | list of `{family, given, raw}` |
| `records[].year` | integer year |
| `records[].journal` | journal/booktitle |
| `records[].volume`,`issue`,`pages`,`doi` | bibliographic fields |
| `index_map` | old record number (string) → canonical id |
| `clusters` | duplicate clusters with members and reasons |
| `input_count`,`canonical_count`,`duplicate_count` | counts |

## `extraction/manuscript.json`

| field | meaning |
| --- | --- |
| `id` | paragraph id `m001` |
| `section` | current heading |
| `text` | paragraph text |
| `is_heading` | heading flag |
| `citation_ids` | markers in this paragraph |

## `extraction/citations.json`

| field | meaning |
| --- | --- |
| `id` | `c001.1` |
| `paragraph_id` | owning paragraph |
| `sentence` | sentence containing the marker |
| `raw` | original marker |
| `kind` | `numeric`, `latex`, `author_year` |
| `numbers` | parsed numeric list |
| `keys` | LaTeX cite keys |
| `author_year` | list of `{author, year}` |
| `start`,`end` | offsets inside the paragraph |

## `match.json`

| field | meaning |
| --- | --- |
| `citation_count` | markers |
| `matched` | markers with at least one resolved target and no ambiguity |
| `missing_count`,`ambiguous_count`,`uncited_count` | counts |
| `records[]` | per marker: `targets`, `status`, `unresolved`, `ambiguous`, `evidence` |
| `missing[]`,`ambiguous[]`,`uncited[]` | detail lists |

## `renumber.json`

| field | meaning |
| --- | --- |
| `style` | numeric or author_year |
| `assigned` | number of canonical records cited |
| `max_number` | highest assigned number |
| `continuous` | numbers are exactly 1..N |
| `order` | canonical ids in reference-list order |
| `old_to_new` | old library number → new number |
| `unresolved` | markers left unchanged |
| `records[]` | `{id, number, title}` |

## `validation_report.json`

| field | meaning |
| --- | --- |
| `status` | success or partial |
| `rates.citation_resolution` | matched / markers |
| `rates.numbering_integrity` | 1.0 if continuous |
| `rates.metadata_completeness` | required fields present / required |
| `rates.claim_support` | citations with lexical overlap ≥ 0.08 / matched |
| `errors`,`warnings` | hard errors and review prompts |

## `result.json`

| field | meaning |
| --- | --- |
| `case_id`,`status` | identifiers |
| `manuscript` | renumbered text with references |
| `citations` | marker map |
| `references` | canonical records with GB/T/APA/BibTeX/RIS |
| `numbering` | full renumber report |
| `duplicates` | duplicate clusters |
| `quality` | summary + validation report |
| `evidence` | sentence and targets per citation |
| `uncertainty` | unresolved items |
| `artifacts` | generated files |
| `output_contract` | declared, filled, unmapped |
