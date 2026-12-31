# Three free energy functionals

A model can explain an observed outcome, compare future policies, or infer
beliefs about future outcomes. Keep the three objectives distinct, even
when two scores happen to agree. Join by the published [ontology
ID](../../ontology.json) and record the equation, inputs, time horizon,
policy weights, sign and support convention separately.

| Functional | Published ID | Annotation label at the [GNN pin](../../.github/gnn-pin.json) |
| --- | --- | --- |
| Variational free energy (VFE) | `term-variational-free-energy` | `VariationalFreeEnergy` |
| Expected free energy (EFE) | `term-expected-free-energy` | `ExpectedFreeEnergy` |
| Generalized free energy (GFE) | `term-generalized-free-energy` | Absent from the pinned declarations |

Use the GFE ID in a separate model record when exchanging data with the
pinned reader. The [bridge](../../GNN/act_inf_ontology_terms.json) publishes
the term but lacks a declared `GeneralizedFreeEnergy` binding. Its
`ExpectedFreeEnergyPerPolicy` label is declared and unresolved. Neither
case authorizes a fallback to a different term. Expressing a VFE model in
generalized coordinates (`term-generalized-coordinates`) still leaves its
objective as VFE.

Before comparing scores, [check the state-space conventions](state-space-models.md)
with an asymmetric observation model. The [formal exchange](formal-exchange.md)
provides exact inputs and results for independent replay. The [paper](../manuscript/README.md#cover-and-opening-figures)
places the three scores on page 4 and derives a candidate-dependent bound
in the discussion.

## One policy, one observation and one future step

The following finite example uses the decomposition in
[Parr and Friston (2019), sections 2–3, especially equations 19–20](https://doi.org/10.1007/s00422-019-00805-w).
Scores are costs to minimize, in nats. All logarithms are natural. Terms
with zero weight contribute zero. Positive mass against a zero reference
gives infinite divergence. These conventions matter when comparing utilities
or code that reports a negated score.

The [numerical example](../../scripts/free_energy_example.py) keeps positive
paths through the channel even when multiplying two binary floating-point
masses would round their product to zero. It evaluates log ratios and sums
with 360 decimal digits before returning a floating-point cost. This also
preserves the small residual when the two laws nearly coincide. The
function keeps the supplied masses, so a law accepted within the
normalization tolerance can leave a small signed residual. The observed
cost check allows the same mass deficit of $10^{-12}$ plus rounding of
the two totals. This follows from $x\log(x/y)\ge x-y$ for positive
masses. A sufficiently
small result can round to zero. Use the
[exact products](formal-exchange.md) to establish ties or strict inequalities
in the exchanged cases.

### Variational free energy

Hold the observation $o$ fixed. With trial state belief $q$ and joint
mass $p(s,o)$, the observed contribution is

$$
F(q;o)=\sum_s q(s)\log\frac{q(s)}{p(s,o)}.
$$

For $p(o)>0$, this is $D_{KL}(q\Vert p(s\mid o))-\log p(o)$.
Use a uniform prior and an initial observation with likelihood $1/2$ in
each state. The two joint masses are $(1/4,1/4)$. The exact
posterior is uniform, and $F=\log 2$. Normalizing the joint masses before
evaluating $F$ would discard the surprise of this observation.

### Expected free energy

Let $r$ be the predicted state law under the fixed policy, $A_s$ the
outcome law conditional on state $s$, and $c$ a normalized preferred
outcome law. Write $m_b=\sum_s b(s)A_s$ for the outcomes induced by
a state law $b$. In the risk plus ambiguity convention,

$$
G(r)=D_{KL}(m_r\Vert c)+\sum_s r(s) H(A_s).
$$

Take a transition that resets the state to a uniform law regardless of the
previous state. The sensor reveals the next state exactly. With
$c=(3/4,1/4)$, the ambiguity is zero and $G=\tfrac12\log(4/3)$.
An uninformative fair sensor would have the same predicted outcomes
but add $\log 2$ of ambiguity.

### Generalized free energy

Let $u$ be a candidate future state law. Future outcomes remain unobserved
and have belief $m_u$. Use flat past preferences and the same future
sensor and preferences as above. With a single policy of unit weight,
the policy divergence vanishes. The selected decomposition gives

$$
\mathcal F(q,u)=F(q;o)+D_{KL}(u\Vert r)
  +D_{KL}(m_u\Vert c)+\sum_s u(s)H(A_s).
$$

For several policies, the overall objective in this formulation averages
the conditional scores under the policy belief and adds its KL divergence
from the policy prior. The example evaluates fixed beliefs only.

With $u=r$, the state complexity vanishes and this example gives $F+G(r)$.
With $u=(3/4,1/4)$, the risk vanishes instead. State complexity now
contributes $\tfrac34\log(3/2)+\tfrac14\log(1/2)$. This is a
counterexample to substituting predictive EFE unconditionally into the
[ontology's short description](../../ontology.source.json) of the future term.

| Quantity | Nats, rounded |
| --- | ---: |
| Observed VFE | 0.693147 |
| Predictive EFE | 0.143841 |
| GFE with the predicted state law | 0.836988 |
| GFE with the biased candidate | 0.823959 |

## Reproduce the comparison

Run the [example](../../scripts/free_energy_example.py) from the repository
root with Python 3.11 or later. Its JSON reports the biased candidate for
GFE. The [tests](../../tests/test_free_energy_example.py) check the two
future laws, the closed forms, ambiguous observations and forbidden outcomes.

```bash
python3 scripts/free_energy_example.py
python3 -m unittest tests.test_free_energy_example -v
```

The example uses one outcome distribution per state. Transpose an
outcome-by-state matrix before passing its rows to these functions.

[Group hidden states](functional-projection.md) to test which costs survive a change of resolution.
