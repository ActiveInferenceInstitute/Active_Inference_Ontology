# Published JSON Schemas

The schemas use JSON Schema Draft 2020-12. The regression suite uses
`jsonschema==4.26.0` from [the gate dependencies](../requirements-ci.txt)
with date format checking enabled.

## Release and GNN documents

`python3 scripts/ontology.py schema-check` reads these schemas by exact
filename and validates the corresponding live documents.

- [`source-v2.json`](source-v2.json) — schema `active-inference-ontology/source/v2`
  for `ontology.source.json`. It covers stable IDs, labels and aliases,
  status, list, tag, definitions, examples, provenance, and typed relations.
- [`export-v2.json`](export-v2.json) — schema `active-inference-ontology/export/v2`
  for the generated `ontology.json`. It covers release metadata, counts,
  tags, term records, and graph nodes and edges.
- [`manifest-v2.json`](manifest-v2.json) — schema `active-inference-ontology/releases/v2`
  for `releases.json`. It covers release entries, artifact paths and kinds,
  dates, and SHA-256 hashes.
- [`gnn-terms-v1.json`](gnn-terms-v1.json) — schema `active-inference-ontology/gnn-terms/v1`
  for the generated [GNN vocabulary bridge](../GNN/act_inf_ontology_terms.json).
  It specifies release and provenance fields, counts, canonical term
  records, and the resolved and unresolved declaration shapes.

The [source contract](../docs/reference/source-data-contract.md) and
[export contract](../docs/reference/json-export-contract.md) describe these
documents. The schema gate also checks the bridge against the source, export,
and reviewed GNN labels. These checks cover provenance digests, canonical
projections, dangling IDs, counts, casefold collisions, and the spelling-based
resolution rule.

When changing one of these schemas, update the validator and test expectations
in `scripts/ontology.py` and `tests/test_ontology.py`, regenerate the affected
artifacts, then run `python3 scripts/ontology.py validate --strict` and
`python3 scripts/ontology.py schema-check`.

## Formal exchange

[`formal-exchange-v1.json`](formal-exchange-v1.json) describes the
`active-inference-ontology/formal-exchange/v1` document written to stdout by
[the producer](../scripts/formal_exchange.py). All references resolve inside
the schema. The [exchange schema tests](../tests/test_formal_exchange_schema.py)
check the schema and the emitted document separately from `schema-check`.

```sh
python3 -m unittest tests.test_formal_exchange_schema
```

The schema checks the structure of published terms, GNN bindings, provenance,
model inputs, posterior reports and exact cost certificates. Both definition
keys are required and may be null. A declared GNN label with a null value is
unresolved. A missing key means the label was absent. A report has a null
posterior exactly when its mass is `"0"`.

Masses and certificate ratios are strings. Write integers without a slash.
For a fraction `p/q`, both parts must be positive decimal integers without
leading zeros and `q` must exceed one. Preferences and ratios must be positive.
Each certificate has a separate integer `denominator` between 1 and 1,000,000
for `log(ratio)/denominator`.

Schema validation alone leaves the release, owner files, selected records
and exact bytes unverified. Follow the [clean comparison procedure](../docs/integration/formal-exchange.md#export-or-compare)
to run the producer with an empty bytecode cache and compare a saved copy.
The [replay guide](../docs/integration/formal-exchange.md) covers independent
checks of reduced fractions, dimensions, normalization, support, posteriors
and cost identities.
