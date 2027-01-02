# How much can a smaller model change the experiment?

A technician replaces a four-state instrument model with a two-state model.
Either one gives a fair first bit. Does software choosing the second control
after reading the first bit gain any ability to tell the models apart?

## Try the two representations

Read the [two-state](../../GNN/reflect-2.gnn.md) and
[four-state](../../GNN/reflect-4.gnn.md) specifications side by side.
Both use control 0 to hold, control 1 to reflect the state about the midpoint,
then emit failure (0) or success (1). The initial probability of success is
uniform on the cell midpoints. Each reading uses fresh noise. The hidden
probability persists except for reflections.

Run the [exact calculation](../../scripts/trace_approximation.py) with Python
3.11 or later. The first two commands use the standard library. The last
command installs the reviewed parser and runs the [native checks](../../tests/gnn_midpoints.py).

```bash
python3 -m scripts.trace_approximation
python3 -m unittest tests.test_trace_approximation -v
./run.sh gnn
```

The shortest witness is a pair of holds with a zero after each action.
Its probabilities are $21/64$ and $5/16$.
The event that the two reports agree collects both positive differences.
It gives a total variation distance of $1/32$. With equal prior odds the
best identification accuracy is therefore $33/64$.

| Steps | Best fixed TV | Best feedback TV | Uniform upper bound |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 1/8 |
| 2 | 1/32 | 1/32 | 15/64 |
| 3 | 3/64 | 3/64 | 169/512 |

Reflection cannot increase the distance in this example. Given any common
deterministic controller, undo the accumulated flips on each reported bit.
The map on observed histories is invertible, because at each prefix the
next control is known. The transformed law is the repeated hold experiment.
The [adaptive design guide](adaptive-experiments.md) gives experiments
where the feedback advantage is strict.

## Compare another pair

Use the row kernels from the [exact comparison](trace-equivalence.md).
Map each fine state to one coarse index, starting from zero. For four
ordered states and two cells the map is `(0, 0, 1, 1)`. Controls, report
symbols, units and the observation clock must agree across implementations.

```python
from scripts.trace_approximation import bound, grid, midpoint

fine, coarse = grid(4), grid(2)
print(bound(fine, coarse, (0, 0, 1, 1), 2))
print(midpoint(4, 2))
```

`bound` returns exact rational quantities. `initial` is the discrepancy between
the projected and coarse initial laws. `local` is the worst one-step discrepancy
in the **joint** law of report and next cell. `uniform` bounds the record
distance using those two numbers. `refined` carries a separate future
guarantee for each fine state. At zero steps both record bounds are zero.

An upper bound below a chosen tolerance certifies agreement for all common
public-history controllers at that horizon. A large bound can be inconclusive.
Use [exact witness search](trace-equivalence.md) to test equality for every
finite horizon or [optimize an experiment](adaptive-experiments.md) to obtain
a realizable separation. Neither a positive bound nor a small one-step error
alone supplies such a witness.

## Compare a grid with a continuum

`midpoint(n, h)` compares an $n$-cell midpoint model with one uniformly drawn
continuous probability of success. It returns the exact TV, a coupling bound
and a curvature bound. Both bounds apply to this particular sensor and its
reflection controls. Use the smaller bound. The curvature expression can exceed
one for long horizons. For two readings the exact TV is $1/(6n^2)$, so 4 cells
give $1/96$ and 16 cells give $1/1536$.

For an exact comparison at longer horizons, group records by their count
$k$ of successes. The continuous model assigns each count probability
$1/(h+1)$. All grid count probabilities have common denominator
$S=n(2n)^h$. The numerator of count $k$ is

$$
N_k=\binom{h}{k}\sum_{i=0}^{n-1}(2i+1)^k(2n-2i-1)^{h-k}.
$$

Reflecting the grid permutes its points and gives $N_k=N_{h-k}$. The
implementation computes only $k\leq\lfloor h/2\rfloor$, doubles paired
contributions and counts the middle class once for even $h$. It sums
$|S-(h+1)N_k|$ with those multiplicities and divides by $2(h+1)S$ once.
This avoids reducing intermediate fractions and preserves exact TV.

The [mathematical supplement](../manuscript/representation-resolution.md)
proves the bounds and specifies when to use them. The
[functional projection](functional-projection.md) explains why a small
record discrepancy cannot justify exchanging all three cost functions.
