# JSON Export Contract

[`ontology.json`](../../ontology.json) is generated from the
[canonical source](source-data-contract.md) and conforms to the
[export JSON Schema](../../schemas/export-v2.json).

## Top-level fields

| Field | Meaning |
| --- | --- |
| `schema` | Export schema identifier. |
| `schemaVersion` | `2.0`. |
| `release` | Content release metadata. |
| `source` | Source path, schema, and SHA-256 hash. |
| `counts` | Counts of `terms`, distinct non-null `tags`, and graph `edges`. |
| `tags` | Sorted non-null tag values. |
| `terms` | Structured term records. |
| `graph` | Term nodes and typed relation edges. |

The content release is identified by `release.version`. The wire format is
identified by `schema` and `schemaVersion`. `source.sha256` hashes the exact
source file bytes. The [release manifest](../release/archive-and-provenance.md#release-manifest)
records the digest of the generated export.

## Graph

Each term has one graph node, including lifecycle states such as `deprecated`
and `retired`. Nodes contain `id`, `label`, nullable `tag`, and `status`. A
directed edge has `source`, `target`, and `relation`. Both endpoints identify nodes.
`mentions` records a canonical-label reference in source prose.

Join term records to related data by `id`, display the term record's `term`, and
filter by `status` according to your use case. See the
[import examples](../integration/downstream-integration.md) and
[migration guide](../release/migration-v2.md) for consumer code.
