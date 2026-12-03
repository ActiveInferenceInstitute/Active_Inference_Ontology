# Release Workflow

Use this workflow after changes to the ontology source, configured paths, schemas,
or ontology projections. Advance the content version when curators approve a
new release. Use [manuscript publication tags](publication.md) for dated
manuscript and tooling editions.

## Prepare and validate

1. Prepare approved ontology changes using the [curation workflow](../curation/workflow.md).
2. Set up the local Python environment using the [development guide](../development/build-and-validation.md#local-setup).
3. For a new content release, [update the release metadata](#update-release-metadata)
   before regenerating the artifacts.

### Regenerate and validate

Run from the repository root in this order.

```bash
python3 scripts/ontology.py build
python3 scripts/ontology.py export-csv
python3 scripts/ontology.py site
python3 scripts/ontology.py gnn-terms
python3 scripts/ontology.py sync-manifest
./run.sh ontology
```

The bridge records the generated JSON's digest. `sync-manifest` verifies the four
projections against their build inputs and checks recorded archive digests before
updating the current release's hashes, counts, and validation summary.
`./run.sh ontology` checks source integrity, generated freshness, schemas, and the
complete release manifest.

Review the quality report for gaps and compare the candidate source against the
approved baseline. Use the baseline's complete v2 source file for `OLD_SOURCE.json`.

```bash
python3 scripts/ontology.py report
python3 scripts/ontology.py diff OLD_SOURCE.json ontology.source.json
```

See [Version Diff](version-diff.md) to interpret additions, renames, and relations.

## Update release metadata

The source and [`ontology.toml`](../../ontology.toml) must share the same release
version, label, and date as the current entry in [`releases.json`](../../releases.json).
Point `currentRelease` to that entry and list the configured source, JSON, CSV, site,
and schemas under the appropriate artifact kinds. Artifact paths are relative to the
entry's `path`.

Preserve established archive files and digests. Register new historical snapshots
and their digests explicitly before running `sync-manifest`, which updates the
current entry only. Follow the [archive guide](archive-and-provenance.md).

## Final sign-off

If the release changes manuscript inputs, use the
[manuscript publication workflow](../manuscript/README.md#rendering-from-a-disposable-checkout)
to prepare reviewed outputs first. Run `./run.sh all` and follow
[curation governance](../curation/governance.md) for approval. Review the source,
projections, manifest, archives, report, and structured diff before tagging the
content release.
