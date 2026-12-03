# Documentation index

This index lists the long-lived guides under `docs/` and related repository
documentation. Start with the [documentation hub](README.md) to find a topic.
`./run.sh docs` checks index coverage, local Markdown destinations, and heading
anchors. The manuscript guide indexes its own editable sections and editions.
See the [documentation checker](../scripts/check_docs.py) for the validation scope.

## Repository surfaces

- [`README.md`](README.md) — documentation hub: one row per question.
- [`documentation-index.md`](documentation-index.md) — this flat index.
- [`../README.md`](../README.md) — what the repository is, surfaces table, CLI.
- [`../AGENTS.md`](../AGENTS.md) — orientation for AI agents and automation.
- [`../CONTRIBUTING.md`](../CONTRIBUTING.md) — editable surfaces, curation rules, gate arms.
- [`../scripts/README.md`](../scripts/README.md) — CLI and tooling overview.
- [`../tests/README.md`](../tests/README.md) — regression suite and fixture conventions.
- [`../TO-DO.md`](../TO-DO.md) — scoped worklog of completed and deferred review items.
- [`../SECURITY.md`](../SECURITY.md) — security scope and reporting path.
- [`../.aii/README.md`](../.aii/README.md) — InstituteOS sidecar metadata and task map.
- [`../.github/GNN.md`](../.github/GNN.md) — the GNN conformance job, its pin, and what it parses.
- [`../run.sh`](../run.sh) — the gate entry point (arms documented in [`build-and-validation.md`](development/build-and-validation.md)).
- [`../LICENSE`](../LICENSE) — CC BY 4.0.
- [`../CITATION.cff`](../CITATION.cff) — machine-readable citation metadata.

## Contracts and data model

- [`source-data-contract.md`](reference/source-data-contract.md) — structured source fields and validation policy.
- [`json-export-contract.md`](reference/json-export-contract.md) — version 2 export and graph shape.
- [`migration-v2.md`](release/migration-v2.md) — breaking changes and consumer migration.
- [`version-diff.md`](release/version-diff.md) — comparing structured source releases by stable ID.

## Gates, releases, and provenance

- [`build-and-validation.md`](development/build-and-validation.md) — CLI, gate arms, artifact checks, manuscript gate, private checks.
- [`release-workflow.md`](release/workflow.md) — publishing a content release.
- [`archive-and-provenance.md`](release/archive-and-provenance.md) — immutable historical material and hashes.
- [`_generated/gate.md`](_generated/gate.md) — generated: measured arm wall time, test and term counts.

## Curation

- [`curation-workflow.md`](curation/workflow.md) — editing source terms and relations.
- [`curation-governance.md`](curation/governance.md) — review roles and release sign-off.
- [`future-curation-relations.md`](curation/future-curation-relations.md) — typed-relation and alias-aware mention proposal (not implemented).

## Integration

- [`downstream-integration.md`](integration/downstream-integration.md) — importing JSON, CSV, and schemas, and the GNN vocabulary bridge contract.
- [`../GNN/README.md`](../GNN/README.md) — GNN vocabulary projection and reviewed labels.
- [`sumo-integration.md`](integration/sumo-integration.md) — SUMO support scope.
- [`sumo-mapping-contract.md`](integration/sumo-mapping-contract.md) — mapping fields and review states.

## Publication

- [`manuscript/README.md`](manuscript/README.md) — manuscript source, generation, rendering, and integrity checks (entry point for the ordered section set below `manuscript/`).

## Agent and generated documentation

- [`AGENTS.md`](AGENTS.md) — reading order, concept graph, and conventions for this directory.
- [`_generated/README.md`](_generated/README.md) — folder policy for generated documents.
- [curation/README.md](curation/README.md)
- [development/README.md](development/README.md)
- [release/README.md](release/README.md)
- [reference/README.md](reference/README.md)
- [integration/README.md](integration/README.md)
