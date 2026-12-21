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
| No | No | `LikelihoodMatrix` | Keep the annotation unresolved. Proximity to a known term is insufficient. |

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
assert len(set(bridge.values())) == printed["GNN_TARGET_COUNT"]
print("distinct IDs", len(set(bridge.values())))
```

The shared ID for `Preference` and `Preferences` explains why the number of
resolved labels exceeds the number of distinct targets. Count declarations
when measuring parser vocabulary coverage. Count IDs when measuring the
number of ontology records reached. Neither count measures semantic accuracy.
For an example of model-specific interpretation, follow the
[finite decision annotations](finite-decision-annotations.md).

## What would a likelihood alias change?

The [source entry for likelihood](../../ontology.source.json) describes a
conditional probability or density. Its secondary definition explains how a
discrete observation model can represent this law as a matrix. Only
`LikelihoodMapping` currently resolves to `term-likelihood`, through the
alias `Likelihood Mapping`. A model can supply a valid conditional table and
still have a null identifier for `LikelihoodMatrix`.

The [GNN v6.0.0 vocabulary](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/574a43ed25670d52e1e6c0a8418ab25cb2f47041/src/gnn/ontology/act_inf_ontology_terms.json)
gives both labels the same description. The bridge matches spellings.
At model lookup time the [GNN resolver](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/574a43ed25670d52e1e6c0a8418ab25cb2f47041/src/gnn/ontology/bridge.py)
folds case and looks up a declared label. It preserves spaces, so a source
alias can be absent from the declared vocabulary.

Run `./run.sh gnn` to repeat the [parser and resolver test](../../tests/gnn_midpoints.py).
It holds the [two-state sensor](../../GNN/reflect-2.gnn.md) fixed and varies
only the annotation in memory. The local bridge and GNN's pinned copy
give these results.

| Annotation | GNN lookup | Stable ID |
| --- | --- | --- |
| `A=LikelihoodMapping` | `resolved` | `term-likelihood` |
| `A=LikelihoodMatrix` | `unresolved` | `null` |
| `A=Likelihood Mapping` | `not_declared` | `null` |

The following [gnn-models snapshot](https://github.com/ActiveInferenceInstitute/gnn-models/tree/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data)
illustrates the distinction. Its records pin the
[reviewed bridge](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/blob/ad808b12d51ec990227d52c528f62db36dfd54bc/GNN/act_inf_ontology_terms.json)
with SHA-256 `a63f6ab25d8f3ba8fb7922913ad9a39e02949ba09329ff8113381bb35c57a2e0`.
Each annotation in this table has an unresolved entry there.

| Model record | Annotation | Shape, outcomes first | Conditional distributions |
| --- | --- | --- | ---: |
| [Two-state](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/records/two_state_bistable.json) | `A=LikelihoodMatrix` | 2 × 2 | 2 |
| [Simple MDP](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/records/simple_mdp.json) | `A=LikelihoodMatrix` | 4 × 4 | 4 |
| [Controlled observation](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/controlled/controlled_observation.record.json) | `A=LikelihoodMatrix` | 3 × 2 | 2 |
| [Factorized posterior](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/records/factorized_posterior.json) | `A_m0=LikelihoodMatrixModality0` | 3 × 4 × 2 | 8 |
| Same factorized posterior | `A_m1=LikelihoodMatrixModality1` | 2 × 4 | 4 |

For each record compare `model.ontology` with
`ontology_resolution.labels`. Check `model.variables` for dimensions and
`model.parameters` for values. Fix all indices after the first and sum over
the first axis. Every such column in these examples has nonnegative entries
summing to one. The rectangular table makes the choice of axis visible.
These checks establish properties of the supplied numbers. They do not
decide whether the concept and its representation deserve a shared ID.

For example, the [bistable model](https://github.com/ActiveInferenceInstitute/gnn-models/blob/881e26c4c7ce59e913391928ea7d8d5cb12bfed8/src/gnn_models/data/models/two_state_bistable.md)
sets `A=LikelihoodMatrix`. With zero-based indices, column 0 gives
`p(o | s=0) = (0.8, 0.2)`. Fixing observation 0 instead gives the
likelihood across states in row 0. The two vectors happen to agree here
because this table is symmetric. In the controlled observation example,
column 0 is `(0.6, 0.3, 0.1)` and row 0 is `(0.6, 0.1)`. The likelihood
need not sum to one across states. A continuous observation can have a
likelihood density without a finite outcome table. A global alias would
apply to every use of the label, regardless of the model's axes or domain.

## Preview one alias before a vocabulary review

Run these independent proposals against the checked release. Both commands
print JSON to standard output and leave the source and exports untouched.

```bash
python3 -m scripts.preview_gnn_alias term-likelihood "Likelihood Matrix"
python3 -m scripts.preview_gnn_alias term-likelihood "Likelihood-Mapping"
```

| Proposed spelling | Existing occurrence | Changed label | Unique matches among 64 declarations |
| --- | --- | --- | --- |
| `Likelihood Matrix` | None | `LikelihoodMatrix` gains `term-likelihood` | 15 → 16 |
| `Likelihood-Mapping` | `Likelihood Mapping` on the same term | `LikelihoodMapping` loses its unique match | 15 → 14 |

Review `changes` for both the previous and proposed IDs. Inspect
`existingOccurrences` even if the total is unchanged. A spelling can collide
with an ontology name that the reviewed GNN vocabulary never declares.
The preview rejects stale exports, an unknown target and proposals that
violate the source rules. Its three input digests let reviewers repeat the
comparison against the same files. The result covers declared labels only.
Review model semantics and downstream pins separately before adoption.

The [bridge tests](../../tests/test_ontology.py) generate disposable exports
with a trial alias. Adding just `Likelihood Matrix` to the likelihood term
would resolve one extra declared label. Rebuilding these four records with
that hypothetical bridge would affect the first three annotations. Suffixes
such as `Modality0` remain significant. A second occurrence such as
`Likelihood-Matrix` makes the label ambiguous even on the same term.

[The vocabulary decision](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/issues/54)
remains open. Preserve the null IDs until review. If curators approve a
change, regenerate the ontology and bridge, compare every declared entry,
then separately review downstream pin and digest updates and rebuild the
model records. A source edit here cannot change an existing pinned record.
