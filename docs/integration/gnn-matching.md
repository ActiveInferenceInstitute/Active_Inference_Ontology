# How many GNN labels have a unique match?

[Integration](README.md) · [Opening figures](../manuscript/README.md#cover-and-opening-figures) · [Bridge contract](downstream-integration.md#gnn-vocabulary-bridge)

[Page 5](../manuscript/00d_gnn_bridge.md) compares two ways of joining GNN
declarations to ontology names and aliases. Each mark in the grid represents
one declared label. The marks are grouped by outcome. Their position carries
no information about similarity.

Both rules fold case. The baseline trims the string, collapses whitespace to
single spaces and keeps punctuation. The bridge keeps only ASCII letters and
digits after case folding. A match requires one **occurrence** across all
names and aliases. Two occurrences with the same key are ambiguous even
when they refer to the same record.

| Baseline | Bridge | Example | How to read it |
| --- | --- | --- | --- |
| Yes | Yes | `Policy` | Both keys have a unique occurrence. |
| No | Yes | `TransitionMatrix` | Removing the space matches the alias `Transition Matrix`. |
| Yes | No | No current example | A second spelling such as `Ac tion` could collide with `Action` after space removal. |
| No | No | `LikelihoodMatrixModality0` | The suffix survives normalization. A match for the shorter label is insufficient. |

## Recompute the comparison

Run this independent check from the repository root with Python 3.12. It
reads the [source](../../ontology.source.json) and [bridge](../../GNN/act_inf_ontology_terms.json),
then compares the calculated counts with the [manuscript variables](../manuscript/data/manuscript_variables.json).
Use `./run.sh gnn` to verify that the declarations match the pinned GNN release.

```python
from collections import defaultdict
import json
from pathlib import Path
import re

def read(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))

terms = read("ontology.source.json")["terms"]
declared = read("GNN/act_inf_ontology_terms.json")["declared"]
printed = read("docs/manuscript/data/manuscript_variables.json")

def resolve(key):
    candidates = defaultdict(list)
    for term in terms:
        for name in (term["term"], *term["aliases"]):
            candidates[key(name)].append(term["id"])
    return {
        label: ids[0]
        for label in declared
        if len(ids := candidates[key(label)]) == 1
    }

baseline = resolve(lambda text: " ".join(text.casefold().split()))
bridge = resolve(lambda text: re.sub("[^a-z0-9]", "", text.casefold()))
assert bridge == {
    label: item["id"] for label, item in declared.items() if item["status"] == "resolved"
}
a, b = set(baseline), set(bridge)
groups = {
    "SHARED": a & b,
    "BRIDGE_ONLY": b - a,
    "CASEFOLD_ONLY": a - b,
    "NEITHER": set(declared) - (a | b),
}
for name, labels in groups.items():
    assert len(labels) == printed[f"GNN_{name}_COUNT"]
    print(name, len(labels))
assert sum(map(len, groups.values())) == len(declared)
assert len(bridge) == printed["GNN_RESOLVED_COUNT"]
assert len(declared) - len(bridge) == printed["GNN_UNRESOLVED_COUNT"]
assert len(set(bridge.values())) == printed["GNN_TARGET_COUNT"]
assert bridge["LikelihoodMapping"] == bridge["LikelihoodMatrix"] == "term-likelihood"
assert bridge["Prior"] == bridge["PriorOverHiddenStates"] == "term-prior"
assert "PriorOverHiddenStates" in groups["BRIDGE_ONLY"]
assert {"PriorOverHiddenStatesFactor0", "PriorOverHiddenStatesFactor1",
        "LogPreferenceVector", "PolicyVector", "PosteriorBelief"} <= groups["NEITHER"]
print("distinct IDs", len(set(bridge.values())))
```

Of 64 declarations, 8 match under both rules and 9 under the bridge alone.
The remaining 47 match under neither. The 17 matches reach 14 distinct IDs.
`Preference` and `Preferences` share `term-preference`. The two likelihood
labels share `term-likelihood` and the two prior labels share `term-prior`.
These counts measure vocabulary coverage.
The [finite decision example](finite-decision-annotations.md) shows how to
interpret a match in a model.

## Why do both likelihood labels resolve?

For [issue #54](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/issues/54),
the curators approved `Likelihood Matrix` alongside `Likelihood Mapping` on the
[likelihood record](../../ontology.source.json). The bridge resolves the
declared spelling `LikelihoodMatrix` to `term-likelihood` in **every model**,
regardless of variable name, dimensions or domain. Across all 64 declarations,
only `LikelihoodMatrix` changed, from an unresolved entry with a null ID.

The [GNN v6.0.0 vocabulary](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/src/gnn/ontology/act_inf_ontology_terms.json)
describes both labels as a mapping from hidden states to observations. In
a discrete model the matrix stores the conditional law `A[o,s] = p(o | s)`.
For a fixed observation, the row gives the likelihood as a function of state.
The shared ID identifies that general concept. A continuous model may use a
density without any finite matrix. Check the representation, units and axes
in each model before using its values.

The bridge requires a unique normalized spelling for each match. Later,
the [GNN resolver](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/src/gnn/ontology/bridge.py)
folds case but preserves spaces when looking up an annotation. A spaced
source alias can therefore be absent from the declared vocabulary.

Run `./run.sh gnn` to repeat the [parser and resolver test](../../tests/gnn_midpoints.py).
It holds the [two-state sensor](../../GNN/reflect-2.gnn.md) fixed and varies
only the annotation in memory. A resolved cell shows its stable ID.
Both `unresolved` and `not_declared` have null IDs.

| Annotation | Local bridge | Bridge bundled with GNN v6.0.0 |
| --- | --- | --- |
| `A=LikelihoodMapping` | `term-likelihood` | `term-likelihood` |
| `A=LikelihoodMatrix` | `term-likelihood` | `unresolved` |
| `A=LikelihoodMatrixModality0` | `unresolved` | `unresolved` |
| `A=Likelihood Mapping` | `not_declared` | `not_declared` |
| `A=Likelihood Matrix` | `not_declared` | `not_declared` |

## What does the prior ID identify?

The [GNN vocabulary](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/src/gnn/ontology/act_inf_ontology_terms.json)
gives `Prior` and `PriorOverHiddenStates` the same description. Both describe
a belief over hidden states before new evidence. The ontology's
[`Prior` record](../../ontology.source.json) covers the broader Bayesian role.
Adding its alias `Prior over Hidden States` changes one declaration globally.
`PriorOverHiddenStates` now resolves to `term-prior` wherever it occurs.

Keep the original annotation and identify the variable, state space, factor,
level, time and conditioning information in the model. For example, the
[two-state model](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/input/gnn_files/discrete/two_state_bistable.md)
assigns `(0.5, 0.5)` to both D and E. D supplies the initial state belief.
E supplies the habit prior over actions. Equal values do not make the two
variables interchangeable.

In the [hierarchical model](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/input/gnn_files/hierarchical/hierarchical_pomdp.md#L120-L141),
`D_level1=PriorOverHiddenStates` labels a **derived** distribution. Initially
the model averages the columns of `A_level2` with weights `D_level2`. At the
next block it uses the predicted context weights for that block. Multiplying
by a second independent copy of the lower prior would count the same
information twice.

The bridge builder folds case and removes spaces, so the spaced alias and
`PriorOverHiddenStates` share the key `prioroverhiddenstates`. The final
`s` matters. The GNN resolver looks up declared labels with case folding
alone. The [parser and resolver test](../../tests/gnn_midpoints.py) checks
each spelling with the same state probabilities and the same link from D to s.

| Annotation | Local bridge | Bridge bundled with GNN v6.0.0 |
| --- | --- | --- |
| `D=Prior` | `term-prior` | `term-prior` |
| `D=PriorOverHiddenStates` | `term-prior` | `unresolved` |
| `D=prioroverhiddenstates` | `term-prior` | `unresolved` |
| `D=PriorOverHiddenStatesFactor0` or `D=PriorOverHiddenStatesFactor1` | `unresolved` | `unresolved` |
| `D=Prior over Hidden States` | `not_declared` | `not_declared` |
| `D=PriorOverHiddenState` | `not_declared` | `not_declared` |
| `D=PriorFactor0` | `not_declared` | `not_declared` |

## Which model annotations change?

The following [gnn-models snapshot](https://github.com/ActiveInferenceInstitute/gnn-models/tree/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data)
illustrates the distinction. Its records pin the
[reviewed bridge](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/blob/ad808b12d51ec990227d52c528f62db36dfd54bc/GNN/act_inf_ontology_terms.json)
with SHA-256 `a63f6ab25d8f3ba8fb7922913ad9a39e02949ba09329ff8113381bb35c57a2e0`.
Replaying the four sources with the local bridge changes 6 of 42 bindings
relative to that pin. The first three models each gain two IDs, one for
`A=LikelihoodMatrix` and one for `D=PriorOverHiddenStates`. The likelihood
IDs were already present before the prior alias. The other 36 bindings
retain their results, including null IDs for `LogPreferenceVector` and
`PolicyVector`.

| Model | Initial state probabilities | Local result for the prior |
| --- | --- | --- |
| Two-state | (0.5, 0.5) | `term-prior` |
| Simple MDP | (0.25, 0.25, 0.25, 0.25) | `term-prior` |
| Controlled observation | (0.25, 0.75) | `term-prior` |
| Factorized posterior | Four locations (0.25, 0.25, 0.25, 0.25) and two goals (0.6, 0.4) | `PriorFactor0` and `PriorFactor1` are `not_declared` |

All five likelihood annotations below are unresolved at the stored pin.
The modality suffixes remain significant.

| Model record | Annotation | Shape, outcomes first | Conditional distributions | Local result |
| --- | --- | --- | ---: | --- |
| [Two-state](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/records/two_state_bistable.json) | `A=LikelihoodMatrix` | 2 × 2 | 2 | `term-likelihood` |
| [Simple MDP](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/records/simple_mdp.json) | `A=LikelihoodMatrix` | 4 × 4 | 4 | `term-likelihood` |
| [Controlled observation](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/controlled/controlled_observation.record.json) | `A=LikelihoodMatrix` | 3 × 2 | 2 | `term-likelihood` |
| [Factorized posterior](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/records/factorized_posterior.json) | `A_m0=LikelihoodMatrixModality0` | 3 × 4 × 2 | 8 | `unresolved` |
| Same factorized posterior | `A_m1=LikelihoodMatrixModality1` | 2 × 4 | 4 | `unresolved` |

For each record compare `model.ontology` with
`ontology_resolution.labels`. Check `model.variables` for dimensions and
`model.parameters` for values. Fix all indices after the first and sum over
the first axis. Every such column in these examples has nonnegative entries
summing to one. The rectangular table makes the choice of axis visible.
Checking the table and resolving its label are separate operations.

The [two-state source cited in #54](https://github.com/ActiveInferenceInstitute/gnn-models/blob/df250174d1bdee51a01c976995edbcfeff4128b7/src/gnn_models/data/models/two_state_bistable.md)
sets `A=LikelihoodMatrix`. Its [stored record](https://github.com/ActiveInferenceInstitute/gnn-models/blob/df250174d1bdee51a01c976995edbcfeff4128b7/src/gnn_models/data/records/two_state_bistable.json)
retains the null ID. Resolving that same annotation against the local bridge
returns `term-likelihood` with no change to the table. With zero-based indices, column 0 gives
`p(o | s=0) = (0.8, 0.2)`. Fixing observation 0 instead gives the
likelihood across states in row 0. The two vectors happen to agree here
because this table is symmetric. In the controlled observation example,
column 0 is `(0.6, 0.3, 0.1)` and row 0 is `(0.6, 0.1)`. The likelihood
need not sum to one across states.

## Refresh a downstream pin

GNN v6.0.0 and the model records above still use ontology commit
`ad808b12d51ec990227d52c528f62db36dfd54bc`. To adopt both aliases, select
a reviewed ontology release and its published commit containing both changes.
The [likelihood integration](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/commit/88f0cd6464ca15765aee3fd3b7dcdeb9962156ec)
has bridge SHA-256 `1d1d6bf9e14721be094ab609380a78337ea564643df49628f769e39d2111d070`.
With the prior alias the bridge SHA-256 is
`6f48272e0fff1a915515124b49b176ae21fb82286a3b2972e2dfc4e77c1c06ff`.
Verify the digest at the selected revision. In GNN, copy its
`GNN/act_inf_ontology_terms.json` byte for byte to
`src/gnn/ontology/active_inference_ontology_terms.json`. Replacing only that
file fails all three digest checks against the old pin.

In [`ontology-pin.json`](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/src/gnn/ontology/ontology-pin.json),
set `commit` to the selected revision and `sha256` to the copied file's
digest. Take `sourceSha256` and `exportSha256` from the bridge's
`source.sha256` and `export.sha256`. Update `provenanceNote` with the
revision, previous pin and verified counts (17 resolved and 47 unresolved
here). Run `python3 scripts/check_ontology_pin.py` and the resolver tests
in GNN.

Then pin the verified GNN revision in gnn-models and regenerate the records
from their original sources. Compare the label results above and refresh
the recorded pin metadata even for models whose IDs stay the same.
Existing records retain their original provenance until rebuilt.

## Preview aliases before a vocabulary review

Before editing the ontology source, preview proposed aliases against the
checked release from the repository root. These commands print JSON to
standard output and leave the checked artifacts untouched.

```bash
python3 -m scripts.preview_gnn_alias term-likelihood "Likelihood-Matrix"
python3 -m scripts.preview_gnn_alias term-likelihood "Likelihood-Mapping"
python3 -m scripts.preview_gnn_alias term-prior "Prior-over-Hidden-States"
```

| Proposed spelling | Existing occurrence | Changed label | Unique matches among 64 declarations |
| --- | --- | --- | --- |
| `Likelihood-Matrix` | `Likelihood Matrix` on the same term | `LikelihoodMatrix` loses its unique match | 17 → 16 |
| `Likelihood-Mapping` | `Likelihood Mapping` on the same term | `LikelihoodMapping` loses its unique match | 17 → 16 |
| `Prior-over-Hidden-States` | `Prior over Hidden States` on the same term | `PriorOverHiddenStates` loses its unique match | 17 → 16 |

For several additions, repeat `--also TERM_ID ALIAS` after the first
pair. This compares all additions together, including multiple spellings
for the same term. Distinct spellings that normalize to the same GNN key
can make a declaration ambiguous even if either spelling would resolve it
on its own.

```bash
python3 -m scripts.preview_gnn_alias term-likelihood "Likelihood-Matrix" \
  --also term-policy "Policy Vector" --protect-resolved
```

For spellings that begin with `-`, put `--` before the positional pairs
so that the spellings are not read as flags. Put any flags before `--`.
Extra positional pairs are accepted only after `--`; the first pair can
also go before `--` if it does not need escaping.

```bash
python3 -m scripts.preview_gnn_alias --protect-resolved -- \
  term-likelihood "-Likelihood-Matrix" term-policy "-Policy Vector"
```

The batch report uses `proposals` instead of the single-alias `proposal`
and top-level `existingOccurrences`. The first positional pair comes
first, followed by `--also` pairs in flag order, then any remaining
positional pairs. Each entry lists its
`existingOccurrences` from the checked source, excluding other proposals.
Both report formats include the same three input digests, the before and
after counts, and `changes` sorted by declaration label. Inspect the
occurrences even when no declaration changes: a spelling can collide with
an ontology name that the reviewed GNN vocabulary never declares.

With `--protect-resolved`, the command prints the same complete JSON and
exits `1` if any previously resolved declaration loses its unique mapping
or changes term ID. In the example the loss of `LikelihoodMatrix` is
offset by the gain of `PolicyVector`, so the total stays the same but the
guard still fails. Otherwise the guard exits `0`, including when the
additions only gain matches. Without the flag, any valid preview exits `0`.
An invalid proposal anywhere in the batch (including a duplicate name or
spelling, an empty normalized key, or an unknown term ID) or a stale
artifact exits `2` without printing a report.

A passing check protects existing vocabulary mappings; it does not
scientifically validate a proposed synonym or its use in a model. Review
the term definitions, model semantics and downstream pins separately
before adoption.

The [bridge tests](../../tests/test_ontology.py) remove `Likelihood Matrix`
and `Prior over Hidden States` separately from disposable copies and replay
each addition against every declaration.
They also check that a second normalized occurrence on either the same
record or another record leaves the affected label unresolved.
