# Reference formatting

## GB/T 7714—2015

Pattern:

```
作者. 题名[类型标识]. 刊名, 年, 卷(期): 起止页. DOI: 10.xxxx/yyyy.
```

Examples:

```
Smith J, Doe A. Metformin and cardiovascular outcomes in type 2 diabetes[J].
Journal of Clinical Trials, 2020, 12(3): 145-152. DOI: 10.1000/a.
```

- Up to three authors; more → `等` for Chinese, `et al.` for English.
- Type labels: journal `[J]`, conference `[C]`, book `[M]`, chapter `[M]`,
  thesis `[D]`, report `[R]`, web `[EB/OL]`, preprint `[J/OL]`.
- Chinese records use Chinese punctuation; English records use Latin punctuation.
- Missing fields are visible placeholders (`[年份缺失]`, `[题名缺失]`), never
  fabricated.

## APA 7

Pattern:

```
Author, A. A., & Author, B. B. (Year). Title. Journal, volume(issue), pages. https://doi.org/...
```

Example:

```
Smith, J., & Doe, A. (2020). Metformin and cardiovascular outcomes in type 2
diabetes. Journal of Clinical Trials, 12(3), 145–152. https://doi.org/10.1000/a
```

- Initials separated by periods; `&` before the last author.
- Year in parentheses; `n.d.` if absent.
- Page ranges use an en dash.

## BibTeX / RIS

`references_bib.txt` and `references_ris.txt` contain the canonical cited
records. They are text exports, not a second source of truth; editing them does
not change the canonical JSON until re-imported.

## Author-year lists

When `renumber.json.style == author_year`, the GB/T list is unnumbered and sorted
by first author and year. APA is always unnumbered.

## Missing data

Do not invent volume, issue, pages or DOI. A missing field stays empty and is
reported in `validation_report.json` as `metadata_missing`. The formatted string
uses a visible placeholder so a reviewer can find it.
