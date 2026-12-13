# GNN conformance

The conformance gate is the workflow job with key `gnn-conformance` and display name
`gnn conformance (pinned)` in [`.github/workflows/ontology.yml`](workflows/ontology.yml).
Its single step runs `./run.sh gnn`, the arm defined in [`../run.sh`](../run.sh); run the
same command locally.

## Pin

The canonical pin is [`.github/gnn-pin.json`](gnn-pin.json) with schema
`gnn-importer-pin/v1`:

| Field | Value |
| --- | --- |
| `repository` | `ActiveInferenceInstitute/Generalized_Notation_Notation` |
| `revision` | `574a43ed25670d52e1e6c0a8418ab25cb2f47041` |
| `tag` | `v6.0.0` |
| `recorded` | `2026-12-06` |

The arm installs the parser-side dependency file (`requirements-gnn.txt`).
The bootstrap uses the raw `repository` and `revision` from the pin to install
the exact commit. It requests a reinstall so that another commit with the same
package version cannot take its place. The verifier checks the GitHub URL and
resolved Git commit in pip's installation metadata before importing the shared
reader. `validate_gnn_conformance.py` uses `gnn.importers.read_pin` for vocabulary
provenance, and the arm calls the shared checker directly:

```bash
python -m gnn.importers check --repo . --require-pointer \
    --workflow .github/workflows/ontology.yml --job gnn-conformance
```

Pin normalization and pin/pointer/specification validation belong to that upstream
module, not a local copy. This follows the
[GNN–FEP workflow contract](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/main/docs/workflows/gnn-fep.md).

### Adopted reader

The shared-reader cutover began with `v5.1.0` after the previous `v5.0.3`
pin at `8f293d9ba810e6eda5c09842d9c7ed9ffa5f92c1`. The current
`v6.0.0` pin retains the same shared-reader contract.
The bootstrap needs only the pin's two install fields because an empty
environment has no reader yet. `python -m unittest tests.gnn_bootstrap tests.gnn_midpoints -v`
checks that the raw pair agrees with the shared reader and exercises the
installation-provenance and URI checks.

## What the job parses

1. [`gnn-pin.json`](gnn-pin.json), [this pointer](GNN.md), and any `*.gnn.md`
   specifications: `gnn.importers check` owns their validation. The two [midpoint models](../docs/integration/trace-approximation.md)
   also pass strict CLI validation. The [parser regression](../tests/gnn_midpoints.py)
   checks the clock, graph, axes, parameters, and stable vocabulary bindings,
   then reconstructs every rational joint probability from the parsed tensors.
2. [`../GNN/declared-labels.json`](../GNN/declared-labels.json) records the reviewed
   labels and their upstream URI values, with the repository, commit, tag,
   vocabulary path, and SHA-256 digest.
3. The installed GNN package must report the pinned tag's version. The exact
   bundled vocabulary file must match the recorded digest and URI values, and
   the GNN parser must read exactly the reviewed term set from that file.
4. [`../GNN/act_inf_ontology_terms.json`](../GNN/act_inf_ontology_terms.json): the
   generated bridge must declare exactly those labels, each either `resolved` to a
   `term-…` identifier or `unresolved` with no identifier.

The step that follows is `python3 scripts/ontology.py gnn-terms --check`, which proves the
committed bridge is still the deterministic projection of the canonical source. The two examples exercise the
mapping of a finite sensor to the ontology. Their numerical checks apply
to those specified representations only.

## Workflow environment

The jobs use pinned `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1)
and `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0). This
repository does not use the shared
`ActiveInferenceInstitute/.github/.github/actions/setup-python-uv@7159e67315330aac8e414aebae0ad1e999a41448`
composite action: its dependencies stay in the pinned `requirements-*.txt` files, which the
arms install with `python -m pip`, so a local run and a hosted run resolve the same pins.
