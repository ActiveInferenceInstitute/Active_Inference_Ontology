# From Spreadsheet Records to a Verifiable Graph {#sec:methods}

## Release objects and persistent identity

We model one release with an ordered sequence of term records $T$, explicit relation rows $R$, release and schema metadata $M$, and provenance records $P$.

$$
\mathcal{O}=(T,R,M,P), \qquad T=(t_1,\ldots,t_n).
$$ {#eq:ontology-model}

In [@eq:ontology-model], each term record includes a stable identifier, a canonical label, aliases, status, curation list, nullable tag, definitions, examples, and the connection prose. The source filename and original row are part of $P$. The order in `ontology.source.json` is retained in the CSV and exported term list. The eight-column CSV carries the spreadsheet fields, and the structured JSON carries the identifiers, aliases, status, relation rows, and provenance used by software.

Let $i(t)$ be the stable identifier and let $\ell_{t,j}$ denote the canonical label at index $j=0$ or an alias at index $j>0$. Define $n(s)$ to collapse and trim whitespace and then fold case. The validator enforces both uniqueness conditions in [@eq:term-identity].

$$
\begin{aligned}
i(t)=i(u) &\Longrightarrow t=u,\\
n(\ell_{t,j})=n(\ell_{u,k}) &\Longrightarrow (t,j)=(u,k).
\end{aligned}
$$ {#eq:term-identity}

Migration assigned identifiers from original labels because the spreadsheet had no stable ID column. The present source stores identifiers explicitly, so a display-label edit can preserve identity.

::: {.definition #def:term-identity title="Stable term identity"}
Within a release, one stable identifier denotes one term record. Across releases, a retained identifier carries the record's identity through changes to its display label or descriptive metadata. The collision checks in [@eq:term-identity] keep identity and name uniqueness separately verifiable.
:::

## Directed edges and the lexical migration rule

The export projects a directed, typed graph. Write $R_t$ for the outgoing source rows of term $t$, each consisting of a relation type $r$ and a target ID $j$.

$$
\begin{aligned}
V &= \{i(t):t\in T\},\\
E &= \{(i(t),r,j):t\in T,\ (r,j)\in R_t\}.
\end{aligned}
$$ {#eq:typed-graph}

[@eq:typed-graph] gives each source term one node and each valid relation record one edge. The validator rejects duplicate edges, unknown targets, self-relations, and unsupported relation types. Sorting by source, target, and type gives the JSON graph a stable edge order.

During migration, the converter searched the case-folded connection prose $c_t$ for other term labels. The pattern matches a complete case-folded canonical label and requires each adjacent character, where present, to lie outside Python's Unicode word-character class. Let $m(c_t,\ell_{u,0})$ indicate that search result, treating null prose as empty. The target set in [@eq:mention-extraction] deduplicates repeated occurrences of a label within a record.

$$
M_t=\{i(u): u\in T,\ u\ne t,\ m(c_t,\ell_{u,0})=1\}.
$$ {#eq:mention-extraction}

::: {.definition #def:mention-graph title="Directed lexical mention"}
A migrated `mentions` edge runs from the term whose prose supplied the match to the term whose canonical label matched. Each source-to-target pair occurs once, as in [@eq:mention-extraction]. Overlapping labels can yield distinct targets when both pass the boundary check.
:::

We measure agreement by comparing the reconstructed and stored target sets for each source term. Incident coverage counts distinct nodes with at least one incoming or outgoing edge. An isolated record has neither. A reciprocal pair consists of two distinct records with a directed edge in each direction, counted once per unordered pair. The focal view in [@sec:results] selects every edge incident on `term-active-inference`, places each distinct neighbor once by stable ID, and excludes links between neighbors. Its location bars give the fraction of all terms incident to any graph edge and of all graph edges incident to the focal term.

### Directed counts by curation list

A mixing matrix tabulates directed edges by categorical attributes at their endpoints [@newman2003]. We use curation-list membership as the attribute. For each source list $A$ and target list $B$, cell $C_{AB}$ counts stored `mentions` from $A$ to $B$. Row totals count outgoing edges and column totals count incoming edges. An observed cell's row share is its count divided by the number of outgoing edges from that list. A row with no outgoing edges has an undefined share.

To separate list size and source-note activity from target allocation, we hold each source's observed mention outdegree $d_s$ fixed. As a descriptive reference, consider choosing $d_s$ distinct targets uniformly from its $N-1$ other terms. Let $n_B$ be the number of terms in list $B$. Excluding the source itself gives the expectation in [@eq:mixing-reference].

$$
\operatorname{E}[C_{AB}^{\mathrm{ref}}]
  = \sum_{s\in A} d_s\,\frac{n_B-\mathbf{1}\{s\in B\}}{N-1}.
$$ {#eq:mixing-reference}

Summing the expectation over source lists gives the reference incoming count for $B$. This comparison preserves the observed concentration of outgoing edges among sources. The uniform draw treats all remaining term IDs as equally available targets, regardless of their labels or use in prose. It defines an allocation reference on this release.

### Sensitivity to nested label matches

We compared the release rule with an alternative that keeps only maximal match spans in each case-folded note. Let $S_t$ contain the eligible occurrences $(j,a,b)$ for target identifier $j$ and half-open character interval $[a,b)$ after excluding the source identifier. We remove an occurrence when any other eligible interval properly contains it, then deduplicate targets. [@eq:maximal-mentions] formalizes the rule. Partially overlapping intervals can both remain, and a target can survive through an occurrence elsewhere in the same note.

$$
\begin{aligned}
S_t^\star &= \{(j,a,b)\in S_t : \nexists(k,c,d)\in S_t,\ [a,b)\subsetneq[c,d)\},\\
M_t^\star &= \{j : (j,a,b)\in S_t^\star\}.
\end{aligned}
$$ {#eq:maximal-mentions}

We keep the source, canonical labels, case folding, boundaries, and deduplication rule fixed. We compare retained and removed edges, affected source records, and the number of retained edges targeting Core. The directed counts and lexical comparisons are generated by `scripts/manuscript_analysis.py` from the checked ontology source and GNN bridge.

## Downstream label resolution

The Generalized Notation Notation (GNN) bridge applies a separate rule. Its normalizer $g$ folds case and removes all characters outside ASCII letters and digits. For a declared label $x$, [@eq:gnn-match] describes the set of matching label or alias occurrences and the unique-match criterion.

$$
\begin{aligned}
A_x &= \{(t,j):t\in T,\ g(\ell_{t,j})=g(x)\},\\
\operatorname{resolved}(x)&\Longleftrightarrow \lvert A_x\rvert=1.
\end{aligned}
$$ {#eq:gnn-match}

A unique occurrence resolves to the corresponding stable ID. The bridge keeps unmatched and ambiguous labels unresolved and records the downstream vocabulary against its reviewed inputs. To measure sensitivity to normalization, we recompute the number of unique matches using $n$ from [@eq:term-identity] in place of $g$. That baseline retains punctuation and non-ASCII characters. The declared labels, ontology names and aliases, and uniqueness test stay fixed. We tally the four combinations of the two match decisions for each label, then count distinct stable IDs among the resolved bridge entries. Removing spaces can merge two previously distinct keys, so a baseline match need not survive the change.

## From matched names to predictions under intervention

Predictive state representations characterize a system by tests of its future behavior [@singh2003tests]. To ask whether two finite models agree on all such observations, we adapt the reachable-space method for probabilistic automata [@kiefer2011language]. In each model an action $a$ precedes a report $y$. Use a row prior $p$ and rational joint kernels $T_{a,y}(i,j)$ for the next state $j$ and report $y$ given current state $i$ and imposed action $a$. For each $a,i$ the sum over $j,y$ is one. Treating actions as interventions removes the need to posit a sampling distribution over controls.

For a finite sequence $w$ of action and report pairs, multiply the corresponding kernels in order. [@eq:trace-test] compares the two resulting masses even if the numbers of hidden states differ.

$$
\begin{aligned}
r_w&=(p_L T^L_w,\ p_R T^R_w),\\
r_{ws}&=r_w\,\mathrm{diag}(T^L_s,T^R_s),\\
\Delta(w)&=r_w(\mathbf{1}_L,-\mathbf{1}_R)^\top .
\end{aligned}
$$ {#eq:trace-test}

Start with the empty word. Evaluate the difference in breadth-first order, extending each row only if it increases the rational span. A dependent row remains a linear combination of earlier rows after any common suffix. Thus a shortest, lexicographically first distinguishing word cannot have a discarded prefix. Its proper prefixes are independent and lie in the null hyperplane of the difference functional. With $D$ states across the two models, its length is at most $D-1$. If the search exhausts the queue, replay the retained words and check that their span contains the initial row, is closed under every symbol and annihilates the difference. These properties imply agreement at every finite length by induction.

## Measuring coverage and checking artifacts

For a curation list or the whole release $L$, let $v_f(t)$ be the value of field $f$ in term $t$. [@eq:coverage] counts populated records over the number of terms in a nonempty denominator. For text the report considers trimmed blank values absent. For tags it counts non-null values.

$$
\operatorname{coverage}(f;L)
    = \frac{\lvert\{t\in L : v_f(t)\text{ is populated}\}\rvert}{\lvert L\rvert}.
$$ {#eq:coverage}

Core terms must have a tag, primary definition, and correct example. These requirements coexist with optional fields and explicitly recorded gaps in other lists. We report the release total and each list separately. Stratification makes the configured requirements and the different list sizes visible. Since the dataset is a complete release inventory, the counts and proportions describe it directly without a sampling model.

The publication workflow in [@fig:pipeline] connects source records, validation, and downstream artifacts.

![Separate verification paths for the ontology release and manuscript. Arrows trace release projections and hashes, then the four manuscript renders and their per-format receipts.](output/figures/pipeline_provenance.png){#fig:pipeline width=92% alt="The upper lane checks and projects the canonical source, then verifies release hashes. The lower lane uses checked release evidence and authored text to render and verify PDF, HTML, DOCX, and EPUB."}

For artifact $k$, $D_k$ denotes the data inputs and $C_k$ the applicable configuration, templates, and toolchain. [@eq:deterministic-generation] distinguishes the generator $F_k$, the emitted byte sequence $b_k$, and its SHA-256 identity $H_k$ [@nistshs2015].

$$
b_k=F_k(D_k,C_k), \qquad H_k=\operatorname{SHA256}(b_k).
$$ {#eq:deterministic-generation}

The verification gate combines shape and value checks, identifiers and relation targets, byte freshness, manifest checks, and numeric release order. With the strict flag it also checks the source, export, and manifest against their published JSON Schemas [@jsonschema2020]. Write $\Pi_C$ for the applicable tests under configuration $C$ and include the current files in the evidence checked by [@eq:validation-predicate].

$$
\operatorname{Valid}(\mathcal{O},C)=\bigwedge_{p\in\Pi_C}p(\mathcal{O},C).
$$ {#eq:validation-predicate}

## Manifest identity and provenance

For each manifest entry $a$, let $d$ be its resolved release directory, $p_a$ its resolved file path, and $h_a$ the recorded digest. [@eq:manifest-integrity] expresses the path and byte checks. The validator also checks the required configured artifact paths and their kinds for the current release.

$$
\begin{aligned}
\operatorname{ManifestOK}(a)
    &\Longleftrightarrow p_a\text{ is a file under }d\\
    &\quad{}\land \operatorname{SHA256}(\operatorname{bytes}(p_a))=h_a .
\end{aligned}
$$ {#eq:manifest-integrity}

The release manifest binds the source, CSV, JSON export, browser, three schemas, and archived files to their recorded digests. The separate manuscript manifest binds its inputs, figures, resolved sections, and four renders. Render receipts identify the invocation, toolchain, input digests, and output digest by format. These records establish agreement with a cited version or checkout. Trust in that reference comes from its publication provenance.

::: {.proposition #prop:release-integrity title="What a passing release check establishes"}
When strict release validation passes, each edge in the checked JSON export corresponds to a valid relation row in the checked source, and each listed current or archived file matches its recorded digest. The validator reconstructs the export from the source rows in [@eq:typed-graph], compares the emitted bytes, and recomputes the file digests in [@eq:manifest-integrity].
:::

```{=latex}
\clearpage
```
