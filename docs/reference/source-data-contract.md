# Source Data Contract

The canonical source is `ontology.source.json`, schema
`active-inference-ontology/source/v2`. Paths and policy are configured in
[`ontology.toml`](../../ontology.toml).

## Release

`release.version`, `release.label`, and `release.date` identify the content
release. Use a version such as `v5` and a calendar date in `YYYY-MM-DD` form.
All three values must agree with `ontology.toml` and the current entry in
`releases.json`.

## Term fields

Every `terms[]` record requires these fields. Use `null` for missing values
where the contract permits it, including each nullable key in `definitions`
and `examples`.

| Field | Meaning |
| --- | --- |
| `id` | Explicit stable opaque identifier matching the `term-...` syntax. It is assigned during initial migration and does not change when a display label is renamed. |
| `term` | Canonical display label. |
| `aliases` | Alternate labels, unique across all labels and aliases. |
| `status` | `published`, `draft`, `deprecated`, `merged`, or `retired`. |
| `list` | `Core`, `Entailed`, or `Supplement`. |
| `tag` | One of the configured tags, or `null` where historical material is untagged. |
| `definitions` | `primary` and `secondary`, each text or `null`. |
| `examples` | `correct` and `incorrect`, each text or `null`. |
| `connectionsText` | Preserved free-text connection notes, or `null`. |
| `relations` | Explicit target IDs and relation types. |
| `provenance` | Original filename in `sourceFile` and spreadsheet row number in `sourceRow`. The first data row is 2. |

Core terms require a tag, primary definition, and correct example. Entailed and
Supplement terms may retain missing historical fields; the report counts those
gaps rather than silently presenting the source as complete.

## Identity and relation policy

Display labels and IDs are separate fields. A label rename is valid when the ID is
retained; aliases can preserve a previous label when that is useful for discovery.
The diff command reports both ordinary and case-only label changes by ID.

The migration creates only `mentions` relations when a canonical label appears in
`connectionsText`. Stronger types—`related`, `inverse`, `prerequisite`, `part_of`,
`broader`, `narrower`, `contrasts`, and `causes`—require explicit curation.
Every target must resolve to an existing stable ID and self-relations are rejected.

## Spreadsheet export

`Ontology_v5_May_25_2023.csv` retains the original eight columns for spreadsheet
users. Refresh it from the structured source with `python3 scripts/ontology.py export-csv`.
To review a historical CSV before migration, run `python3 scripts/ontology.py audit-csv INPUT.csv`.
The audit reports parsing errors, labels that cannot produce a stable ID, duplicate
labels, and generated-ID collisions. Migration normalizes whitespace in historical CSV cells.
