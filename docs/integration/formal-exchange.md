# Check a finite model against FEP_Formal

A shared label cannot tell us which distribution a score used. The
[exchange producer](../../scripts/formal_exchange.py) sends the **inputs**
along with the result. For example, a blind sensor and a perfect sensor
can both report a fair bit. The expected information gained from these
reports is respectively zero and $\log 2$ nats.

## Export or compare

Use Python 3.11 or newer with the [gate dependencies](../../requirements-ci.txt).
For an authoritative comparison, start each command in a fresh interpreter
at the root of a clean, trusted ontology checkout. Record the ontology
commit alongside the result. Leave the checkout unchanged throughout.

```sh
work="$(mktemp -d)" || exit 1
candidate="$work/formal-exchange.json"
.venv/bin/python -B -X pycache_prefix="$work/cache" -m scripts.formal_exchange > "$candidate" &&
  .venv/bin/python -B -X pycache_prefix="$work/cache" -m scripts.formal_exchange --check "$candidate"
.venv/bin/python -m unittest tests.test_formal_exchange
```

The producer writes canonical UTF-8 JSON to stdout. `--check` regenerates
it and compares the exact bytes, including the final newline, without
writing the supplied file. Use the candidate only if both commands succeed.
The empty cache prefix keeps Python from reading old bytecode. `-B` keeps
the cache empty.

When `scripts.formal_exchange` loads, it records the producer source
digests. It checks these digests and compares input hashes and file
metadata before and after generation. These checks can catch edits during
a run. They cannot reconstruct what a previously loaded dependency
executed or guarantee a simultaneous snapshot of a changing checkout.
After an edit, restart Python and repeat the comparison with a new
temporary directory.

