# Deduplication criteria

Duplicate records are clustered with union-find. Every cluster records the
reason and the original keys so a reviewer can reverse the decision.

## Criteria, strongest first

1. **Exact DOI** (`doi_exact`)
   - Normalize: lowercase, strip `https://doi.org/`, `doi:`, trailing punctuation.
   - Equal non-empty DOI → same work.

2. **Title + year exact** (`title_year_exact`)
   - Normalize title: lowercase, remove punctuation, collapse whitespace.
   - Equal title and equal year → same work.

3. **Title similarity + author + year** (`title_author_year`)
   - Title similarity ≥ 0.90 (SequenceMatcher on normalized titles).
   - Same first-author surname.
   - Year difference ≤ 2.

4. **Preprint vs published** (`preprint_published`)
   - Similarity ≥ 0.85 and same first-author surname.
   - At least one record has type `preprint` (or a `note` containing “preprint”).

## What not to merge

- Same author and year but different titles, unless similarity ≥ 0.90.
- Chinese and English titles that are translations of each other, without a DOI
  or another identifier.
- Conference and journal versions with different results, unless the title and
  authors match and the task treats them as one work. Report a `possible_duplicate`
  instead of merging.
- Very short titles (“Editorial”, “Reply”) with high string similarity.

## Merge output

The canonical record is the one with the most filled fields; ties go to the
earliest original index. Missing fields are filled from the other members.
`merged_years` keeps all years so an author-year marker `(Lee, 2018)` can still
resolve to a record whose canonical year is 2019.

## Review

Open `dedupe_report.txt`:

```
- r001: ['doi_exact'] | smith2020, smith2020dup | Metformin and ...
```

If a merge is wrong, split the records in the source library; do not edit the
canonical JSON by hand, because the next run will regenerate it.
