# Assertion and nanopublication field dictionary

Version: `1.0`. `validate.py` enforces the same definitions, so the description
here and the checker cannot drift silently.

## Top-level assertion object

| field | required | type | meaning |
| --- | --- | --- | --- |
| `id` | yes | string | unique stable id such as `a1` |
| `status` | yes | `accepted` \| `needs_review` \| `unverifiable` | whether evidence was found |
| `assertion` | yes | object | the claim itself |
| `evidence` | yes for `accepted` | array | zero or more evidence spans |
| `provenance` | no | object | how and when it was derived |
| `publication_info` | no | object | who published the nanopublication and its license |
| `flags` | no | array of strings | review prompts |

## `assertion`

| field | required | type | notes |
| --- | --- | --- | --- |
| `subject` | yes | entity object | full noun phrase; no bare pronoun |
| `predicate` | yes | predicate object | relation label + surface wording |
| `object` | yes | entity or literal object | the claim's target |
| `qualifiers` | no | array of `{predicate, object}` | conditions, population, comparator, units |
| `polarity` | yes | `positive` \| `negative` | default `positive` |
| `modality` | yes | `asserted` \| `reported` \| `hypothesized` \| `predicted` \| `recommended` \| `unknown` | default `asserted` |
| `confidence` | yes | object | `{level, basis}` |

### entity / literal object

| field | type | notes |
| --- | --- | --- |
| `text` | string | required, non-empty |
| `type` | `entity` \| `class` \| `metric` \| `method` \| `value` \| `literal` \| `claim` | used to decide literal vs IRI in RDF |
| `iri` | string or null | fill only when the source supplies an identifier |

`type` values `value`, `literal`, `metric`, `number`, `measurement`, `claim` are
serialised as RDF literals; `entity`, `class`, `method` become local IRIs unless
`iri` is provided.

### predicate object

| field | type | notes |
| --- | --- | --- |
| `text` | string | the surface wording, e.g. `"reduced"` |
| `relation` | string | label from `relations.tsv`, or `related_to` if unmapped |
| `iri` | string or null | generated from the relation label if absent |

### confidence

| field | type | notes |
| --- | --- | --- |
| `level` | `high` \| `medium` \| `low` \| `unknown` | |
| `basis` | string | one clause stating why the evidence supports the claim |

## `evidence`

| field | required | type | notes |
| --- | --- | --- | --- |
| `span` | yes | string | exact wording from the source |
| `page` | yes | integer | 1-based page |
| `paragraph` | no | integer | paragraph index on the page |
| `start_char` / `end_char` | no | integer | offsets within the page text |
| `sentence_index` | no | integer | sentence index in the paragraph |
| `evidence_type` | no | `direct` \| `inference` \| `context` | |
| `sufficiency` | no | `minimal_sufficient` \| `sufficient` \| `partial` \| `insufficient` | |
| `rationale` | no | string | why this span supports the assertion |

The validator adds `evidence_verified` (`true`/`false`) and `match`
(`exact_page` / `fuzzy_paragraph` / `exact_document` / `none`).

## `provenance`

| field | type | notes |
| --- | --- | --- |
| `method` | string | extraction method |
| `derived_from` | array | source sentence ids such as `p3.2.s4` |
| `created_at` | string | ISO-8601 |

## `publication_info`

| field | type | notes |
| --- | --- | --- |
| `creator` | string | agent/skill identity |
| `license` | string | license IRI |
| `version` | string | publication version |
| `published` | string | date |
