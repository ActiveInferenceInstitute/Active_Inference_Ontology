# Choosing experiments with a limited number of control sequences

A technician can prepare two complete sequences of button presses and
select the later presses after seeing earlier readings. How much can
that flexibility improve a final decision between two machines?

The [fixed versus adaptive comparison](adaptive-experiments.md) counts
all sequences a deterministic controller might induce. Here we impose
a tighter limit on the number of distinct sequences and allow unequal
prior probabilities. First we give a bound for arbitrary finite controlled
models. We then construct an optimal controller for a particular class
of cue experiments. Neither result needs a fitted model or a simulator.

## Measure improvement over the prior decision

Use the same finite horizon and public-history convention as in the
[controlled kernel test](trace-equivalence.md). Both models face the same
deterministic controller. The observer knows that controller and sees
all the reports. Write $P$ and $Q$ for the two resulting record laws.
Name the less probable model first, with prior $p\le 1/2$. A wrong
terminal identification costs one and a correct one costs zero.

Before taking data the best accuracy is $1-p$. On record $y$ choose
the first model when $pP(y)>(1-p)Q(y)$. Summing the larger joint
probability at each record gives the improvement over that baseline,

$$
A_p(P,Q)=\sum_y [pP(y)-(1-p)Q(y)]_+,\qquad [x]_+=\max(x,0).
$$

Every term is nonnegative and their sum is at most $p$. At equal priors
the improvement equals half the total variation. For unequal priors,
total variation alone generally cannot give the improvement. For example,
take $p=1/4$. With $P=(1,0)$ and $Q=(1/2,1/2)$ the gain is zero.
With the two distributions exchanged the gain is $1/8$. The total
variation is $1/2$ in both cases.

## A bound for any pair of finite controlled models

Let $B_p$ denote the largest improvement among fixed action sequences.
Suppose the controller can produce at most $M\ge1$ distinct complete
action sequences over all report histories. It may still choose at
each time based on what has already happened.

$$
A_p(P,Q)\ \le\ \min\{p,\ M B_p\}.
$$

To prove this, partition the records by the complete sequence the
controller would use on each one. Within each part the record probability
under either model equals the probability under that fixed intervention.
This follows by multiplying successive controlled kernels along the
record. The contribution from a part is bounded by the improvement on
the entire record space under that fixed intervention, since discarded
terms are nonnegative. Summing over at most $M$ parts proves the result.
The cap $p$ follows from perfect identification. This argument evaluates
a single controller shared by both models. Choosing a controller after
learning the true model would change the experiment.

The budget counts distinct *complete action strings* across histories.
It does not count controller states, internal memory bits, or the total
number of nodes of the decision tree. A probabilistic mixture of eligible
trees, selected by a seed independent of the machine, cannot beat the
best eligible deterministic tree. Revealing the seed gives an average
of their accuracies and withholding it cannot increase accuracy.

## An exact optimum for correlated cues

Let the first $h-1$ reports form a cue string with any **common,
action-independent joint distribution** $w$. Dependence between cue
positions is allowed. The first control has no effect. Every later
button can reproduce any cue. The left machine prints zero at the last
step. The right prints one exactly when all the buttons after the first
have matched their preceding cue. Both keep generating cues after an
error. The observer retains all cues.

List the positive string probabilities in decreasing order
$w_{(1)},\dots,w_{(n)}$. The maximum probability of identifying the
machine correctly under the budget is

$$
1-p+p\sum_{i=1}^{\min(M,n)} w_{(i)}.
$$

**Upper bound.** A matching history needs its own complete response
string. Distinct matching histories need different strings. At most
$M$ histories can therefore end in disjoint terminal reports. On
every other history the records coincide and the best decision uses
the prior. The largest possible mass of a matching set is the sum shown.

**Attainment with causal decisions.** Keep the most probable strings,
breaking ties lexicographically. At each cue, if any retained string
extends the observed prefix, echo the cue. At the first failed extension,
choose a retained string matching the previous prefix and follow its
remaining buttons, including the current one. Such a string exists by
construction. This policy never produces a string outside the retained
set, never needs to read a future cue and succeeds on every retained
string. When $h=1$ the empty string is the only possibility.

For a uniform law on $n$ strings the gain is $p\min(1,M/n)$ and
$B_p=p/n$. The general bound is attained for every budget. Under a
nonuniform law that bound can be loose. For instance the four strings
00, 01, 10 and 11 may have probabilities 0.4, 0.3, 0.2 and 0.1. With
prior 0.8 for the left machine, the smaller prior is 0.2.

| Permitted sequences | Mass matched | Gain in accuracy | Accuracy |
|---:|---:|---:|---:|
| 1 | 0.4 | 0.08 | 0.88 |
| 2 | 0.7 | 0.14 | 0.94 |
| 3 | 0.9 | 0.18 | 0.98 |
| 4 | 1.0 | 0.20 | 1.00 |

The second sequence adds six percentage points. The fourth adds two.
For two sequences the general upper bound on accuracy is 0.96. The
construction identifies the tighter attainable value 0.94.

## Reproduction and scope

Run these commands from the repository root using Python's standard library.

```sh
python3 -m scripts.control_budget
python3 -m unittest tests.test_control_budget
```

The [solver](../../scripts/control_budget.py) takes the prior for the
left machine in either order, with rational or integer probabilities.
Its input is an explicit joint law. Even a short alphabet can produce
exponentially many strings. The [independent enumeration](../../tests/test_control_budget.py)
tests all 128 depth-three binary decision trees under four joint laws
and five priors at each budget. It checks terminal decisions by taking
the maximum joint probability at each record. The broader bound is a
mathematical argument above. The finite enumeration tests the implementation.

The utility is terminal identification accuracy. Substituting a
[free energy functional](free-energy-functionals.md), charging for
actions, or letting buttons influence future cue probabilities changes
the optimization problem. The more general partition bound still applies
to terminal identification with controlled kernels. The most-probable-string
construction depends on the cue assumptions.
