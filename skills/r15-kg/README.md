# literature-knowledge-graph

Build a **queryable, evidence-backed knowledge graph** from scientific papers.
Every node and edge carries four evidence fields — `source_id`,
`paragraph_id`, a verbatim `quote`, and `evidence_strength` — so a reviewer can
walk any claim back to the exact paragraph of the exact paper.

The Skill targets the four failure modes named in the task: entities that are
not in the paper (hallucinated concepts), relations whose type/direction is
wrong, aliases over- or under-merged across papers, and graphs that cannot be
traced back to the source text.

## What it produces

| file | content |
| --- | --- |
| `graph.json` | papers + entities + relations + merges + conflicts + queries |
| `result.json` | the same, plus `counts`, `uncertainty`, `change_log`, and every field named in `output_contract` |

The output is **flat JSON** (lists of nodes and edges, not nested triples), so a
downstream program can load it and run a query without hand-cleaning.

## Schema

The field dictionary is in `reference/SCHEMA.md`. Entity types are
`researcher`, `material`, `method`, `task`, `metric`, `conclusion`. Relation
types include `uses`, `compares`, `outperforms`, `supports`, `contradicts`,
`treats`, `increases`, `decreases`, `associated_with`, `related_to`.

## Evidence anchors

The four evidence fields are mandatory on every substantive node and edge:

```json
{"source_id": "paper-a", "paragraph_id": "p1_sec4_par1",
 "quote": "Metformin reduced HbA1c by 0.9 percentage points", "evidence_strength": "direct"}
```

- `source_id` is **per paper**. Two papers each use their own; the primary
  paper's metadata must never be copied onto the secondary paper.
- `paragraph_id` is a JATS paragraph id. When the material has no PDF page
  numbers, do not invent a page number.
- `quote` is verbatim. A paraphrase is not evidence.

## Alignment and conflicts

Cross-paper alignment is the highest-risk step. `reference/ALIGNMENT.md` gives
the decision rules: when to merge, when to keep separate, and what to record in
`merges[]` versus `conflicts[]`. The core rule is that a shared generic term
does **not** mean the two papers used the same physical sample, model instance,
dataset or experimental condition.

## Example

`examples/` contains a synthetic two-paper case (`case.json`, `paper-a.txt`,
`paper-b.txt`) and the corresponding `example_output/result.json`. It is a
**synthetic illustration**, not a contest answer.

## Limits

- Extraction quality is the model's responsibility; this Skill specifies the
  schema and the evidence rules, not a parser.
- Raster formulas/tables have no text layer and are reported, not guessed.
- The example outputs are synthetic regression fixtures, not scores.

## Layout

```
SKILL.md                   agent-facing workflow and rules
README.md                  this note
reference/SCHEMA.md        field dictionary (every key, type, allowed value)
reference/ALIGNMENT.md     merge / keep-separate / conflict decision rules
examples/                  synthetic two-paper case and example output
```
