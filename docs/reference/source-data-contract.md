# Source Data Contract

[`ontology.source.json`](../../ontology.source.json) is the canonical term
collection. The [source JSON Schema](../../schemas/source-v2.json) defines its
shape. [`ontology.toml`](../../ontology.toml) supplies paths and validation policy.

## Release

`release.version`, `release.label`, and `release.date` identify the content
release. Use a version such as `v5` and a calendar date in `YYYY-MM-DD` form.
All three values must agree with `ontology.toml` and the current entry in
[`releases.json`](../../releases.json). The content version is independent of
the source schema identifier, `active-inference-ontology/source/v2`.

## Term fields

Every `terms[]` record requires these fields. Use `null` for missing values
where the contract permits it, including each nullable key in `definitions`
and `examples`.

| Field | Meaning |
| --- | --- |
| `id` | Explicit stable opaque identifier matching the `term-...` syntax. It is assigned during initial migration and does not change when a display label is renamed. |
| `term` | Canonical display label. |
| `aliases` | Alternate labels, unique across all labels and aliases after whitespace normalization and case folding. |
| `status` | `published`, `draft`, `deprecated`, `merged`, or `retired`. |
| `list` | `Core`, `Entailed`, or `Supplement`. |
| `tag` | One of the configured tags, or `null` where historical material is untagged. |
| `definitions` | `primary` and `secondary`, each text or `null`. |
| `examples` | `correct` and `incorrect`, each text or `null`. |
| `connectionsText` | Preserved free-text connection notes, or `null`. |
| `relations` | Directed records with `target` and `type`. The source of each relation is the term that owns the record. |
| `provenance` | Original filename in `sourceFile` and spreadsheet row number in `sourceRow`. The first data row is 2. |

Core terms require a tag, primary definition, and correct example. Entailed and
Supplement terms may retain missing historical fields. The quality report
counts those gaps.

## Identity and relation policy

Display labels and IDs are separate fields. A label rename is valid when the ID is
retained; aliases can preserve a previous label when that is useful for discovery.
The diff command reports both ordinary and case-only label changes by ID.

CSV migration creates `mentions` relations from exact, case-insensitive,
word-boundary matches of canonical labels in `connectionsText`. Stronger types
such as `broader`, `prerequisite`, and `causes` require
[curator review](../curation/governance.md). Each target resolves to an existing
stable ID. Each distinct `target` and `type` pair can occur once per source term,
and terms cannot target themselves.

## Spreadsheet export

The [v5 spreadsheet](../../Ontology_v5_May_25_2023.csv) retains the original eight
columns. For regeneration, see the [release workflow](../release/workflow.md#regenerate-and-validate).
For historical spreadsheets, see [CSV audit and migration](../release/migration-v2.md#historical-csv-import).
