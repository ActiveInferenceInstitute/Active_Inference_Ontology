# When is it worth choosing the next measurement after a report?

Two instruments print a fair binary cue. On the next turn, press the
button named by that cue. The first instrument always reports zero.
The second reports one if the button matches and zero otherwise. A fixed
button misses the opportunity half the time. A controller that sees the
cue always distinguishes the instruments.

The [trace equivalence test](trace-equivalence.md) asks whether **any**
finite experiment can distinguish a pair of models. This guide asks how
reliably one can do it **within a given number of steps**. Both use the
same row priors and joint state/report kernels. Controls precede reports.
A policy observes only the public history.

## What the numbers measure

For two candidate models with equal prior probability, let $P$ and $Q$
denote the two resulting laws of the report record. Total variation is
$V(P,Q)=\frac12\sum_y |P(y)-Q(y)|$. A decision rule that chooses the
more likely model for each record succeeds with probability $(1+V)/2$.
This follows from summing $\max(P(y),Q(y))/2$ over the records.

| Strategy for two steps | Total variation | Best identification probability |
|---|---:|---:|
| Choose a fixed second button | 1/2 | 3/4 |
| Follow the first cue | 1 | 1 |

Randomization cannot improve the optimum. Reveal the policy's independent
random seed to the observer. Conditional on that seed the policy is
deterministic. The average performance of these deterministic trees cannot
exceed that of the best tree. With a deterministic policy, public actions
can be reconstructed from the reports.

## Preserve the likelihoods on the two branches

Start with two row distributions $u,v$, each of mass one. After a common
history these rows become **unnormalized** latent masses. The row sums
give the two probabilities of that history. When one model assigns zero
mass, retain its zero row. Normalizing each side would erase evidence.

For $t$ remaining steps the optimum continuation contribution satisfies

$$
\begin{aligned}
D_0(u,v)&=\tfrac12\left|\sum_i u_i-\sum_j v_j\right|,\\
D_t(u,v)&=\max_a\sum_y
 D_{t-1}\left(uT^L_{a,y}, vT^R_{a,y}\right).
\end{aligned}
$$

Choose one action at the current node. Each ensuing report selects its
own optimal continuation. The leaf contributions add because the
complete paths are disjoint. This proves the recurrence by induction.
Maximizing separately for each **current** report would let the
controller see the future.

## Share work across fixed experiments

For a fixed sequence, one action must apply to all reports at the same
depth. Collect the pairs $(u,v)$ reached under a common control prefix
and record how many report histories lead to each pair. This multiset
is the frontier. Applying an action replaces each pair with one successor
pair per report. Each successor inherits the parent's multiplicity.
Combine counts whenever the new pairs are exactly equal.

At the horizon, sum each pair's leaf contribution times its count. This
equals the sum over all records because the records partition by their
paired rows. At earlier depths, equal frontiers have identical successor
frontiers for every action. They therefore have the same optimal suffix
and value by induction. The planner reuses that suffix at the same
remaining depth. It chooses the first action in sorted order on ties,
preserving the lexicographically first maximizing control word.

For example, let two reports each produce the same scalar mass pair
$(1/4,0)$, and a third produce $(1/2,1)$. The variation at this step is
$2(1/8)+1/4=1/2$. Counting the first pair just once gives the wrong answer.
For feedback, each report retains its own branch even when several branches
share the same continuation. Both searches reuse exact one-step updates
within a call. Replay recomputes the updates independently.

## A sharp finite-horizon bound

Let $B_h$ be the best total variation among fixed control sequences
and $D_h$ the best among deterministic feedback policies evaluated at
the initial rows. Let $k$ be the smaller of the action and report
alphabet sizes. For $h\ge 1$,

$$
B_h\le D_h\le\min\{1,k^{h-1}B_h\}.
$$

**Proof.** Fixed controls form a subset of the trees. The root action
is fixed in any deterministic tree. Hence at most $|\mathcal A|^{h-1}$
different control words occur. The first $h-1$ reports determine the
whole control word, so there are also at most $|\mathcal Y|^{h-1}$ such
words. Partition the report records by their induced control word.
On each part, the two record probabilities are exactly those under that
fixed intervention. The sum of absolute differences over a part is at
most the sum over *all* records under that intervention. Divide by two
and sum the bounds. Total variation never exceeds one.

**Attainment.** With $k\ge 2$ labels, emit $h-1$ independent uniform cues.
The first action is immaterial. Each subsequent action should repeat
the preceding cue. Keep emitting fair cues even after a mistake. On the
last report the left model emits zero. The right model emits one exactly
when all responses were correct. Otherwise it emits zero. A fixed control
word succeeds on just one of $k^{h-1}$ equiprobable cue strings. For that
string the two final outcomes are disjoint. Thus $B_h=k^{1-h}$ and the
feedback policy achieves $D_h=1$. For a single step the terminal reports
already distinguish the models.

For three labels and three steps the gap in total variation is a factor
of nine. The identification probabilities are $5/9$ and one. The
factor of nine applies to the variation, **not** to accuracy.

## Reproduce and challenge the calculation

```sh
python3 -m scripts.experiment_design
python3 -m unittest discover -s tests -p test_experiment_design.py
```

The [planner](../../scripts/experiment_design.py) returns a best fixed word
and an explicit policy tree. Its replay checks the depth and requires
exactly one continuation per public report. It uses exact fractions and
memoizes repeated subproblems. The worst case still grows exponentially.
The [tests](../../tests/test_experiment_design.py) compare the result
against all 128 binary policies of depth three for each model pair.
They also check the sharp examples and replay malformed plans.

This experiment distinguishes **models**. It uses an equal-prior terminal
decision loss. A [free-energy functional](free-energy-functionals.md)
makes additional commitments about preferred outcomes, hidden variables
and the candidate family. The objectives can give different experimental
designs. For a related asymptotic setting, see Nitinawarat, Atia and
Veeravalli, [Controlled Sensing for Multihypothesis Testing](https://arxiv.org/abs/1205.0858).
The construction here has memory, a clock in the hidden state, and a
fixed finite horizon. Its proof uses the partition above.

The [control budget result](control-budget.md) gives a bound for unequal priors and an exact solution for correlated cues.
