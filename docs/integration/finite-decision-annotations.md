# Annotate a finite decision model

A sensor produces one of four readings. After seeing a reading, a decision maker
reports A or B and pays one unit if the report differs from the hidden class.
The table contains ten observations. Each cell is the number of times a reading
and a class occurred together.

| Sensor reading | Class A | Class B | Class C |
| --- | ---: | ---: | ---: |
| 0 | 3 | 1 | 0 |
| 1 | 1 | 3 | 0 |
| 2 | 1 | 1 | 0 |
| 3 | 0 | 0 | 0 |

## Which symbols have published mappings?

The following crosswalk uses the release-v5 ontology and the declared GNN
labels at the repository's v6.0.0 parser pin. GNN annotation lines have the
form `variable=label` under `## ActInfOntologyAnnotation`. The key on the
left belongs to the model. Use the reviewed bridge to resolve the label on
the right. [Published export](../../ontology.json) · [GNN bridge](../../GNN/act_inf_ontology_terms.json) · [Parser pin](../../.github/gnn-pin.json)

| Model quantity | Annotation line | Stable ID and meaning in this example |
| --- | --- | --- |
| Hidden class | `s=HiddenState` | `term-hidden-state` identifies the unobserved state A, B, or C. |
| Sensor reading | `o=Observation` | `term-observation` names the reading in the published term's broad sensory-input sense. |
| Class probabilities | `p=Prior` | `term-prior` names the class distribution before seeing the reading. |
| Conditional sensor law | `K=LikelihoodMapping` | `term-likelihood` resolves through the alias `Likelihood Mapping`. Each column gives the distribution of readings for one class. |
| Chosen report | `a=Action` | `term-action` identifies the decision maker's selected response. |

