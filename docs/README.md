# Active Inference Ontology Documentation

This documentation describes the v2 source contract, generated exports, release
integrity checks, curation process, historical archives, and integration surfaces.

| Document | Use it for |
| --- | --- |
| [Documentation Index](documentation-index.md) | Full index for this directory and links to related repository guides. |
| [Agent Guide](AGENTS.md) | Agent reading order, concept graph, and conventions for this directory. |
| [Source Data Contract](reference/source-data-contract.md) | Structured source fields and validation policy. |
| [JSON Export Contract](reference/json-export-contract.md) | Version 2 export and graph shape. |
| [Migration v2](release/migration-v2.md) | Breaking changes and consumer migration. |
| [Build and Validation](development/build-and-validation.md) | CLI, gate arms (`./run.sh`), acceptance gates, and private checks. |
| [Measured Gate Numbers](_generated/gate.md) | Generated: arm wall time, regression-test and source-term counts. |
| [Curation Workflow](curation/workflow.md) | Editing source terms and relations. |
| [Curation Governance](curation/governance.md) | Review roles and release sign-off. |
| [Future Curation](curation/future-curation-relations.md) | Proposal for typed relations and alias-aware mention extraction (not implemented). |
| [Archive and Provenance](release/archive-and-provenance.md) | Immutable historical material and hashes. |
| [SUMO Integration](integration/sumo-integration.md) | SUMO support scope. |
| [SUMO Mapping Contract](integration/sumo-mapping-contract.md) | Mapping fields and review states. |
| [Downstream Integration](integration/downstream-integration.md) | Importing JSON, CSV, and schemas, and the GNN vocabulary bridge contract. |
| [GNN Bridge](../GNN/README.md) | Vocabulary projection, reviewed label input, and downstream pinning. |
| [Release Workflow](release/workflow.md) | Publishing a content release. |
| [Version Diff](release/version-diff.md) | Comparing structured source releases by stable ID. |
| [Manuscript](manuscript/README.md) | Source sections, generated editions, render receipts, and verification. |

The canonical source is [`../ontology.source.json`](../ontology.source.json). The
CSV, JSON, and site are generated artifacts and are checked for freshness by the
`ontology` gate arm (`./run.sh ontology`); the same arm validates the published
source, export, and release-manifest schemas.

The publication manuscript derives from the same source and manifest.
`./run.sh manuscript` checks the stored artifacts and render receipts in place.
Run `./run.sh render` from a disposable publication copy to produce PDF, HTML,
DOCX, and EPUB outputs. See the [manuscript guide](manuscript/README.md) for the
commands, toolchain, and access to the stored editions.

## Topic indexes

- [Curation](curation/README.md)
- [Development](development/README.md)
- [Release](release/README.md)
- [Reference](reference/README.md)
- [Integration](integration/README.md)
