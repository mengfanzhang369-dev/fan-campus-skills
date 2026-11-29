# Mapping to nanopublication RDF

A nanopublication is three named graphs (assertion, provenance, publication
info) plus a head graph that ties them together. This Skill emits standard TriG
with those four graphs.

## Graph structure

| graph | content |
| --- | --- |
| `npub:Assertion_<id>` | subject–predicate–object triple plus qualifier triples |
| `npub:Provenance_<id>` | `prov:wasDerivedFrom` links to each evidence entity; evidence entity carries `rdfs:label`, page, paragraph, type and sufficiency |
| `npub:Pubinfo_<id>` | creator, creation date, license and version |
| `npub:Head_<id>` | the nanopublication node with `np:hasAssertion`, `np:hasProvenance`, `np:hasPublicationInfo` |

## Namespaces

```turtle
@prefix np:   <http://www.nanopub.org/nschema#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix dct:  <http://purl.org/dc/terms/> .
@prefix pav:  <http://purl.org/pav/> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix npub: <http://purl.org/np/local/<case-slug>/> .
```

## IRI policy

- The **case slug** is derived from `case_id`; it is a local namespace, not a
  claim about any external identifier.
- **Subjects** and entity **objects** become local IRIs unless the source
  provides an external IRI (e.g. a DOI, gene id, or ontology term). Local IRIs
  are `http://purl.org/np/local/<case>/<assertion>/<s|o>/<slug>`.
- **Value objects** (`type` in `value`, `literal`, `metric`, `measurement`,
  `number`, `claim`) become RDF literals.
- **Predicates** use `http://purl.org/np/relation/<relation-label>`. This is a
  controlled local vocabulary, not an external ontology claim.

## From JSON to RDF

| JSON field | RDF |
| --- | --- |
| `assertion.subject` | subject IRI |
| `assertion.predicate.relation` | predicate IRI |
| `assertion.object` | object IRI or literal |
| each `qualifier` | additional triple on the subject IRI |
| `polarity: negative` | `has_polarity "negative"` triple |
| each `evidence` | `prov:wasDerivedFrom` to an evidence entity |
| `evidence.span` | `rdfs:label` on the evidence entity |
| `publication_info` | `pav:createdBy`, `dct:created`, `dct:license`, `npub:version` |

## Why not use external ontology IRIs for everything

Inventing a gene, disease or phenotype IRI would be a fabricated identifier. The
Skill therefore emits local IRIs by default and fills external IRIs only when the
paper or case supplies them. This keeps the output parseable and traceable
without asserting a false external identity.