With the matching [FEP_Formal](https://github.com/ActiveInferenceInstitute/fep_formal)
checkout alongside this one, compare its pinned copy directly.

```sh
.venv/bin/python -B -X pycache_prefix="$work/cache" -m scripts.formal_exchange --check \
  ../fep_formal/specs/ontology-bridge/fixtures/formal-exchange.json
```

FEP_Formal owns the links to Lean declarations and their assumptions.
From its prepared checkout, run the following commands to read a term and
verify the calculations and upstream files independently.

```sh
uv run --locked fep-formal methods ontology term-epistemic-value
uv run --locked fep-formal methods ontology --example overlap-asymmetric
uv run --locked python specs/ontology-bridge/replay.py --ontology-root ../Active_Inference_Ontology
```

Both lookups work from a matching installed wheel without a sibling
checkout. The example returns the input table, reconstructed lift, fine
and grouped scores, and exact posterior masses. Inspect the second report
in `overlap-asymmetric`. Its mass is $13/24$ and its posterior is
$(3/13,6/13,4/13)$. The displayed reconstruction uses null on an empty
cell to indicate that the chosen fallback cannot affect the calculation.
The explicit live check reads the ontology owners as data. Successful
comparison establishes agreement on this exchange. Native Lean checks
and scientific interpretation each need separate review.

### Trace a term to the compiler evidence

With the pinned Lean workspace already built in FEP_Formal, run these
commands there. Choose a fresh path for the declaration audit.

```sh
uv run --locked python scripts/audit_formalisms.py --receipt output/ontology-audit.json
uv run --locked python specs/ontology-bridge/replay.py \
  --ontology-root ../Active_Inference_Ontology \
  --formalism-audit output/ontology-audit.json
```

In the result, start at `formalism_audit.terms["term-policy"]`. Its role
and scope describe the interpretation. Follow one of its exact declaration
names, such as `FEP.GeneralizedInference.total_gap`, into
`formalism_audit.declarations` to inspect the module and axioms.
The first command runs Lean. The second checks the supplied receipt
against the current formal sources and the reviewed assignments. A
lexical match alone contributes no compiler evidence.

### Bind GNN model annotations

A GNN Markdown document's `ActInfOntologyAnnotation` block names variables by
published ontology labels. From a matching FEP_Formal checkout, bind those
variables through this reviewed pair to exact formal declarations:

```sh
python3 -m specs.ontology-bridge.annotations path/to/model.md \
  docs/mathematical-positioning --expect-sha256 "$TRUSTED_TRACE_SHA256" \
  --gnn-root ../Generalized_Notation_Notation
```

The report distinguishes `linked`, `outside-selection`, `unresolved`,
`absent` and `not-declared` labels, and gives linked terms their FEP scope,
topics, declarations and source coordinates. With `--gnn-root`, it verifies
GNN's pinned ontology bridge copy and reports any label still marked
unresolved there. The command writes nothing and does not execute GNN or Lean.
A linked term remains a reviewed interpretation, not a claim that a GNN
variable or executable model is equivalent to the formal statement.

## Carry the two files into another project

The [exchange schema](../../schemas/formal-exchange-v1.json) checks the
record structure, axes, rational strings and treatment of missing values.
Run the [conformance tests](../../tests/test_formal_exchange_schema.py)
with `python -m unittest tests.test_formal_exchange_schema`. Arithmetic
and source provenance have separate checks. See the
[schema guide](../../schemas/README.md) for their boundaries.

A matching FEP_Formal checkout can export a small pair of JSON files for
a consumer that has neither project installed. From that checkout, run

```sh
uv run --locked fep-formal --project-root . methods export --output-root output/methods
python3 -ISB specs/ontology-bridge/read_trace.py output/methods \
  --expect-sha256 "$TRUSTED_TRACE_SHA256" --term term-generalized-free-energy
```

Keep `formal-exchange.json` and `ontology-trace.json` together. The
former retains this producer's exact bytes. FEP_Formal supplies the
latter, including the reviewed mapping, statement text, variables in
scope and owner digests. Obtain the expected trace digest independently
from the reviewed FEP_Formal revision. The reader checks the assignment
and both files before answering. A successful lookup establishes the
reviewed link. It supplies no new compilation or calculation.

The reverse query `--declaration FEP.GeneralizedInference.common_future_minimum`
returns both the policy and generalized free energy entries. The
`--label Action` query instead identifies a published term outside the
selected set. Keep that outcome separate from a null match and from
an unrecognized spelling.

### Review two v1 snapshots

Compare the pinned exchange with the candidate prepared above. The
[comparison tool](../../scripts/formal_exchange_diff.py) reads both files
locally and prints deterministic JSON with their original SHA-256 digests.

```sh
.venv/bin/python -B -m scripts.formal_exchange_diff \
  ../fep_formal/specs/ontology-bridge/fixtures/formal-exchange.json "$candidate"
```

Read `classification` first. For `semantic` changes, inspect `terms` by
stable ID, `gnn_declared` by label and `examples` by case name. A removed
label differs from one whose new value is null. Changed cases list input
fields, zero-based report indices and before/after score certificates.
The tool compares rational masses and log certificates exactly. For example,
$\log(8)/3$ and $\log(4)/2$ agree. Report order matters. The tool treats
aliases as a set.

`sources` records release metadata, owner digests and GNN revision or
vocabulary changes even when the payload also changed. `source-only` means
only this provenance changed in value. `encoding-only` covers different
bytes with equal values. `identical` means the files match byte for byte.

The command returns 0 after comparison. Add `--fail-on-semantic-change`
to return 1 for a semantic change. Invalid input returns 2. The tool
checks the [v1 schema](../../schemas/formal-exchange-v1.json), dimensions
and probability totals. Recognition can assign positive mass only to
states with positive observed joint mass. The candidate can assign
positive mass only to cells with positive predicted mass. For each
posterior, the tool checks shape and normalization. A report of zero
mass requires a null posterior. The size limits below apply, with up to
7,400 characters per posterior mass token. Selections can differ.

Before updating a pin, use `--check` to compare the candidate with the
producer. Run downstream arithmetic replay to verify that the report
masses and posteriors agree with the prediction and channel, and to
recompute the supplied scores. Review source provenance and the
interpretation of each changed term separately.

### Review several candidates against one baseline

Pass the baseline first and one or more candidates in the order to review.
For example, compare an archived export and a new producer run against the
same pin.

```sh
.venv/bin/python -B -m scripts.formal_exchange_diff --fail-on-semantic-change \
  baseline.json archived.json candidate.json
```

A single candidate returns the original JSON object. Multiple candidates
return an array in argument order. Each entry includes the two byte digests.
The flag returns 1 if **any** entry is semantic. An unreadable or invalid
file stops the entire batch with exit 2 and no partial JSON.

The Python API `compare_candidates(before, candidates)` always returns a list.
It captures and validates the baseline once per call. Every candidate is read
separately, including repeated paths. Only a byte-for-byte match with that
validated baseline can reuse its parsed document. A subsequent call rereads
the baseline. Keep the input files fixed during a review.

To check parity and time the same inputs under two interpreters, run this
example from the repository root in each environment. It measures file
reads, validation and comparison in a warm process. It excludes interpreter
startup and CLI serialization. Use the same package versions and confirm
that the printed report digests agree.

```sh
python -B - baseline.json archived.json candidate.json <<'PY'
import hashlib, json, platform, statistics, sys, time
from pathlib import Path
from scripts.formal_exchange_diff import compare_candidates, compare_snapshots

before, *paths = map(Path, sys.argv[1:])
jobs = {
    "pairs": lambda: [compare_snapshots(before, path) for path in paths],
    "batch": lambda: compare_candidates(before, paths),
}
expected = jobs["pairs"]()
print(platform.python_version(), hashlib.sha256(json.dumps(expected, sort_keys=True).encode()).hexdigest())
samples = {name: [] for name in jobs}
for n in range(10):
    for name in (jobs if n % 2 else reversed(jobs)):
        start = time.perf_counter_ns()
        reports = jobs[name]()
        samples[name].append((time.perf_counter_ns() - start) / 1e6)
        if reports != expected:
            raise SystemExit("comparison results differ")
for name, times in samples.items():
    print(name, statistics.median(times), "ms per candidate set")
PY
```

### Check the v1 consumer profile

FEP_Formal v1 expects the reviewed owners, terms and examples. A different
selection can pass the general exchange schema. In the reviewed v5 exchange,
the reader expects 64 declared GNN labels, 17 with a resolved term. Each
spelling must match `[A-Z][A-Za-z0-9]+` in full. These counts and spellings
belong to the consumer profile, along with the following limits.

| Item | FEP_Formal v1 limit |
| --- | --- |
| Each file in the offline pair | At most 256 KiB |
| Each state, report or cell alphabet during replay | 1–16 entries |
| Each mass string in `inputs` | At most 16 characters |
| Each certificate `ratio` string | At most 7,400 characters |

Count the slash in a fraction. The input limit applies only to supplied
masses. Replay recomputes the posterior reports independently.

When writing a reader, bound each read, verify the digest of the original
bytes and decode as strict UTF-8. Reject duplicate keys at every depth.
Only integer JSON number tokens are allowed. For example, `future_steps`
must use `1`. Reject `1.0`, `1e0` and non-finite constants during parsing,
before schema validation. In Python, use `object_pairs_hook` to detect
repeated keys and make `parse_float` and `parse_constant` raise an error.

Draft 2020-12 makes `format` checking optional. Enable it for `release.date`
or check the calendar date separately. A date such as `2025-02-29` matches
the required pattern but does not exist.

## What the exchange preserves

`active-inference-ontology/formal-exchange/v1` contains a selection of 27
published [v2 export](../../ontology.json) terms with stable IDs, labels,
aliases and both definition fields. Beyond the initial 19 core terms, the
selection includes action planning, belief updating, free energy, outcome,
policy posterior, policy prior, policy selection and prediction. Missing text stays null. The producer
runs strict release validation. The [release manifest](../../releases.json)
identifies v5. Each [configured path](../../ontology.toml) has a specific
role. Use the exact repository spelling and forward slashes on every
platform, including Windows. Swapping two files on the owner list fails.

`owners_sha256` records SHA-256 digests of the configuration, source, export,
manifest, GNN pin, reviewed labels, current bridge, bridge schema and
producer scripts. Changes to these files require downstream review,
including code edits that leave every example unchanged.
The [checkout rules](../../.gitattributes) preserve LF line endings for
these owners. Even an otherwise equivalent JSON file with CRLF line endings
fails the byte comparison.

The `gnn.declared` object has one entry per [reviewed label](../../GNN/declared-labels.json).
Use key membership before inspecting a value. `ExpectedFreeEnergy` and
`VariationalFreeEnergy` have stable IDs. `ExpectedFreeEnergyPerPolicy`
has a null value. `GeneralizedFreeEnergy` has no entry at this revision.
The published `term-generalized-free-energy` remains available by ID.
Lexical resolution supplies no formula. Two different labels such as
`LikelihoodMapping` and `LikelihoodMatrix` can resolve to one ID.

The producer recomputes each resolution from the full source and the
reviewed labels. It checks the label set, resolutions and target records
against the [current bridge](../../GNN/act_inf_ontology_terms.json).
Every resolved target must be published, including IDs outside the
exchange selection. For example, `Action` resolves to `term-action`.
Look up that ID in the full export. Its absence from the exchange's
`terms` object leaves the mapping intact.

### Verify the upstream vocabulary separately

`gnn.revision` identifies the [pinned GNN commit](../../.github/gnn-pin.json).
`gnn.vocabulary_sha256` comes from the reviewed provenance for the vocabulary
bundled at that commit. The local bridge has its own digest in
`owners_sha256["GNN/act_inf_ontology_terms.json"]`. Generating the exchange
checks the local records offline. To verify the upstream bytes, run
`./run.sh gnn` in the ontology checkout with network access. This
[conformance check](downstream-integration.md#freshness-and-pinning)
installs the pinned parser and checks its origin, vocabulary digest,
parsed labels and declared URI values.

### Why a GNN checkout can resolve fewer labels

The [current bridge](../../GNN/act_inf_ontology_terms.json) resolves 17
of 64 labels. The copy bundled with the
[GNN reader used by FEP_Formal](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/16188499178b1c6249eb16315900a8961108b850/src/gnn/ontology/ontology-pin.json)
resolves 15. Two aliases explain the difference.

| GNN label | Alias in the current source | Stable ID |
| --- | --- | --- |
| `LikelihoodMatrix` | Likelihood Matrix | `term-likelihood` |
| `PriorOverHiddenStates` | Prior over Hidden States | `term-prior` |

The reader records ontology commit
`ad808b12d51ec990227d52c528f62db36dfd54bc`. Its export SHA-256 is
`7d1ef87d4f26e06fc0ce9837ec212f6b09bcf3b9bcd7cbe261f929763533841f`.
The bundled GNN table has SHA-256
`a63f6ab25d8f3ba8fb7922913ad9a39e02949ba09329ff8113381bb35c57a2e0`.
The [earlier files in this repository](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/tree/3e58b10a8abb5405944f0d97191ca76a965ab4d5)
match the recorded source, export and table digests.

From the prepared FEP_Formal checkout, point the optional reader check at
GNN revision `16188499178b1c6249eb16315900a8961108b850`. This leaves the
[ontology's parser pin](../../.github/gnn-pin.json) in place.

```sh
uv run --locked python specs/ontology-bridge/replay.py \
  --ontology-root ../Active_Inference_Ontology \
  --gnn-root ../Generalized_Notation_Notation
```

Inspect `live_check.reader.resolved_only_in_current`. The check compares
all 429 projected term records and all 64 spellings. Removing only the
two aliases in memory must reproduce both older document hashes. None
of the placeholder URIs supplies a match.

## Replay the projection

Each example uses a single policy of unit weight and one future step.
All masses are reduced rational strings. The [three costs](free-energy-functionals.md)
use natural logarithms and are minimized. `joint` is the *unnormalized*
observed slice. Keep its total when computing VFE. The future prediction
is supplied independently of the observed posterior.

Write $q$ for the observed trial, $p$ for the normalized joint slice,
$r$ for the future prediction and $b$ for a candidate on cells.
Rows of $C$ give cells conditional on states. Rows of $A$ give reports
conditional on states. The cell prediction is $t=rC$. Expand using
$R_{zi}=r_i C_{iz}/t_z$ when $t_z>0$, and $R_z=r$ otherwise. The fine
candidate is $bR$, and the pooled sensor is $RA$. Require $q$ supported
on $p$, $b$ supported on $t$, and positive preferences. The observed
and future supports can differ.

Let $D$ denote KL divergence. Write $L(u,v,K)=D(u\Vert v)-D(uK\Vert vK)$
for the loss in distinguishability and
$W(w)=\sum_{z,i} w_z R_{zi} D(A_i\Vert (RA)_z)$ for the remaining
information about the state in a report once its cell is known.
The producer evaluates the losses by conditional divergences.

| Coarse cost minus fine cost | Value |
| --- | --- |
| VFE | $-L(q,p,C)$ |
| EFE | $W(t)$ |
| GFE | $W(b)+L(b,t,R)-L(q,p,C)$ |

Both report laws survive pooling, so preference risk cancels in each
difference. Changing $b$ changes the weights on $W$ and can also change
state complexity. If expanding and reading the cell back recovers both
$b$ and $t$, the middle GFE term vanishes.

### Compose two groupings

In `overlap-asymmetric` the two predicted cell masses are $3/8$ and $5/8$.
Keep the first cell and move one fifth of the second to the first.
Both final masses are $1/2$. Given the first final cell, the probabilities
of the two intermediate cells are therefore $3/4$ and $1/4$. A final
candidate $(h,1-h)$ lifts to $(3h/4,1-3h/4)$ at the intermediate stage.
Using that same intermediate candidate on both sides of the comparison
makes the two signed cost changes add to the direct change.

The [composition test](../../tests/test_formal_exchange.py) checks this
identity separately for each of the four conditional divergences and
all three costs. It includes both point masses, the prediction, a
nonuniform interior candidate and an unused cell. It clears denominators
and compares rational products. The corresponding Lean statement for the
two information terms is `FEP.StateResolution.within_cascade`. The same
test module also checks every independent permutation of state, cell and
report labels in the original asymmetric case.

### Controls to try

The table uses multiples of $\log 2$ for ease of inspection. The JSON
itself always uses nats.

| Example | VFE change | EFE change | GFE change |
| --- | ---: | ---: | ---: |
| `partition-posterior` | 0 | 1/2 | 1/4 |
| `partition-mismatch` | −1 | 1/2 | −3/4 |
| `partition-predictive` | 0 | 1/2 | 1/2 |
| `overlap-blind` | 0 | 0 | 1 |
| `overlap-revealing` | 0 | 1 | 2 |
| `null-cell` | 0 | 0 | 0 |
| `revealing-optimum` | 0 | 0 | 0 |

The eighth case, `overlap-asymmetric`, pools a three-state, three-report
sensor into a two-cell, three-report sensor with unequal cell masses
and nonuniform preferences. This checks the axes
and distinguishes predicted and candidate report laws. In `null-cell`,
the observed state has zero **future** probability. Its observed VFE
is still $\log 3$ in both representations.

In `revealing-optimum` a perfect sensor reports the state, the forecast
is fair, and the preferences are $(1/5,4/5)$. With singleton cells, the
projection changes nothing. Yet the **choice of candidate** matters.
The normalized geometric mean $a=(1/3,2/3)$ minimizes the future cost,
since $D(u\Vert r)+D(u\Vert c)=2D(u\Vert a)+\log(10/9)$.
Replacing $a$ by the forecast would increase GFE by $\log(9/8)$.

There is a practical distinction between identifying an optimum and
computing it. In this example the direct update $x_{n+1,i}\propto r_i c_i/x_{n,i}$
alternates between prediction and preferences. Taking the normalized
geometric mean of the old and new laws gives the optimum in one step.
From the FEP_Formal checkout, `uv run --locked python -m specs.ontology-bridge.optimize`
computes separate fine and coarse candidates for each experiment.
It checks their excess cost with rational products. This is an additional
calculation on the same inputs. It leaves the exchanged candidates intact.

### When separate optimization changes the ranking

The table above compares the **supplied** cell candidate with its expansion.
The two representations predict the same reports at those trials. Changing
the preference law alone therefore leaves their GFE difference unchanged.

To allow each representation to choose its own future law, keep recognition
fixed and run the following from the matching FEP_Formal checkout.

```sh
uv run --locked python -m specs.ontology-bridge.minima
uv run --locked python -m specs.ontology-bridge.thresholds
```

The first command encloses the two minimum costs. The second compares the
observed KL lost by grouping with two future penalties. For either choice
of future laws, subtract the observed loss from the corresponding penalty
to obtain the signed GFE change. A strict reversal occurs precisely when
the observed loss lies strictly between the two penalties. The factors in
the output use a common power within each row, so rational comparison
suffices. Equality at an endpoint gives a tie.

A useful check needs only the original input tables. In each cell, collect
the sensor rows of states with positive **prediction times grouping
probability**. If all rows in each collection agree, the optimized future
penalty vanishes. A single disagreement makes it positive for every
preference law positive on possible reports. This test allows stochastic
overlap. It ignores null cells and zero-probability future states.

Both directions occur with the same observations and future models as the
exported examples. Change only the recognition law.

| Starting example | Recognition | Supplied trial gap | Independently optimized gap |
| --- | --- | ---: | ---: |
| `partition-posterior` | $(1/2,0,1/2)$ | $-\log(2)/4$ | $\geq \log(9/8)/2$ |
| `overlap-blind` | $(3/4,1/4)$ | $\log(256/27)/4$ | $\log(16/27)/4$ |

These signs hold for every positive preference law. In the first row the
bound is attained exactly at fair preferences. A fair cell law and a
uniform fine law predict the same fair report. Comparing their costs gives
the bound because the former minimizes the grouped objective and the
latter is a feasible fine competitor. In the second row every state and
cell already predicts that same report. For arbitrary recognition $q$
and cell trial $b$, the fixed gap in this blind example is $H(q)-H(b)$.
The fair cell law makes the optimized gap $H(q)-\log 2$.

The [projection tests](../../tests/test_formal_exchange.py) check these
calculations with exact products. The general proofs and the two controls
are compiled in the FEP_Formal exchange probe. These are downstream
experiments. The exchanged examples and their identities stay fixed.

### Changing preferences or renaming reports

The [producer tests](../../tests/test_formal_exchange.py) distinguish two
operations that may look alike in a table. Renaming reports moves the
sensor columns, preferences and posterior rows together. The scores stay
the same. Moving only preference mass changes what the model favors.

For a concrete test, take $2k$ equally likely states, one report per state
and two cells of size $k$. Use a uniform posterior and forecast, evidence
$1/2$ and a recognition law that puts half its mass on the first state in
each cell. Give each report in the first cell mass $1/(3k)$ and each
in the second $2/(3k)$ under the preference law.

For any trial $(b,1-b)$, grouping discards $\log k$ of observed KL and
adds $\log k$ of ambiguity. The two changes cancel. Swapping the first
and last preference masses leaves this gap at zero, while changing
**each** trial GFE by $(1-2b)\log(2)/k$. At $b=1/2$ all six absolute
scores are identical before and after the swap. At $b=3/4$ both trial
GFE scores decrease, and at $b=1/4$ they increase. The tests compare
integer powers of the exact products for $k=1$ through $8$.

An equal trial score does not imply equal minima. In the FEP_Formal
threshold command, `balanced_controls` compares independent minima for
the fair trial examples with $2 \le k \le 8$. They tie before the swap.
After it the coarse minimum is strictly larger.

At $k=1$ each cell contains just one state. The fine and grouped models
then agree for every trial before and after the swap, so their minima
remain equal. The strict comparison requires $k \ge 2$.

With perfect reports and common reverse-row entropy, the downstream
Lean result `perfect_loss_iff` characterizes
equality in the future penalty bound. With positive state, cell and
preference masses, the preference-to-forecast ratio must be constant on
the support of each reverse row, and that condition suffices. The swap
breaks it when $k \ge 2$. These additional examples leave the eight
published exchange cases unchanged.

### When two cells share a state

A three-state example separates a stochastic grouping from a partition.
The past observation has evidence $1/2$, posterior $(1/4,1/2,1/4)$ and
recognition $(0,1,0)$. The forecast $r$ equals the posterior. A **future**
report identifies the state perfectly. The first and last states go to
different cells and the middle state goes to either cell with probability
$1/2$.

The cell forecast $t$ is fair. Expanding the trial $b=(u,1-u)$ gives
$(u/2,1/2,(1-u)/2)$. The report risk agrees across resolutions and the
extra ambiguity cancels the loss of observed KL. The common middle state
hides the originating cell, so the state complexity drops by exactly half
of $D(b\Vert t)$ on expansion. The resulting grouped minus fine GFE at the
trial is $D(b\Vert t)/2$. The [projection tests](../../tests/test_formal_exchange.py)
check nine trials under three preference laws, including both point trials.

At $b=t$ the gap is zero for every positive preference law. Changing
preferences from $r$ to $(1/2,1/4,1/4)$ raises both trial costs by
$\log(2)/4$. In the equal-width example above, all six absolute scores
stay fixed at the fair trial. Comparing only the gaps at these trials
would hide this difference.

The companion FEP_Formal experiment in `specs/ontology-bridge/reference.py`
varies the future laws independently. The two cells share a state, so their
preference-to-forecast ratios must agree for the minimum costs to tie.
Normalization then forces preferences to equal $r$. For the swapped law,
a shared report reference $(200,225,144)/569$ certifies that the grouped
minimum is strictly higher. The projection API here evaluates the supplied
laws. The optimization and proof checks live in FEP_Formal.

The [projection tests](../../tests/test_formal_exchange.py) also check
the **absolute** costs at and away from the two proposed optima. Write
any positive preference law as $(2x^6,m^2,2z^6)/N$ with **positive real**
$x,m,z$ and $N=2x^6+m^2+2z^6$. Put $s=x^3+z^3$ and $k=x^2+z^2$.
The optimal fine law is
$g=(x^3,m,z^3)/(s+m)$ and the optimal cell law is $h=(x^2,z^2)/k$.
For fine and cell trials $a,b$ the total scores satisfy

$$
\begin{aligned}
T_f(a)&=\log\frac{8N}{(s+m)^2}+2D(a\Vert g),\\
T_c(b)&=\tfrac12\log\frac{8N^2}{m^2k^3}+\tfrac32D(b\Vert h).
\end{aligned}
$$

Use identity grouping to supply $a$ directly. Otherwise its middle
probability would always be $1/2$, which excludes the fine optimum
whenever $m\ne s$. Five rational examples check both formulas using
integer powers, including trials that put all their mass on one state
or cell. FEP_Formal proves the formulas for arbitrary positive
preferences in `OntologyReplay.MixedSwap.ClosedForm.solve`.

The optimized gap has two nonnegative contributions. One vanishes when
$g$ puts half its mass on the shared state, the other when the exclusive
reports have equal preference. For $(x,m,z)=(1,3,1)$ only the first
contributes. For $(1,9,2)$ only the second contributes.

Since both models have the same cost at the fair cell trial, the
optimized gap is at most $2D(r\Vert g)$. Equality holds exactly when
$h$ is fair, or equivalently when $c_0=c_2$. This need not make the
gap zero. The choice $(1,3,1)$ attains a strictly positive bound.

### Vary recognition and keep the future fixed

Only replace `recognition`. Normalize the joint slice to get posterior
$p$, retain the grouping $C$, and condition $p$ on each occupied cell.
The expected log loss of reconstructing a particular supported state is

$$
\ell_i=\sum_{z:C_{iz}>0} C_{iz}\log\frac{(pC)_z}{p_iC_{iz}}.
$$

Let $M$ be the largest of these losses. For any supported recognition
law $q$, the observed KL lost by grouping is the $q$-weighted mean of
the point losses minus $H_q(S\mid Z)$. The loss ranges over $[0,M]$.
A strict reversal between the trial and optimized gaps is possible
exactly when the two future penalties differ and the smaller is below
$M$. Equality at that boundary leaves only a tie there.

For `overlap-asymmetric`, the two conditional probabilities of the
shared state are $1/3$ and $1/5$. Hence its point loss is
$\log(15)/2$, the maximum. Try the following in this checkout.

```python
from fractions import Fraction as Q
from scripts.formal_exchange import examples
from scripts.functional_projection import project_channel

model = examples()["overlap-asymmetric"]
model["recognition"] = (Q(7, 10), Q(1, 15), Q(7, 30))
result = project_channel(**model, exact=True)
gap = result["exact"]["coarse_minus_fine"]["GFE"]
assert Q(gap["ratio"]) < 1
```

That trial favors grouping. FEP_Formal checks the opposite sign for
the two independent minima. Run
`uv run --locked python -m specs.ontology-bridge.recognition` in its
checkout to read the rational bounds. The other witnesses are
$(3/4,1/4)$ for `overlap-blind` and $(0,3/5,2/5)$ for all three
`partition-` cases. The blind case reverses in the other direction.
The [projection tests](../../tests/test_formal_exchange.py) check all
five trials, every supported point and a grid of recognition laws.
They also verify the log-loss identity from joint and marginal entropies.
The [exchange](../../scripts/formal_exchange.py) retains its original
eight examples and the same vocabulary.

When the future sensor reveals the state and the prediction equals $p$,
two checks decide whether the grouped minimum can ever be lower.
The state losses must all equal $H_p(S\mid Z)$, and so must the
entropies of all occupied cell posteriors. These conditions are
independent. With two fair states, reveal each state half the time and
otherwise send a common blank. The state losses agree. The blank has
entropy $\log 2$ and the identifying cells have entropy zero. With
preference $p$ and point recognition, reducing the blank probability
from $1/2$ to $1/3$ while splitting the remainder evenly gives
$\exp(2\Delta_{\rm trial})=8/9$. The lifted law is still the optimal
fine forecast. Conversely a single cell with $p=(1/3,2/3)$ has only
one row entropy but unequal point losses. FEP_Formal proves the
criterion in `OntologyReplay.Recognition.perfect_iff`.

### When the most probable policy changes

FEP_Formal also compares `partition-mismatch` with `partition-posterior`
as two policies with fixed recognition laws. This comparison adds a
habit prior to the single-policy records. Both future optimization
problems are identical at a given resolution, so the common minimum
future cost cancels from the policy odds.

At unit precision let $h$ be the first policy's prior mass. If its
excess observed VFE is $\log k$, its posterior mass is
$h/(h+k(1-h))$. The original scores are $\log 8$ and $\log 2$.
After merging the first two states they are $\log 4$ and $\log 2$.
Thus $k$ falls from 4 to 2. With $h=3/4$, the first policy goes
from $3/7$ to $3/5$. The two modes differ strictly when
$2/3<h<4/5$. At either endpoint one of the decisions is a tie.
This comparison holds the recognition laws fixed throughout.

The [regression test](../../tests/test_formal_exchange.py) verifies
the ratios using integer powers of the exchanged certificates and
checks all 61 prior settings used in the FEP_Formal mathematical map.
The downstream theorem `FEP.GeneralizedInference.common_future_minimum`
explains why the same calculation holds when each policy can choose
its own future law.

### Read the exact numbers

Each `costs` block gives `fine`, `coarse`, `components` and
`coarse_minus_fine`. A pair $(x,d)$ in fields `ratio` and `denominator`
means $\log(x)/d$. For small cases compare two pairs by testing
$x_1^{d_2}=x_2^{d_1}$ in rational arithmetic. Compare $x$ with one
to determine the sign. Bound inputs and powers before computation.
The producer caps the common denominator at one million and budgets
12,000 bits per product. This representation targets small examples.

`posterior_gain` uses the fine future prediction. A report of positive
mass produces a posterior. A zero-mass report has a null posterior and
contributes zero to the mean posterior-to-prior KL. In `overlap-blind`
this mean is zero while observed surprisal and exact VFE are both
$\log 2$. A prior-to-posterior difference cannot generally bound surprisal.
See [the executable projection](functional-projection.md) for another model.
