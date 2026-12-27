# Can an observer tell which policy supplied the command?

[Integration](README.md) · [Controlled experiments](trace-equivalence.md)

A queue contains command zero at the start. Each tick reports the **old**
command with probability 1/4 and a blank otherwise. After the observation,
the controller may hold the command or replace it. The two policies draw
zero with probability 4/5 and 1/2 respectively. Fresh draws and sensor
randomness are independent.

| Object | Published term | Meaning in the experiment |
| --- | --- | --- |
| Queue | `term-hidden-state` | Pending command, either zero or one |
| Report | `term-observation` | Blank, visible zero or visible one |
| D | `term-prior` | Known initial queue |
| A | `term-likelihood` | Rows index reports, columns index the old command |
| One column of B | `term-policy` | Distribution used to draw a replacement |
| Controlled transition | `term-transition` | Identity on hold, or each row equal to the chosen command law on replacement |

The checker resolves these six IDs against published terms and the pinned
GNN labels. B indexes policies by column. Treating it directly as a
state transition changes the experiment. For action a the joint kernel
is A[y,i] times T[a,i,j]. The trace verifier sums over hidden paths and
checks a shortest distinguishing word. No single event separates the
models. A blank on replacement followed by a visible one on hold has
probability 3/80 versus 3/32. The initial blank counts as an event in
this comparison. The independent draws below start **after** that first
tick, marginalizing its report.

## How much does observing refresh times help?

At a false-positive rate of 1/10 we can measure the chance of recognizing
the candidate. For four informative time slots, compare four designs.

| Design | Exact power |
| --- | --- |
| Sense one stored command four times | 4/25 |
| At each later slot refresh with probability 1/2, otherwise copy the previous report | 89621/480000 |
| Same random schedule, with the three refresh flags visible | 482359/2560000 |
| Replace and sense independently at every slot | 72479/320000 |

In the middle two rows the recorder copies the **whole report**, including
blanks. In the first row the sensor draws fresh visibility each time. To
hide a flag we sum masses over its alternatives under each hypothesis
before comparing likelihoods. We use one size budget for the entire
experiment, allowing randomization at the threshold.

For the word zero, zero, zero, one, the flags fresh/fresh/fresh and
copy/copy/fresh put the two histories on opposite sides of the marked
cutoff 8/5. Writing P and Q for their candidate and comparator masses,
the smaller absolute value of P − (8/5) Q is 3/2560000. Any rule on the
erased word must assign both the same probability of acceptance. Even
this one pair forces at least that much loss at the specified budget.
Other histories can also cost power.

## Reproduce and check interoperability

Run from this repository with its gate interpreter.

```sh
python -m scripts.observable_evidence
python -m unittest tests.test_observable_evidence
```

For an independent comparison, save the JSON from the GNN worked example
`examples/observable_evidence/check.py` and run
`python -m scripts.observable_evidence study.json`. The checker reconstructs
the full versioned record and rejects drift, duplicate keys and extra
claims. The standalone run marks `external_study_checked` false.
The reported GNN revision identifies the reviewed vocabulary reader.
The worked example may run on a different revision.

The [checker](../../scripts/observable_evidence.py) uses joint kernels for
short paths and multinomial counts for independent blocks. It neither
imports a second checkout nor changes the ontology or its reader pin.
The experiment compares known stochastic policies under specified controls.
It provides no evidence that observed behavior identifies a unique goal.
