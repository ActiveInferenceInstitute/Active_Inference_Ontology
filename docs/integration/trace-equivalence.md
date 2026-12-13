# When do two controlled models predict the same observations?

Take two models that call their sensor `Observation`. A single trial gives
a fair bit in each. If the first reading is zero and the control stays at
`hold`, should the second reading be zero with probability one half or one?
The distinction matters to an experimenter who decides when to reset.

Run the example from the repository root with Python's standard library.

```sh
python3 -m scripts.trace_equivalence
python3 -m unittest discover -s tests -p test_trace_equivalence.py
```

The [implementation](../../scripts/trace_equivalence.py) checks seven
[declarations](../../GNN/declared-labels.json) against the reviewed reader
revision, bridge, and published IDs. The [tests](../../tests/test_trace_equivalence.py)
separately expand hidden paths, replay proofs, and evaluate the two objectives.
This is a mathematical adapter. A native reader still needs to establish
what each index and time stamp means in its own representation.

## Put the two models on the same clock

Use finite states, an initial **row** distribution $p$ and one nonnegative
matrix per control $a$ and report $y$. One step applies the control and
then takes the reading. The joint kernel is

$$
T_{a,y}(i,j)=P(X_{t+1}=j,Y_{t+1}=y\mid X_t=i,\mathrm{do}(a_t=a)),
\qquad \sum_{y,j}T_{a,y}(i,j)=1.
$$

For the **column** convention in [the state-space guide](state-space-models.md),
with transition $B_a[j,i]$ and likelihood $A[y,j]$, pass
$T_{a,y}(i,j)=B_a[j,i]A[y,j]$. If a report depends on the previous state
as well, construct the joint kernel directly. Pass `int` or `Fraction`
entries. Include impossible reports as zero matrices. Match units, clock,
controls and observation labels before testing. A missing report is an
observed symbol only when the model specifies a missingness mechanism.

## Predict, then try to distinguish

| Model | Initial state | On hold | On reset |
|---|---|---|---|
| Coin | One state | Toss a fair coin | Toss a fair coin |
| Fresh | Fair bit | Replace the bit by an independent fair bit and show it | Replace and show |
| Persistent | Fair bit | Show the stored bit | Replace and show |

The coin and fresh model agree for every finite experiment. The replayable
basis consists of the empty experiment and `hold 0`. Their paired rows are
$(1,1/2,1/2)$ and $(1/2,1/2,0)$. The row for `hold 1` is their difference.
After either action each successor is a multiple of one of the two report
rows. The probability difference vanishes throughout that span.

For the coin versus the persistent model, `hold 0, hold 0` has probability
$1/4$ versus $1/2$. No shorter word separates them. Replacing the second
hold by reset restores agreement for that word.

## Why a finite test can cover all lengths

For a word $w$ of action/report pairs, multiply in time order and form
$r_w=(p_L T^L_w,p_R T^R_w)$. Its product with the column
$d=(\mathbf{1}_L,-\mathbf{1}_R)^\top$ is the probability difference.
For each symbol $s$, extension multiplies by the block diagonal matrix
$M_s=\mathrm{diag}(T_s^L,T_s^R)$. Both operations are linear.

1. Start at the empty word. Visit words in order of increasing length,
   breaking ties lexicographically. Return a witness as soon as $r_w d\ne0$.
2. Keep a row if it increases the rational span. Extend only kept rows.
   Every discarded row is a linear combination of earlier ones. Appending
   a common suffix preserves the combination and the earlier ordering.
   A discarded prefix therefore cannot lead to the first distinguishing word.
3. A passing basis spans the initial row, annihilates $d$ and contains
   every one-symbol extension of each basis row in its span. These three
   checks suffice by induction. `verify` recomputes them directly from
   the basis words. For a negative result it checks the two unequal masses.
   The verifier checks the witness, while the search establishes minimality.

With $D=n_L+n_R$, agreeing independent rows lie in a hyperplane of
dimension $D-1$. Every proper prefix of the first distinguishing word
increases the span. A witness, if one exists, has length at most $D-1$.
An $n$-state countdown emitting its first one at step $n$ against a
one-state all-zero source attains the bound. The search examines at most
$1+(D-1)|\mathcal A||\mathcal Y|$ rows. Integer bit lengths can grow.
For large approximate models, a floating-point rank decision needs its own
error analysis.

## From interventions to feedback and free energy

Under a common randomized controller that sees only the recorded history,
multiply each word probability by the same product of action probabilities.
Equality is preserved even for feedback. A policy allowed to inspect private
latent states falls outside this argument. Conditional predictions on
zero-mass histories have no such guarantee.

With uniform outcome preference, both equivalent models have zero outcome
risk. Given the next latent state, their observation entropies are
$\log 2$ and zero nats. Their risk-plus-ambiguity expected free energies
therefore differ, even though exact-posterior variational free energy for
a single zero is $\log 2$ in both. Candidate future beliefs introduce
additional choices in [generalized free energy](free-energy-functionals.md).
Record which latent variable the information term refers to before
transferring a policy score between implementations.

The linear test specializes the [probabilistic automata equivalence
algorithm](https://warwick.ac.uk/fac/sci/dcs/people/andrzej_murawski/papers/cav11.pdf)
to joint controlled kernels. [Predictive state representations](https://mlanthology.org/icml/2003/singh2003icml-learning/)
motivate describing a system through tests of its future behavior.

For unequal models, [design the next measurement](adaptive-experiments.md) to compare a fixed experiment with a controller that sees earlier reports.

[Bound approximation errors](trace-approximation.md) when the exact test finds a distinguishing word.