The local bridge also resolves `K=LikelihoodMatrix` to `term-likelihood`.
The matrix stores the conditional probabilities. Fix a reading to obtain
the likelihood across classes. [Compare the two labels and the older GNN pin](gnn-matching.md#why-do-both-likelihood-labels-resolve).
Here `p=PriorOverHiddenStates` also resolves to `term-prior`. It names the
same distribution over A, B and C before the reading. Two spellings for
this one variable still supply a single prior.
[Check what the model must retain](gnn-matching.md#what-does-the-prior-id-identify).
`PosteriorBelief` remains declared and unresolved.
The export independently publishes `term-posterior`. A consumer can use that ID directly
when describing a posterior obtained from a reading. Preserve the null ID
when importing a `PosteriorBelief` annotation through this bridge.
The loss table and its expected value below are specified by the model.
[Declared labels](../../GNN/declared-labels.json) · [Matching rule and record fields](downstream-integration.md#gnn-vocabulary-bridge)

## Reproduce the join and the decision

Run the Python block from the repository root. It uses only the standard
library. The v2 export stores term records in a list. The bridge stores
declared records in an object keyed by GNN label. Its `status` describes the
label match. The export term's `status` describes publication.

```python
import json
from fractions import Fraction
from pathlib import Path

export = json.loads(Path("ontology.json").read_text(encoding="utf-8"))
bridge = json.loads(Path("GNN/act_inf_ontology_terms.json").read_text(encoding="utf-8"))
terms = {record["id"]: record for record in export["terms"]}
annotations = {
    "s": ("HiddenState", "term-hidden-state"),
    "o": ("Observation", "term-observation"),
    "p": ("Prior", "term-prior"),
    "K": ("LikelihoodMapping", "term-likelihood"),
    "a": ("Action", "term-action"),
}
for variable, (label, expected_id) in annotations.items():
    match = bridge["declared"][label]
    assert (match["status"], match["id"]) == ("resolved", expected_id)
    term = terms[match["id"]]
    assert term["status"] == "published" and term["term"] == match["ontologyTerm"]
    print(f"{variable}={label} -> {term['id']}")
assert bridge["declared"]["LikelihoodMatrix"] == bridge["declared"]["LikelihoodMapping"]
assert bridge["declared"]["PriorOverHiddenStates"] == bridge["declared"]["Prior"]
assert bridge["declared"]["PosteriorBelief"] == {
    "id": None, "match": None, "ontologyTerm": None, "status": "unresolved"
}
assert terms["term-posterior"]["term"] == "Posterior"

counts = [(3, 1, 0), (1, 3, 0), (1, 1, 0), (0, 0, 0)]
loss = [(0, 1), (1, 0), (1, 1)]  # truth rows A, B, C; action columns A, B
mass = sum(sum(row) for row in counts)
totals = [sum(column) for column in zip(*counts)]
prior = [Fraction(total, mass) for total in totals]
assert prior == [Fraction(1, 2), Fraction(1, 2), 0]

# Choose reading 3 for the unobserved class C to complete the sensor model.
sensor = [[Fraction(count, totals[s]) if totals[s] else Fraction(o == 3)
           for s, count in enumerate(row)] for o, row in enumerate(counts)]
assert all(sum(column) == 1 for column in zip(*sensor))
assert all(prior[s] * sensor[o][s] == Fraction(count, mass)
           for o, row in enumerate(counts) for s, count in enumerate(row))

actions = range(2)
costs = [[sum(count * loss[s][a] for s, count in enumerate(row))
          for a in actions] for row in counts]
assert costs == [[1, 3], [3, 1], [1, 1], [0, 0]]
fixed = min(sum(column) for column in zip(*costs))
observed = sum(min(row) for row in costs)
fixed_risk, observed_risk = Fraction(fixed, mass), Fraction(observed, mass)
assert (fixed_risk, observed_risk) == (Fraction(1, 2), Fraction(3, 10))
print(f"fixed risk {fixed_risk}, observed risk {observed_risk}, gain {fixed_risk - observed_risk}")
```

The class-C prior is zero. Any normalized C column gives the same joint law,
so its sensor response cannot be learned from these counts. Reading 2 occurs
twice and gives posterior probabilities (1/2, 1/2, 0), with one error under
either report. Reading 3 has zero probability and contributes zero loss under
either report. Its posterior cannot be computed by dividing the row by its mass.

Always reporting A incurs five errors in ten cases. Reporting A, B, A, A
after readings 0, 1, 2, 3 incurs three. The improvement of 1/5 is the
difference between these two average losses under this joint distribution.

## Two readings or two copies of one reading?

Suppose two GNN variables carry the annotations `o1=Observation` and
`o2=Observation`. Both resolve to `term-observation`. To calculate a
posterior after seeing both values, the model also needs their joint
likelihood given the hidden class. Two acquisition procedures illustrate
why the term IDs alone leave that likelihood undetermined.

- Take two readings from the same hidden class using the same sensor.
  If their errors are independent conditional on the class, the joint
  likelihood of readings `i,j` is `K[i,s] * K[j,s]`.
- Store one reading twice, for example by copying an event into a second
  table. The joint likelihood is `K[i,s]` when `i == j` and zero otherwise.
  The acquisition ID in the host data identifies the shared event.

| Acquisition procedure | Probability of seeing (0, 0) | Posterior P(A given 0, 0) | Minimum expected error over all reading pairs |
| --- | ---: | ---: | ---: |
| Two conditionally independent readings | 1/5 | 9/10 | 13/50 |
| One reading recorded twice | 2/5 | 3/4 | 3/10 |

For two independent zeros, the A and B joint masses are 9/50 and 1/50.
Their ratio gives posterior odds of nine to one. A copied zero still has
the original odds of three to one. Averaged over all possible pairs,
a fresh independent reading reduces error by 1/25. Copying the reading
preserves the original error. The conditional independence here is an
assumption of the two-readings model.

Run this block after the preceding example. It uses the same prior, sensor
and loss matrix, including the zero-prior class. The checks sum out the
second coordinate to verify that both procedures give back the original
single-reading experiment.

```python
from itertools import product

readings = range(len(sensor))
classes = range(len(prior))
for copied, expected in (
    (False, (Fraction(1, 5), Fraction(9, 10), Fraction(13, 50))),
    (True, (Fraction(2, 5), Fraction(3, 4), Fraction(3, 10))),
):
    pairs = {
        (i, j): [
            prior[s] * sensor[i][s] * (int(i == j) if copied else sensor[j][s])
            for s in classes
        ]
        for i, j in product(readings, repeat=2)
    }
    for i, s in product(readings, classes):
        assert sum(pairs[i, j][s] for j in readings) == prior[s] * sensor[i][s]
    pair_risk = sum(
        min(sum(row[s] * loss[s][a] for s in classes) for a in actions)
        for row in pairs.values()
    )
    zeros = pairs[0, 0]
    assert (sum(zeros), zeros[0] / sum(zeros), pair_risk) == expected
```

## Which counts preserve the posterior?

For a fixed number of conditionally independent readings of the same
class, let `d` be the number of zeros minus the number of ones. Reading 0
multiplies the A-to-B odds by 3, reading 1 multiplies them by 1/3,
and reading 2 leaves them unchanged. The prior odds are one. Therefore
the posterior odds after any positive-probability history are `3**d`.
Readings 0, 1 and 2 in any order give the same posterior as reading 2
alone. Reporting A is optimal when `d > 0`, B when `d < 0`, and either
when `d == 0`. Class C has zero prior, and reading 3 has zero probability
at both positive-prior classes.

Here `d` is a sufficient statistic for the hidden class. A downstream
consumer may store it as a derived model field while retaining acquisition
IDs for deduplication. The observation term supplies the vocabulary. The
sensor probabilities and sampling assumptions justify this compression.

| Number of records | Possible ordered histories of independent readings | Possible balances | Optimal error, independent readings | Optimal error, copies of one reading |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 1 | 1/2 | 1/2 |
| 1 | 3 | 3 | 3/10 | 3/10 |
| 2 | 9 | 5 | 13/50 | 3/10 |
| 3 | 27 | 7 | 51/250 | 3/10 |
| 4 | 81 | 9 | 217/1250 | 3/10 |
| 5 | 243 | 11 | 903/6250 | 3/10 |

Continue from the first example. Track the joint mass of each balance and
class. At each balance, reporting the more probable class incurs error
equal to the smaller joint mass. At horizon zero there is one empty
history. Repeated copies of one identified acquisition always use its
single likelihood factor.

```python
from collections import defaultdict

steps = {0: 1, 1: -1, 2: 0}
active = (0, 1)
assert prior[2] == 0 and all(sensor[3][s] == 0 for s in active)
masses = {(0, s): prior[s] for s in active}
expected_errors = ("1/2", "3/10", "13/50", "51/250", "217/1250", "903/6250")

for n, expected in enumerate(expected_errors):
    assert sum(masses.values()) == 1
    error = Fraction(0)
    for balance in range(-n, n + 1):
        a, b = (masses[balance, s] for s in active)
        assert a / b == Fraction(3) ** balance
        error += min(a, b)
    assert error == Fraction(expected)
    following = defaultdict(Fraction)
    for (balance, s), mass_at_balance in masses.items():
        for reading, step in steps.items():
            following[balance + step, s] += mass_at_balance * sensor[reading][s]
    masses = following
```

## When should the decision maker buy one more reading?

Suppose the first reading is available for free. Before reporting A or B,
the decision maker may buy one fresh reading for **1/25** of the loss of
a wrong report. Keep the same hidden class and conditional independence
assumption. To decide whether to buy, compare the conditional error of
stopping with the expected error of the best report after the next reading.
Paying is worthwhile where that reduction exceeds the price. The action
annotation identifies a model choice. The price and the allowed sequence
of choices belong to this particular decision problem.

| First reading | Chance | Error if stopping | Expected error with a fresh reading, before price | Reduction | Choice at 1/25 |
| --- | ---: | ---: | ---: | ---: | --- |
| 0 | 2/5 | 1/4 | 1/4 | 0 | Report A |
| 1 | 2/5 | 1/4 | 1/4 | 0 | Report B |
| 2 | 1/5 | 1/2 | 3/10 | 1/5 | Buy |

After 0 or 1, a single contrary reading can at most bring the posterior to
a tie. The original report is still optimal there. After 2 the posterior
is tied, so a fresh reading can change the preferred report. Buying only
after 2 gives error **13/50** and expected acquisition cost
`(1/5)(1/25) = 1/125`, for a total of **67/250**. Always stopping costs
3/10. Always buying also costs 3/10 once its price is included. A copied
reading leaves the posterior unchanged at every reachable first reading.

The following check continues from the first example. At each of the three
reachable first readings, a policy can stop with either report, or buy and
choose a report at each of the three reachable second readings. This gives
1,000 complete policies. The losses below include the probability of reaching
each branch, so summing them yields the expected cost before either reading.

```python
from itertools import product

price = Fraction(1, 25)
reachable = (0, 1, 2)
branches = []
for i in reachable:
    row = [d * p for d, p in zip(prior, sensor[i])]
    stop = [sum(w * loss[s][a] for s, w in enumerate(row)) for a in actions]
    buy = [
        price * sum(row) + sum(
            w * sensor[j][s] * loss[s][a]
            for j, a in zip(reachable, reports)
            for s, w in enumerate(row)
        )
        for reports in product(actions, repeat=len(reachable))
    ]
    assert (min(buy) < min(stop)) == (i == 2)
    branches.append(stop + buy)
assert min(map(sum, product(*branches))) == Fraction(67, 250)
```
