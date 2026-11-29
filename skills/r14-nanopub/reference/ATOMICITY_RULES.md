# Assertion atomicity rules

An assertion is a single claim that can be judged true or false on its own. The
goal is "拆得细": many small claims, not one paragraph-sized claim.

## One claim per assertion

Split a sentence when it makes more than one independent claim.

- **Coordinate results with one subject** → separate assertions, repeating the
  subject: "X increased A and decreased B" becomes
  1. X increased A;
  2. X decreased B.
- **Causal pairs** → keep as one assertion when the source states the cause and
  effect together, or split into two when each half is independently verifiable.
  Prefer one assertion: "X caused Y" rather than "X" and "Y" separately.
- **A list of results** ("the treatment changed A, B, and C") → one assertion
  per changed quantity.

## Keep conditions as qualifiers

Do not drop a condition that limits the claim. Put it in `qualifiers`.

- "In patients with type 2 diabetes, metformin reduced HbA1c" →
  - subject: metformin; predicate: reduced; object: HbA1c
  - qualifier: `{predicate: "population", object: "patients with type 2 diabetes"}`.
- Time windows, comparators, units, dosage, species and cell lines are
  qualifiers or part of the object, never deleted.

## Copy numbers exactly

- Percentages, p-values, sample sizes, effect sizes, dates and units must match
  the source character for character. Do not round `p = 0.003` to "significant",
  and do not turn "0.9%" into "about 1%".
- If a number is a range, keep the range.

## Resolve pronouns and ambiguous nouns

- Never use `it`, `this`, `these`, `he`, `she`, `they` as a subject.
- `subject.text` is the full noun phrase, e.g. "metformin-treated patients"
  rather than "they".

## Preserve polarity and modality

- A negative result stays `polarity: negative`.
- "may", "could", "suggests", "appears" stay hedged; set `modality` to
  `hypothesized` or `predicted`, not `asserted`.

## Anti-patterns to avoid

| wrong | why | fix |
| --- | --- | --- |
| one `object` = whole abstract | not independently checkable | split by sentence/clause |
| subject = "the study" for every claim | no entity traceability | name the actual subject |
| "treatment improved outcomes" | vague, no direction or magnitude | state the specific outcome and value |
| merging methods and results into one claim | mixed claim types | separate the method claim from the result claim |
