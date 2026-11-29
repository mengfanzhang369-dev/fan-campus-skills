# Output schema and contract

`result.json` is the machine-readable summary every case must return. Fields are
filled from the computed pipeline; nothing is copied from a prepared answer.

| field | type | meaning |
| --- | --- | --- |
| `case_id` | string | input case identifier from `case.json` |
| `status` | string | `success` / `partial` / `failed` |
| `schema_version` | string | `1.0` |
| `paper` | object | title, authors, year, doi, venue from case metadata |
| `main_tex` | string | editable repaired source filename |
| `compiled_pdf` | string | compiled PDF filename, or absent if none |
| `previews` | list | rendered preview PNG filenames |
| `build` | object | engine, commands, rounds, pdf_exists, pages |
| `errors` | list | parsed compile errors (message/file/line/category) |
| `warnings` | list | structure warnings (title/author/overfull) |
| `changes` | list | unified diff lines original → repaired source |
| `sources` | object | citations, references, labels, bibliography, file checksums |
| `uncertainty` | list | remaining errors, undefined items, warnings, missing resources |
| `artifacts` | object | produced files and their names |
| `output_contract` | object | `declared`, `filled`, `unmapped` contract keys |

`output_contract` is filled from `case.json.output_contract` using an alias map:
`case_id`, `tex`/`源码`, `pdf`/`编译产物`, `build`/`编译记录`, `errors`/`诊断`,
`changes`/`修改差异`, `sources`/`来源映射`, `status`, `uncertainty`, `artifacts`.

## Inspection schema

`inspect.json` records the project the build will consume:

- `main`, `project`, `documentclass`, `packages`, `bibliography`,
  `bibliographystyle`, `inputs`, `graphics`, `citations`, `references`, `labels`
- flags: `has_document_begin`, `has_document_end`, `has_title`, `has_author`
- `missing`: `cite_keys`, `refs`, `inputs`, `graphics`, `bibliography`,
  `documentclass_cls`, `duplicate_labels`
- `files`: relative path → `{bytes, sha256}`

## Validation rates

`validate_report.json.rates` is a diagnostic, not an official score:

- `compile_success` — PDF exists and zero compile errors
- `reference_integrity` — no undefined `\ref` targets
- `citation_integrity` — no undefined `\cite` keys and all keys present in `.bib`
- `structure_completeness` — `\documentclass`, `\begin{document}`,
  `\end{document}` present

These values are used internally; the platform's whiteboard comparison is the
only source of contest scores.
