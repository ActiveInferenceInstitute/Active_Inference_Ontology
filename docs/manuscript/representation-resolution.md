# How state resolution affects observation sequences and three free energy functionals

**Mathematical supplement to the ontology data descriptor.** This independent
analysis extends the [discussion of model annotations](05_discussion.md).
It uses the published vocabulary and leaves the archived edition unchanged.

A smaller latent space can reproduce an entire one-step observation law and
change an agent's policy score. We study two questions separately. How far
can a controlled observation sequence move under a finite approximation?
Which terms in a free energy decomposition survive grouping hidden states?
A reflecting sensor permits exact comparison with a continuous latent variable.

## Agreement under feedback

Let $i$ be a fine state and $z=f(i)$ its assigned coarse state. An experimenter
chooses an action from the public history, then receives a report. For finite
laws write $\operatorname{TV}(p,q)=\frac12\sum_j|p_j-q_j|$.
Write $T_{i,a}$ and $S_{z,a}$ for the joint laws of a report and a successor
in the two models. Push the fine successor through $f$, leaving reports
unchanged. For initial laws $p$ and $q$ define

$$
d_0=\operatorname{TV}(f_*p,q),\qquad
e=\max_{i,a}\operatorname{TV}((\mathrm{id},f)_*T_{i,a},S_{f(i),a}).
$$

