# Glossary format and locking rules

## File

`glossary.txt`, UTF-8, tab-separated, header required:

```tsv
source	target	category	note
metformin	二甲双胍	drug	干预药物
HbA1c	HbA1c	biomarker	缩写保留原文
```

Aliases accepted by `glossary.py`: `term` for `source`, `suggested_target` for
`target`, `src`/`translation`. Do not mix schemas in one file.

## Selection

Prioritise terms that change the meaning of a result:

1. interventions and comparators;
2. outcomes and endpoints;
3. diseases and populations;
4. methods and study designs;
5. statistical terms and abbreviations;
6. figure/table labels that recur.

Aim for 15–40 entries for a full paper. A short abstract may need 5–10. Do not
put ordinary words, verbs or sentence fragments in the glossary.

## Locking

- One source → one target. `metformin` cannot be 二甲双胍 in the abstract and
  甲福明 in the results.
- Lock before the first translation. If a term must change, change the glossary
  and re-run validation over the whole document.
- Keep standard Latin abbreviations (`HbA1c`, `MACE`, `HR`, `CI`) in Latin when
  the target field uses them; give the Chinese full form on first occurrence.
- For a Chinese target, do not add spaces inside the term; matching is
  substring-based.
- Do not use regular expressions or alternation (`A|B`) in the target.

## Matching

`common.find_terms` matches a source term case-insensitively, with flexible
whitespace and word boundaries. `HbA1c` does not match `HbA1c2`; `type 2
diabetes` matches `Type  2 Diabetes`.

For each hit, `validate.py` checks whether the locked target appears in the
target paragraph. Missing targets produce `term_missing`. The rate is reported
as `term_consistency`.

## Maintenance

- Keep the glossary next to the translation (`glossary.txt`).
- Add a `note` for ambiguous choices, e.g. “MACE 首次出现括注原文”.
- Reuse a domain glossary across papers by copying the tab-separated file and adding new
  entries; run `glossary.py` to catch conflicts.
- Unused entries are allowed; they are visible in `glossary.json` and can be
  pruned after the run.
