# Failure handling

| situation | detection | action |
| --- | --- | --- |
| no manuscript | `extract.py` status `failed` | report the missing path; do not invent a manuscript |
| unreadable DOCX/PDF | empty text or exception | report the file and conversion error |
| scanned reference list | no text layer; preview only | report `OCR_required`; do not transcribe from imagination |
| no separate library | `run_case.py` falls back to an embedded numbered list | parse `[n]` lines; mark metadata incomplete |
| BibTeX syntax error | `bib.py` yields zero records | report the file; try RIS/JSON; do not hand-write records |
| duplicate keys | `by_key` collision | first key wins; report a warning |
| DOI invalid | `doi_invalid` | keep the record, flag it; do not “fix” the DOI |
| year missing | `metadata_missing` | leave empty; no guessed year |
| marker out of range | `unresolved_citations` | keep the raw marker; do not delete it |
| ambiguous author-year | `ambiguous_citations` | list candidates; ask for a citation key or DOI |
| wrong merge | `dedupe_report.txt` | split the source records; re-run |
| numbering gap | `numbering_not_continuous` | inspect `renumber.json`; do not patch the output text |
| unsupported file type | platform precheck | use `.md`, `.txt`, `.json`, `.py`; never `.tsv` |

## Status discipline

- `success`: all markers resolved, numbering continuous, metadata complete.
- `partial`: usable output, but at least one hard issue or metadata gap.
- `failed`: no usable manuscript or no paragraphs.

Never turn a missing DOI into a plausible one, a missing year into a guess, or an
uncited claim into a fabricated citation.
