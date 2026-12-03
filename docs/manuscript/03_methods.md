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

During migration, the converter searched the case-folded connection prose $c_t$ for other term labels. A match requires the complete canonical label and a non-word boundary at each end when a neighboring character exists. Let $m(c_t,\ell_{u,0})$ indicate that search result, treating null prose as empty. The target set in [@eq:mention-extraction] deduplicates repeated occurrences of a label within a record.

$$
M_t=\{i(u): u\in T,\ u\ne t,\ m(c_t,\ell_{u,0})=1\}.
$$ {#eq:mention-extraction}

::: {.definition #def:mention-graph title="Directed lexical mention"}
A migrated `mentions` edge runs from the term whose prose supplied the match to the term whose canonical label matched. Each source-to-target pair occurs once, as in [@eq:mention-extraction]. Overlapping labels can yield distinct targets when both pass the boundary check.
:::

We measure agreement by comparing the reconstructed and stored target sets for each source term, and graph reach by counting nodes with at least one incoming or outgoing edge. The focal view in [@sec:results] selects every edge incident on `term-active-inference` and places each distinct neighbor once by stable ID.

## Downstream label resolution

The Generalized Notation Notation (GNN) bridge applies a separate rule. Its normalizer $g$ folds case and removes all characters outside ASCII letters and digits. For a declared label $x$, [@eq:gnn-match] describes the set of matching label or alias occurrences and the unique-match criterion.

$$
\begin{aligned}
A_x &= \{(t,j):t\in T,\ g(\ell_{t,j})=g(x)\},\\
\operatorname{resolved}(x)&\Longleftrightarrow \lvert A_x\rvert=1.
\end{aligned}
$$ {#eq:gnn-match}

A unique occurrence resolves to the corresponding stable ID. The bridge keeps unmatched and ambiguous labels unresolved and records the downstream vocabulary against its reviewed inputs. Neither normalization scheme turns an association into a domain-semantic relation.

## Measuring coverage and checking artifacts

For a curation list or the whole release $L$, let $v_f(t)$ be the value of field $f$ in term $t$. [@eq:coverage] counts populated records over the number of terms in a nonempty denominator. For text the report considers trimmed blank values absent. For tags it counts non-null values.

$$
\operatorname{coverage}(f;L)
    = \frac{|\{t\in L : v_f(t)\text{ is populated}\}|}{|L|}.
$$ {#eq:coverage}

Core terms must have a tag, primary definition, and correct example. These requirements coexist with optional fields and explicitly recorded gaps in the other lists. The publication workflow in [@fig:pipeline] connects source records, validation, and downstream artifacts.

![Canonical source, validation, export, and publication flow.](output/figures/pipeline_provenance.png){#fig:pipeline width=92% alt="Flowchart from source JSON through strict validation and deterministic generation to exports, the graph, the browser, and the manuscript."}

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
