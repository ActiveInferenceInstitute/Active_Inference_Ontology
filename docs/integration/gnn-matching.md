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
