# Migration to Export Schema v2

Use this guide to adapt a consumer of the older JSON export or convert a
historical spreadsheet to a candidate v2 source.

## Changes

- `schema` is now `active-inference-ontology/export/v2` and `schemaVersion` is `2.0`.
- Counts are grouped under `counts.terms`, `counts.tags`, and `counts.edges`.
- Term identity is explicit and stable in `terms[].id`.
- `definition` and `definition2` are now `definitions.primary` and
  `definitions.secondary`.
- `examples` and `counterExamples` are grouped under `examples.correct` and
  `examples.incorrect`.
- `tag` may be `null` for historical untagged material.
- `status`, `aliases`, `connectionsText`, and explicit `relations` are present.
- Graph nodes no longer use the ambiguous `Other` type; they expose nullable `tag`.
- Graph edges carry the relation type from the source relation record.

Initial migration IDs are derived from normalized labels. After curation, IDs are
stable opaque identities: a display-label rename does not change the ID. The diff
command reports additions, removals, label and case-only renames, alias/list/tag/status
changes, metadata changes, and relation changes.

## Consumer migration

1. Require `schema == "active-inference-ontology/export/v2"` and `schemaVersion == "2.0"`.
2. Replace top-level `termCount`, `tagCount`, and `edgeCount` reads with `counts.*`.
3. Read definitions and examples from their nested objects.
4. Use explicit IDs for joins and retain aliases for display/search lookup.
5. Read `mentions` edges as references in the source text.
6. Allow `tag: null` and use the required `status` to select lifecycle states.

Use the [published JSON Schemas](../../schemas/README.md) and
[consumer import examples](../integration/downstream-integration.md).

## Historical CSV import

From the repository root, audit a CSV that uses the
[v5 spreadsheet layout](../../Ontology_v5_May_25_2023.csv).

```bash
python3 scripts/ontology.py audit-csv INPUT.csv
```

This read-only audit reports malformed data, duplicate labels, labels that
cannot produce an ID, and generated-ID collisions. Review its diagnostics
before migrating to a fresh candidate output path.

```bash
python3 scripts/ontology.py migrate-csv INPUT.csv --output candidate.source.json
```

The migration normalizes whitespace, records the input filename and row, and
validates the candidate. By default it uses release metadata in
[`ontology.toml`](../../ontology.toml). Set `--version`, `--label`, and
`--date` when the candidate should represent another release.
Use the [curation workflow](../curation/workflow.md) to review candidate IDs and
content before incorporating changes in the canonical source.
