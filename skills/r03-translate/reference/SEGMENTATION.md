# Segmentation and alignment

## Ids

`p{page}.b{block}.{paragraph}`

- `page`: 1-based PDF page.
- `block`: reading-order block on that page.
- `paragraph`: sub-paragraph when a block contains a blank-line break.

The id is the alignment key. Do not renumber after extraction; a translation
entry with a missing, duplicate or unknown id is a hard error.

## Reading order

`pdftotext -bbox-layout` supplies block bounding boxes. `common.order_blocks`
then:

1. keeps full-width top blocks as headers;
2. splits the body into left/right columns when at least two narrow blocks sit
   in the right half;
3. emits left column then right column, using full-width mid-page blocks as
   separators;
4. keeps bottom blocks (page numbers, footers) last.

If `-bbox-layout` is unavailable, the extractor falls back to `pdftotext -layout`
and blank-line paragraphs; `column_aware` is then `false`.

## Cross-page paragraphs

A paragraph split by a page break becomes two ids, one per page. This is
intentional: each id can be located exactly. The translation should keep both
ids and may add a note “续上页”. Never merge them into one id, because the
reviewer could no longer locate the first half.

## Non-prose segments

Mark as `skipped` with a concrete reason:

- reference list entries (keep bibliographic format);
- page numbers, running headers, footers;
- publisher metadata, copyright lines;
- blank or purely numeric blocks.

Do not skip a prose paragraph because it is difficult. Translate it and put the
uncertainty in `notes`.

## Tables and figures

`pdftotext` returns figure/table captions as text when they are text-based. Keep
the caption id and translate the caption. A raster figure has no text layer and
cannot be translated; report it in `uncertainty` instead of inventing labels.

## Quality checks on segmentation

- `coverage` = translated / (segments - skipped); success requires 1.0.
- A large drop in segment count versus the previous run suggests an extraction
  change; re-run and compare ids.
- `length_ratio_outlier` often means a clause was dropped, not that the
  translation is concise.
