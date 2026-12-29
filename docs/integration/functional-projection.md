# Which free energy changes when hidden states are grouped?

Compare a four-state instrument and its two-cell representation.
Both forecast a fair report. The coarser sensor retains less information
about the latent state. The same grouping can improve the fit of a trial
recognition law by discarding within-cell errors.

Run the [projection audit](../../scripts/functional_projection.py)
from the repository root with Python 3.11 or later.

```sh
python3 -m scripts.functional_projection
python3 -m unittest tests.test_functional_projection -v
```

## Reconstruct the example

Start with the [four-state sensor](../../GNN/reflect-4.gnn.md), observe
one success and compute both an exact posterior and a uniform trial law.
For the future step, draw a **fresh independent state** from the same
uniform prior and hold it during the next observation. This explicit reset
separates observed fit from the chosen future model. In the
[persistent experiment](trace-approximation.md) both readings instead share
one draw up to reflection.

Merge adjacent pairs. The predicted cell probabilities are $(1/2,1/2)$.
Set candidate probabilities to $(1/4,3/4)$ and split each according to the
conditional prediction within the cell. Use uniform preferences and a single
policy of unit mass. Each entry is the coarse cost minus the fine cost in nats.

| Trial law for the observation | VFE change | EFE change | GFE change |
| --- | ---: | ---: | ---: |
| Exact posterior | 0 | +0.043168 | +0.043168 |
| Uniform | −0.078963 | +0.043168 | −0.035795 |

The predicted outcome and the candidate outcome each survive this projection
exactly. Changing the recognition law leaves both outcomes fixed. It changes
the observed contribution enough to reverse the sign of the generalized
free energy difference. The [derivation](../manuscript/representation-resolution.md)
identifies the terms responsible.

## Supply another finite model

`project` accepts keyword arguments. Use integers or `fractions.Fraction`
entries for all masses, and a nonnegative integer cell index per fine state.

| Argument | Ordering and meaning |
| --- | --- |
| `joint` | Fine states, joint mass at the observed event. Its sum is the evidence in $(0,1]$. |
| `recognition` | Fine states, trial law supported on that joint slice. |
| `prediction` | Fine states, strictly positive forecast under one policy. |
| `channel` | One normalized row per future state in report order. Transpose a GNN likelihood with report rows. |
| `candidate` | Coarse cells, trial future law. Zero weights are permitted. |
| `preference` | Future reports, strictly positive normalized weights. Convert GNN log preferences first. |
| `cells` | Position $i$ gives the cell of state $i$. Use every index from zero through the last candidate index. |

The [worked script](../../scripts/functional_projection.py) checks the
normalizations exactly. It evaluates the [three costs](free-energy-functionals.md)
at both resolutions and independently calculates the changes from
conditional divergences. Each ratio is a rational number. Repeated ratios
share one logarithm within a model.

The checker uses a local 360-digit decimal context. This leaves room for
cancellation down to the smallest numbers a binary64 display can show.
Before conversion to floats it compares the two ways of calculating
each change with an absolute tolerance of $10^{-330}$ nats. With
`exact=True` it also compares every unrounded sum with the logarithm of
its rational product divided by the recorded denominator. These numerical
checks complement the exact rational calculations.

For example, take a joint slice $(7,4)/2^k$, recognition $(1,0)$ and a
single cell. For every $k \ge 4$ the VFE change is $\log(7/11)$, even
when the absolute scores exceed 8,000 nats. Read `coarse_minus_fine`
directly. Subtracting the displayed absolute values can lose a small
difference or even its sign. Values below the binary64 range can still
round to zero. Use the exact products below to decide signs in small models.

## Read the exchange record

The command prints JSON with schema `active-inference-ontology/functional-projection/v1`.
`objectives` records the published identifiers and the labels available at
`gnn_revision`. GFE retains a null parser label. `convention` identifies
the sign, horizon, policy weight, report order, clock and decomposition.
Each trial contains the input and projected laws as rational strings, the
floating-point `nats` scores, three `within_cell_nats` checks and the
signed `coarse_minus_fine` predictions. Use `fractions.Fraction(text)`
to recover the exact masses.

This interface tests one fixed candidate lift. If the candidate changes
the prediction's within-cell proportions, both its forecast risk and its
state complexity can change. Recompute the full costs in that case.

## Overlapping groups

Use `project_channel` with a stochastic `grouping` row per state in place
of `cells`. It accepts zero predicted state masses when every cell with
positive candidate mass has positive predicted mass. An unused cell
expands to the prediction by convention. The choice has zero weight in
both future scores. The observed experiment may still visit that cell.

For example, hide a fair bit behind a completely independent cell label
and a completely uninformative sensor. The candidate chooses cell zero.

```python
from fractions import Fraction as Q
from scripts.functional_projection import project_channel

fair = (Q(1, 2), Q(1, 2))
result = project_channel(
    joint=(Q(1, 4), Q(1, 4)), recognition=fair, prediction=fair,
    channel=(fair, fair), candidate=(1, 0), preference=fair,
    grouping=(fair, fair), exact=True,
)
assert result["fine"]["candidate"] == ["1/2", "1/2"]
assert result["exact"]["coarse_minus_fine"]["EFE"]["ratio"] == "1"
```

VFE and EFE are unchanged. The coarse candidate pays $\log 2$ nats for
selecting one cell. After expansion, it agrees with the fine prediction
and pays zero. The `state_kl_loss` term therefore adds $\log 2$ to the
coarse GFE. A partition preserves the cell label on expansion and this
term vanishes. See the [exchange equations and controls](formal-exchange.md).
