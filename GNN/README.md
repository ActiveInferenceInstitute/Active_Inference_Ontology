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

## Resolve a qualified annotation

Use the [role registry](qualified-roles.json) alongside the reviewed release
bridge when an application needs the exact scope of each declaration.

```bash
python3 -m scripts.qualified_gnn --check
python3 -m scripts.qualified_gnn LikelihoodMatrixModality0
python3 -m scripts.qualified_gnn > /tmp/qualified-annotations.json
```

The [resolver](../scripts/qualified_gnn.py) preserves every direct release
match. Each remaining declaration has a distinct vocabulary key, a published
base concept and a relation. The base supports navigation. For example,
`NumberOfAgents` is a count over agents. Using its base ID as a replacement
would change the meaning. Keep the key and the complete role, including the
axis and index where present. Check model equations for ambiguous parameters.
The release ID stays null for a qualified role. Undeclared names fail.
The role input is bound to the declared vocabulary digest. Rerun the
[regression tests](../tests/test_qualified_gnn.py) after either input changes.

## Compare a working vocabulary

The [comparison tool](../scripts/reconcile_terms.py) reads a local JSON object
with a `rows` array. Each record needs a permanent string `row`, a `label` and
optional `primary` text. An optional `decisions` array records a published
`id`, one `preferred` row ID, all `companions` as a list of IDs and a `reason`.
Use synthetic IDs when sharing examples.

```bash
python3 -m scripts.reconcile_terms working.json > first.json
python3 -m scripts.reconcile_terms working.json --previous first.json > next.json
```

Review directional proposals and conflicts by ID. A spelling suggests a
candidate under Unicode NFKC, whitespace normalization and case folding.
An unreviewed collision stays ambiguous. Changing a reviewed group stops
the comparison. Check source references and translations separately.
The tool only writes to standard output. Keep snapshots local and submit
accepted changes through normal source review and regeneration.

## Bind declarations in a model

```bash
python3 -m scripts.model_bindings --require-declared GNN/reflect-2.gnn.md GNN/reflect-4.gnn.md
```

The [reader](../scripts/model_bindings.py) accepts flat UTF-8 documents with
one `## StateSpaceBlock` and one `## ActInfOntologyAnnotation`. Put one
`symbol[specification]` or `symbol=Label` per line in the corresponding
section. A variable may use Unicode word characters if it is a valid
Python identifier. The reader matches exact spellings within each model,
so `π` and `pi` can name distinct variables. Labels remain ASCII identifiers.
For example, `π[2,type=float]` and `π=PolicyVector` preserve the qualified
policy role without assigning a direct release ID. The same symbol `F` can
denote free energy in one model and a transition matrix in another.

Use optional trailing hash comments and unfenced blocks. Use one model
per file without front matter or model separators.
The reader rejects duplicate symbols, stray bindings and duplicate
target sections. Each input retains its SHA-256 and declaration order, even
when several variables use the same label.

Each row carries the complete direct or qualified resolution. Omit
`--require-declared` to also report variables with missing annotations
and labels absent from the reviewed vocabulary. To check the vocabulary
used by a local parser, supply its file with
`--vocabulary path/to/act_inf_ontology_terms.json`. This checks the
vocabulary digest independently of the parser version. The reader records
the text inside the brackets. Use the GNN parser and model-specific checks
to verify dimensions, axis order and numerical meaning.

## Compare a GEO_INFER annotation receipt

Which [Smith River model][smith-river] labels gained an ontology ID since
GEO_INFER pinned its vocabulary? Compare the original receipt with the
bindings in this checkout. Use a GEO_INFER revision that includes
[the companion receipt update][geo-receipt-update]. Start with clean
checkouts and select the GNN revision in GEO_INFER's `.github/gnn-pair.json`.
For example, GNN `v2026.12.12` supplies [this pinned bridge][paired-bridge].
The [GEO_INFER companion guide][geo-companions] describes how to prepare
the paired GNN environment.

Run from the Ontology root. Use `ontology.json` from the paired
interchange CI artifact for your GEO_INFER revision, or reproduce it
locally with the companion command below. If you downloaded the receipt,
place it at `$out/ontology.json` and run only the comparison and `jq`.

```bash
geo=/absolute/path/to/GEO_INFER
gnn=/absolute/path/to/paired/Generalized_Notation_Notation
out=$(mktemp -d)
model="$geo/GEO-INFER-ACT/examples/cascadia/data/smith_river_homing.gnn.md"
bridge="$gnn/src/gnn/ontology/active_inference_ontology_terms.json"
PYTHONPATH="$geo/GEO-INFER-TEST/src" "$gnn/.venv/bin/python" -B \
  -m geo_infer_test.companion_links --geo-root "$geo" --gnn-root "$gnn" \
  > "$out/ontology.json"
python3 -m scripts.compare_geo_annotations "$out/ontology.json" "$bridge" "$model" \
  > "$out/comparison.json"
jq '{changed, A: .annotations.A, E: .annotations.E, local_bridge: .local.bridge}' \
  "$out/comparison.json"
```

Use the `geo-infer-companion-links/v1` receipt with a `term` field in each
annotation. The [comparison tool](../scripts/compare_geo_annotations.py)
checks the exact model bytes and flat declarations, the supplied bridge
digest, and the receipt's bindings and counts. It carries forward the
receipt's ontology pin and relies on GEO_INFER and its paired workflow
for Git source identity. It does not authenticate Git checkouts.

Each annotation shows its declared label and the pinned and local status,
canonical term and release ID. `changed` lists variables where any of those
three fields differ, including a renamed term with a stable ID.

For the paired bridge at `ad808b12` and the [reference bridge][reference-bridge]
at `70236eb0`, six of twelve labels resolve in the paired version and eight
in the reference. The two changes are `A=LikelihoodMatrix` to
`term-likelihood` and `D=PriorOverHiddenStates` to `term-prior`. A valid
comparison succeeds even when the bindings differ. It leaves both inputs
and the model unchanged.

`E=Habit` has a null release ID and a local qualified
role whose base concept is `term-prior`. Keep the role and its scope when
using that base for navigation.

GEO_INFER's [three-gauge USGS replay][gauge-replay] uses factored JSON
with one observation modality. Its vocabulary discussion is a manual
interpretation. For example, `python3 -m scripts.qualified_gnn PosteriorBelief`
shows a qualified role and a null release ID. The comparison above covers
the annotated Smith River GNN document. Check dimensions, axis order and
numerical behavior with the relevant GNN parser and GEO_INFER validators.

[smith-river]: https://github.com/ActiveInferenceInstitute/GEO_INFER/blob/cb6b021f6db3c4a11daf90126836730267c38701/GEO-INFER-ACT/examples/cascadia/data/smith_river_homing.gnn.md
[geo-receipt-update]: https://github.com/ActiveInferenceInstitute/GEO_INFER/pull/286
[paired-bridge]: https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/20989d4af4b57e8afcce95bf1106c8ccf980c253/src/gnn/ontology/active_inference_ontology_terms.json
[geo-companions]: https://github.com/ActiveInferenceInstitute/GEO_INFER/blob/cb6b021f6db3c4a11daf90126836730267c38701/GEO-INFER-INTRA/docs/integration/companion_releases.md#check-model-annotations-and-formal-references
[gauge-replay]: https://github.com/ActiveInferenceInstitute/GEO_INFER/blob/cb6b021f6db3c4a11daf90126836730267c38701/GEO-INFER-INTRA/docs/examples/gauge_replay.md
[reference-bridge]: https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/blob/70236eb05c4909cd5a4da089b025319c3359cf73/GNN/act_inf_ontology_terms.json
