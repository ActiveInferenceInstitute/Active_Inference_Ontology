# Comparing state-space models across implementations

An observation can have the same ontology ID in two programs even when the
programs predict different data. Follow the distribution through one time
step before comparing objectives. The [ontology export](../../ontology.json)
supplies the IDs. The [GNN declarations](../../GNN/declared-labels.json)
and [bridge](../../GNN/act_inf_ontology_terms.json) establish which labels
resolve at the [reviewed revision](../../.github/gnn-pin.json).

To compare entire sequences, [convert these columns into joint kernels](trace-equivalence.md) and test all finite histories.

## Specify the variables

Record the state domain with `term-state-space`, `term-discrete-state-space`
or `term-continuous-state-space`. These IDs can accompany an exchange even
when the pinned parser lacks a matching declaration. For a finite model,
let $n$ be the number of states and $k$ the number of outcomes. In the
following convention, distributions are column vectors.

| Object | GNN label | Stable ID | Check before comparing |
| --- | --- | --- | --- |
| Hidden state | `HiddenState` | `term-hidden-state` | Order, factorization, support and units |
| Observation | `Observation` | `term-observation` | Outcome order, sample time and missing-data mask |
| Initial law | `Prior` | `term-prior` | State distribution before the first observation |
| Sensor | `LikelihoodMapping` | `term-likelihood` | $A[o,s]=p(o\mid s)$ has shape $k\times n$ |
| Dynamics | `TransitionMatrix` | `term-transition` | $B_a[s',s]=p(s'\mid s,a)$ has shape $n\times n$ |
| Policy | `Policy` | `term-policy` | Actions, time horizon and conditioning history |
| Outcome preference | `Preference` | `term-preference` | Probability, log probability or unnormalized utility |

For each fixed action, every column of $B_a$ sums to one, as does each
column of $A$. If a native implementation stores one outcome law per row
of its sensor, transpose $A$ when calling it. A square matrix can conceal
this mistake. The [finite example](../../scripts/free_energy_example.py)
uses the row convention. Its identity sensor is unchanged by a transpose.

## Check an asymmetric sensor

Take a predicted state law $r=(1/2,1/2)^T$ and an observation model

$$
A=\begin{pmatrix}0.9&0.2\\0.1&0.8\end{pmatrix}.
$$

The first outcome has probability $0.55$. Its joint masses with the two
states are $0.45$ and $0.10$, yielding posterior $(9/11,2/11)^T$. Run
this check from the repository root with Python 3.

```python
from math import isclose, log
from scripts.free_energy_example import expected, variational

A = ((0.9, 0.2), (0.1, 0.8))
r = (0.5, 0.5)
joint = tuple(likelihood * mass for likelihood, mass in zip(A[0], r))
evidence = sum(joint)
q = tuple(x / evidence for x in joint)
assert isclose(evidence, 0.55)
assert all(isclose(x, y) for x, y in zip(q, (9 / 11, 2 / 11)))
assert isclose(variational(q, joint), -log(evidence))
sensor_by_state = tuple(zip(*A))
preference = (0.75, 0.25)
risk = 0.55 * log(0.55 / 0.75) + 0.45 * log(0.45 / 0.25)
ambiguity = -sum(p * log(p) for row in sensor_by_state for p in row) / 2
assert isclose(expected(r, sensor_by_state, preference), risk + ambiguity)
```

If $r$ already describes the observation time, update it directly. For the
next forecast after observing this outcome and choosing action $a$, use
$B_a q$. Applying $B_a$ to $r$ instead discards the observation.

## Change the model family

The same comparisons extend beyond finite tables. See
[Särkkä and Svensson (2023)](https://doi.org/10.1017/9781108917407)
for prediction, filtering and smoothing under different assumptions.

- **Linear Gaussian.** With prior $x\sim N(0,1)$ and observation
  $y=x+\epsilon$ for independent $\epsilon\sim N(0,1)$, the posterior
  mean is $y/2$ and variance is $1/2$. Compare both moments and report
  the units. A density can exceed one, so the discrete cost check in the
  finite example does not apply to continuous likelihoods.
- **Switching or hierarchical.** Specify the joint law of regime and state,
  the times at which regimes switch and which factors condition each sensor.
  Matching component marginals can hide incompatible dependence.
- **Nonlinear or sampled.** Compare predicted observations in common units.
  Record the time step, process noise, approximation family, random seeds,
  error metric and uncertainty. Compare filtering with filtering. A smoother
  also sees later observations.

## Identify the score

Choose the [free energy functional](free-energy-functionals.md) separately
from the state domain. For the observed term, preserve the evidence factor
in the joint masses. For a policy forecast, record the predictive law. For
generalized free energy, report the candidate law, its divergence from the
forecast, the observed contribution and any policy divergence.

The [manuscript derivation](../manuscript/05_discussion.md) shows why the
candidate matters. An uninformative sensor leaves the forecast optimal for
the future term. An identity sensor with positive, unequal forecast and
preference laws admits a lower cost at their normalized geometric mean.
The score can therefore move in either direction when the candidate changes.
A shared term ID alone cannot settle whether two implementations agree.
