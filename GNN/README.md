# GNN vocabulary bridge

This directory holds the bridge between this ontology and the
[GNN pipeline](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation)
`ActInfOntologyAnnotation` vocabulary used by its Step 10 ontology processing.

| Path | Role |
| --- | --- |
| [`declared-labels.json`](declared-labels.json) | Reviewed input: the 64 labels declared by GNN's bundled vocabulary file at the pinned revision, with the exact source provenance and the `obo:` values GNN declares for audit. |
| [`act_inf_ontology_terms.json`](act_inf_ontology_terms.json) | Generated bridge (schema `active-inference-ontology/gnn-terms/v1`): every canonical ontology label projected to its stable ID, plus the resolution status of each declared GNN label. |

Regenerate or verify from the repository root:

```bash
python3 scripts/ontology.py gnn-terms
python3 scripts/ontology.py gnn-terms --check
python3 scripts/ontology.py schema-check
```

`validate` fails when the generated bridge is stale, so the artifact cannot drift
from the canonical source. The [bridge schema](../schemas/gnn-terms-v1.json)
describes the JSON fields and resolution states. The schema gate also compares
the live bridge with the source and export digests, exported IDs and counts,
and the reviewed input labels. A declared GNN label resolves when exactly one
ontology label or alias has the same normalized spelling. Normalization
casefolds text and removes characters outside `[a-z0-9]`. Zero or several
matching spellings leave the label `unresolved` with a null target. GNN's
`obo:ACTO_*` and `obo:TEMP_*` placeholders are recorded for audit. The consumer
contract is in
[`docs/integration/downstream-integration.md`](../docs/integration/downstream-integration.md).

The [free energy example](../docs/integration/free-energy-functionals.md) distinguishes a published concept from a declared parser label.

## Finite sensor models

[Two cells](reflect-2.gnn.md) and [four cells](reflect-4.gnn.md) model a
persistent probability of success under hold and reflection controls. The
[experiment](../docs/integration/trace-approximation.md) compares their
record laws with each other and with a continuous latent state. Both
specifications use observable labels and dyadic parameters so the
[parser checks](../tests/gnn_midpoints.py) compare every entry exactly.

## Pinned parser conformance

[`../.github/gnn-pin.json`](../.github/gnn-pin.json) names the reviewed GNN
release and revision. Run the same gate as the `gnn conformance (pinned)` CI job
from the repository root with an active virtual environment and network access.

```bash
./run.sh gnn
```

The gate checks the installed Git commit, the bundled vocabulary's hash and URI
values, the parsed term set, and the generated bridge's freshness. After the
installation, reuse the same interpreter to verify the parser and bridge
without reinstalling.

```bash
python scripts/validate_gnn_conformance.py
python scripts/ontology.py gnn-terms --check
```

See the [conformance guide](../.github/GNN.md) for the pin contract.
