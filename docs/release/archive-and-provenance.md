# Archive and Provenance

[Archived versions](../../Archived%20versions/README.md) preserves earlier
ontology snapshots. The [release manifest](../../releases.json) records the
release metadata, artifact paths, and SHA-256 digests for current and archived files.

## Current Archive Layout

| Snapshot | Contents |
| --- | --- |
| [v1](../../Archived%20versions/v1%20(terms%20list)/README.md) | Terms-list candidates and PDF supplements. |
| [v2](../../Archived%20versions/v2%20(T2.D1.L1.E1)/README.md) | Spreadsheet and packaged release. |
| [v3](../../Archived%20versions/v3/README.md) | Spreadsheet, archive, definitions TSV, and translation TSV. |
| [v4](../../Archived%20versions/v4%20(12-12-2022%20snapshot)/README.md) | CSVs for definitions, examples, and connections, and terms and translations. |
| [v5](../../Ontology_v5_May_25_2023.csv) | Current spreadsheet export at the repository root. |

## Provenance Rules

Archive bytes and recorded digests are immutable. Use the
[release workflow](workflow.md#update-release-metadata) to register a new snapshot.

## Recommended New Release Snapshot

Create a folder named for the version and date and retain original filenames
where possible. Include a README with the source, date, differences from the
prior release, and any format conversions.

## Release Manifest

- `currentRelease` selects a single entry with `status: "current"`. Entries are
  ordered by numeric version.
- Each entry records a version, label, date when known, status, path, source and
  export schema identifiers where available, validation summary, and provenance notes.
- Each artifact records `kind`, `path`, and `sha256`. Resolve the artifact path
  under the entry's `path`, which is relative to the repository root.
- The current entry covers the canonical source, JSON, CSV, standalone site, and
  published schemas. Use the [GNN bridge](../integration/downstream-integration.md#gnn-vocabulary-bridge)
  and [manuscript guide](../manuscript/README.md) for those separate provenance contracts.

Run `./run.sh ontology` to verify the paths, digests, current release counts,
and schema. To inspect one file, compute its SHA-256 over the original bytes
and compare it with the corresponding manifest entry. See the
[manifest schema](../../schemas/manifest-v2.json) and
[release workflow](workflow.md#update-release-metadata) for updates.