For a common controller and $h\ge1$, the total variation of the two
report laws is at most $1-(1-d_0)(1-e)^h$. This controlled form uses
the same overlap idea as [Bian and Abate, theorem 4](https://arxiv.org/abs/1701.04547)
for labelled Markov chains. Here both the successor cell and the emitted
report enter the same one-step comparison.

**Proof.** Match initial cell masses by their pointwise minimum. This
preserves $1-d_0$ mass. On a matched history the controller chooses the
same action. Couple its private randomization identically if necessary.
Match the report and next cell by their common mass, then sample a fine
successor from the corresponding conditional law. At least $1-e$ of the
matched mass survives each step. Complete both marginals arbitrarily on
the residual mass. For any report event the probability difference is
bounded by the probability that the two records disagree. This proves
the claim. Zero steps always give the same empty record.

**State-dependent refinement.** At the last step only the report must
match. For each fine state use the smallest report overlap across actions.
If $v_j$ is a continuation guarantee, for each fixed state, action and
report let $b_j$ be the fine successor masses and $c_z$ the coarse ones.
The retained contribution is

$$
\max_{w}\sum_j w_jv_j,\qquad
0\le w_j\le b_j,\quad \sum_{j:f(j)=z}w_j\le c_z .
$$

Within each cell allocate mass in decreasing $v_j$ order. Moving mass
from a lower to a higher value cannot decrease the objective. Sum over
reports, take the minimum over actions and repeat backwards. Apply the
same allocation to the initial laws. One minus the result bounds TV.
Each continuation retains at least the global minimum used in the first
proof, so the refined bound is no larger. Its computation requires no
tree of observation histories. A loose bound can remain positive even
for identical report laws.

## Measuring the effect of discretizing a continuous sensor

Draw $X$ uniformly on $[0,1]$ once. Each action holds the probability or
reflects it by $x\mapsto1-x$, then emits an independent Bernoulli sample
conditional on the state. For any deterministic feedback rule, flipping
the output at odd cumulative reflection parity gives a bijection from
report histories to ordinary Bernoulli strings with parameter $X$.
It preserves TV. With private randomization, condition on the seed to
obtain the same upper bound. A fixed hold rule attains it.

Use $N$ midpoints $c_i=(i+1/2)/N$, $0\le i<N$. For a string of length
$h$ with $k$ successes, the continuous mixture assigns mass
$\int_0^1 x^k(1-x)^{h-k}dx=k!(h-k)!/(h+1)!$ by integration by parts.
Every count class therefore has mass $1/(h+1)$. The exact TV is

$$
D_{N,h}=\frac12\sum_{k=0}^h
\left|\frac{1}{h+1}
-\frac{\binom{h}{k}}{N}\sum_{i=0}^{N-1} c_i^k(1-c_i)^{h-k}\right|.
$$

**Coupling bound.** Compare the continuous success probability and its
midpoint against the same independent uniform draws. Their absolute
difference is uniform on $[0,r]$, $r=1/(2N)$. Conditional on a difference
$t$, the probability of avoiding any disagreement is $(1-t)^h$.
Consequently $D_{N,h}\le1-[1-(1-r)^{h+1}]/[r(h+1)]$.

**Quadratic bound.** Write $P(x)=(1-x,x)^{\otimes h}$ for the full word law.
Its second derivative has $h(h-1)$ terms, each with two factors
$(-1,1)$ and all remaining factors probability vectors. The sum of absolute
values of each term is four. Taylor expand about the midpoint of each
cell. The linear term averages to zero. The remainder has 1-norm at most
$2h(h-1)(x-c_i)^2$. Averaging the square gives $1/(12N^2)$. Dividing
the norm by two yields

$$
D_{N,h}\le\frac{h(h-1)}{12N^2}.
$$

At $h=2$ the difference in second moments is the within-cell variance
$1/(12N^2)$. The strings 00 and 11 each gain that mass in the continuous
law and 01 and 10 each lose it. The bound is exact. The argument uses
cell symmetry, a shared persistent draw and the specific smooth sensor.
It gives no general quadratic rate for thresholded or drifting processes.

## Grouping states in a finite free energy calculation

Use [the paper's finite cost convention](../integration/free-energy-functionals.md)
following [Parr and Friston, sections 2–3](https://doi.org/10.1007/s00422-019-00805-w).
Let $J_i=p(i,o)$ be observed joint mass, $q_i$ the recognition law,
$r_i>0$ the future prediction, $A_i$ the outcome channel and $c>0$
normalized preferences. Require $q$ to be supported on $J$. Use a
single policy of unit weight, a single future step and natural logarithms.

Denote cell totals by bars, and let $z=f(i)$. Pool the future channel under
the prediction. Lift a trial cell law $v$ using the same within-cell proportions.

$$
\bar A_z=\frac{\sum_{i:f(i)=z}r_i A_i}{\bar r_z},\qquad
u_i=v_z\,r_i/\bar r_z.
$$

For law $b$ set $m_b=\sum_i b_i A_i$ and
$G(b)=D_{\mathrm{KL}}(m_b\Vert c)+\sum_i b_i H(A_i)$.
The observed, predictive and generalized costs are
$F=\sum_i q_i\log(q_i/J_i)$, $G(r)$ and
$\mathcal F=F+D_{\mathrm{KL}}(u\Vert r)+G(u)$ respectively.
Define two within-cell contributions

$$
R=\sum_{i:q_i>0} q_i\log\frac{q_i\bar J_{f(i)}}{J_i\bar q_{f(i)}},
\qquad I_b=\sum_i b_iD_{\mathrm{KL}}(A_i\Vert\bar A_{f(i)}).
$$

**Projection identities.** With $\Delta$ denoting coarse minus fine,
the changes are $\Delta F=-R$, $\Delta G=I_r$ and
$\Delta\mathcal F=I_u-R$.

**Proof.** Grouping the log ratio in $F$ leaves $R$ as the conditional
recognition divergence from the observed posterior within each cell,
weighted by the recognition cell masses. The pooled channel preserves
$m_r$ and $m_u$, so both outcome risks are unchanged. Within each cell,
expanding the logarithm in $I_b$ gives the entropy of the mixture minus
the mean entropy, weighted by the cell mass, for $b=r$ or $u$. Finally
$u_i/r_i=v_z/\bar r_z$ wherever $u_i>0$. State complexity therefore
agrees at both resolutions. The two information terms and $R$ are
nonnegative. Their difference can have either sign.

For the four-to-two cell example, one independent future draw and an
observed success, exact recognition gives $\Delta\mathcal F=0.043168$
nats. Uniform recognition gives $-0.035795$ nats. These are costs at
specified beliefs. Optimizing over beliefs or changing the conditional
candidate within a cell requires a separate calculation.

## Reproduction and scope

The [experiment guide](../integration/trace-approximation.md) connects the
two GNN representations to the finite kernels and the exact continuous
calculation. The [projection guide](../integration/functional-projection.md)
defines the inputs and machine-readable outputs. The two experiments use
different time assumptions. The trace experiment retains the latent draw.
The objective comparison resets it independently before the future step.
