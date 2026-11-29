# Citation marker rules

## Numeric

Recognized: `[1]`, `[2,3]`, `[1,3-5]`, `[1–5]`.

- Numbers refer to the **original library order** (`orig_index`), not to the
  canonical order.
- A duplicate export (record 4 = record 1) still resolves through `index_map`.
- After renumbering, `[1]` and `[4]` both become the same new number if they
  resolve to the same canonical record.
- A number outside 1..N is `missing`; it is not silently dropped.

## LaTeX

Recognized: `\cite{key}`, `\citep{key}`, `\citet{key}`, `\parencite{key}`,
`\textcite{key}`; multiple keys split on commas.

- Match the BibTeX key or any merged member key.
- Under numeric style, the marker is replaced by `[n]`.
- Under author-year style, the marker is left as-is.

## Author-year

Recognized: `(Smith, 2020)`, `(Smith et al., 2020)`, `(Doe, 2019; Roe, 2021)`.

- Match first-author surname and year; `merged_years` is considered.
- If several records share surname/year, sentence–title overlap may disambiguate;
  otherwise the marker is `ambiguous`.
- No renumbering; the reference list is sorted by first author/year.

## Uncited claims

The Skill can report sentences with no marker and library records with no
citation, but it does **not** invent a citation for an uncited claim. Citation
insertion is a writing decision and must be made by the model or author using a
real record.

## Mixed styles

A manuscript may mix numeric and author-year markers. The extractor keeps both;
the renumbering style must be chosen explicitly. Mixed markers are reported as a
style warning rather than rewritten silently.
