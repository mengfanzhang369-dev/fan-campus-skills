# Failure handling

| situation | detection | action |
| --- | --- | --- |
| no PDF/text found | `extract.py` status `failed`, reason `no PDF/text material found` | report the missing path; do not invent a paper |
| scanned PDF, no text layer | `extraction.json.text_layer=false`, `total_nonblank_chars` very low | render page previews, report `OCR_required`; only translate OCR output if an OCR tool is available |
| encrypted/corrupt PDF | `pdfinfo`/`pdftotext` error, zero pages | report the real error and the file path |
| empty page or page number only | segment text length < 3 or pure digits | mark `skipped` with reason `page_number`/`blank` |
| two-column text interleaved | `column_aware=false` and paragraph order looks wrong | report the limitation; try `pdftotext -raw` manually or re-order with page previews |
| formula/table is an image | no text in that region; preview shows content | report in `uncertainty`; do not invent formula text |
| reference list | section starts with `References` | skip entries with reason; keep original format |
| mixed languages | source segment already contains target-language text | translate only the source-language spans; note the mixture |
| glossary conflict | `glossary.py` error `conflicting_target` | resolve to one target before translating |
| no glossary supplied | `glossary.json.status=missing` | translate, but result is `partial` and `uncertainty` says terminology was not enforced |
| translation missing a segment | `missing_segment` | add the segment; do not renumber |
| model output truncated | fewer ids than requested | retry the chunk with fewer segments |
| token/request budget exhausted | partial `translations.json` | save what exists; `run_case.py` reports `partial` and the untranslated ids |

## Status discipline

- `success`: complete and mechanically verified.
- `partial`: usable but incomplete; list every skipped/untranslated id.
- `failed`: no usable source or no output.

Never convert a missing value into a plausible number, a missing citation into a
new one, or an unreadable formula into a paraphrase.
