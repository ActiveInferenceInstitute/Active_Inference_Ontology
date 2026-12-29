# Active Inference Ontology Documentation

Use these guides to browse or integrate the vocabulary, review ontology changes,
and verify the artifacts published from each release.

## Choose a guide

| I want to… | Start here |
| --- | --- |
| Look up a term, definition, or relation | [Use the offline term browser](integration/downstream-integration.md#offline-term-browser). |
| Load the JSON, upgrade a consumer, or connect GNN or SUMO | [Integration guides](integration/README.md). |
| Compare state-space models across implementations | [Sensor, dynamics and inference checks](integration/state-space-models.md). |
| Can two finite models agree at every horizon? | [Exact controlled trace probabilities](integration/trace-equivalence.md). |
| Can a lower-resolution model preserve measurements and costs? | [Bound the record error](integration/trace-approximation.md) and [compute three separate cost changes](integration/functional-projection.md). |
| Can feedback improve model identification? | [A sharp bound and exact decision trees](integration/adaptive-experiments.md). |
| Compare variational, expected and generalized free energy | [Three functionals and a worked example](integration/free-energy-functionals.md). |
| Check exact examples against FEP_Formal | [Replay rational models and trace the vocabulary](integration/formal-exchange.md). |
| Understand IDs, fields, schema versions, or the graph | [Data reference](reference/README.md). |
| Add, rename, retire, or review a term | [Curation guides](curation/README.md). |
| Set up the repository, run validation, or check the docs | [Development guide](development/README.md). |
| Regenerate artifacts, compare versions, or publish a release | [Release guides](release/README.md). |
| Read, verify, or render the manuscript | [Manuscript guide](manuscript/README.md). |

## Source and published files

- Edit [`ontology.source.json`](../ontology.source.json) for vocabulary content.
  [`ontology.toml`](../ontology.toml) configures paths, release identity, and validation policy.
- The pipeline produces the [JSON export](../ontology.json), [v5 spreadsheet](../Ontology_v5_May_25_2023.csv),
  [browser](../site/index.html), and [GNN bridge](../GNN/README.md).
- [`releases.json`](../releases.json) binds current and archived release files to
  SHA-256 digests. The [manuscript manifest](manuscript/artifact-manifest.json) records
  the publication's inputs and outputs.

For individual pages, see the [documentation index](documentation-index.md).
For documentation changes, see the [documentation maintenance guide](AGENTS.md).
