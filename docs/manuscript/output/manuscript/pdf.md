```{=latex}
\begin{titlepage}
\thispagestyle{empty}
\centering
\vspace*{0.20in}
{\sffamily\bfseries\fontsize{13}{17}\selectfont\color[HTML]{B41218} Daniel Ari Friedman\par}
{\sffamily\fontsize{11}{14}\selectfont\color[HTML]{343434} Active Inference Institute\par}
\vspace{0.09in}
{\bfseries\fontsize{32}{39}\selectfont\color[HTML]{111111} The Active Inference Ontology\par}
\vspace{0.13in}
{\sffamily\fontsize{17}{22}\selectfont\color[HTML]{343434} From vocabulary records to state-space models\par}
\vfill
\includegraphics[width=\linewidth,height=0.64\textheight,keepaspectratio]{docs/manuscript/output/figures/cover.pdf}
\vfill
{\sffamily\bfseries\large Vocabulary \quad / \quad Directed graph \quad / \quad Model semantics\par}
\vspace{0.05in}
{\sffamily\color[HTML]{343434} Content release v5\quad\textbullet\quad Manuscript date 2026-12-21\par}
\end{titlepage}
\setcounter{page}{2}
```

```{=latex}
\clearpage
\thispagestyle{empty}
\begin{lrbox}{\ontologypagebox}
\begin{minipage}{\textwidth}
\floatplacement{figure}{H}
\setkeys{Gin}{width=\linewidth,height=0.76\textheight,keepaspectratio}
```

# Vocabulary portrait {#sec:vocabulary-portrait .unnumbered .unlisted}

![Core supplies most tags despite containing the fewest terms. Stacked count bars show tag presence in each curation list, including 74 tagged terms among 429 records. Ranked bars give the frequencies of the 8 tag values.](../figures/vocabulary_portrait.png){#fig:vocabulary-portrait alt="Core is fully tagged, Entailed is untagged, and Supplement contains many records with few tags. A second panel ranks the tag values by how often they occur."}

```{=latex}
\end{minipage}
\end{lrbox}
\ifdim\dimexpr\ht\ontologypagebox+\dp\ontologypagebox\relax>\textheight
  \PackageError{ontology}{Visual frontmatter exceeds one page}{Shorten the plate heading or caption.}
\fi
\noindent\usebox{\ontologypagebox}
\clearpage
```

```{=latex}
\clearpage
\thispagestyle{empty}
\begin{lrbox}{\ontologypagebox}
\begin{minipage}{\textwidth}
\floatplacement{figure}{H}
\setkeys{Gin}{width=\linewidth,height=0.76\textheight,keepaspectratio}
```

# A directed term network {#sec:term-network .unnumbered .unlisted}

![The Active Inference neighborhood. Policy appears once as a neighbor and twice as an edge endpoint. Arrows point toward mentioned terms. The locator strips show 11 focal edges among 238 graph edges and 128 connected terms among 429 source records.](../figures/term_network.png){#fig:term-network alt="Three sources point toward Active Inference and eight outgoing arrows point away from it. Policy is a neighbor in both directions. The panel also reports 40 distinct sources, 116 targets, and 5 reciprocal pairs in the full graph."}

```{=latex}
\end{minipage}
\end{lrbox}
\ifdim\dimexpr\ht\ontologypagebox+\dp\ontologypagebox\relax>\textheight
  \PackageError{ontology}{Visual frontmatter exceeds one page}{Shorten the plate heading or caption.}
\fi
\noindent\usebox{\ontologypagebox}
\clearpage
```

```{=latex}
\clearpage
\thispagestyle{empty}
\begin{lrbox}{\ontologypagebox}
\begin{minipage}{\textwidth}
\floatplacement{figure}{H}
\setkeys{Gin}{width=\linewidth,height=0.76\textheight,keepaspectratio}
```

# One record across the release {#sec:reading-guide .unnumbered .unlisted}

![The Accuracy record, traced from spreadsheet row 2 to its preserved note and two extracted mentions. The lower panel compares three other records in one binary model. The ID is stable across files. The equations determine what each score measures.](../figures/reading_guide.png){#fig:reading-guide alt="The note reads “Accuracy is the inverse of Uncertainty”. Below it, the two extracted targets are inverse and Uncertainty. A separate binary example gives variational, expected and generalized free energies of 0.693147, 0.143841 and 0.823959 nats."}

```{=latex}
\end{minipage}
\end{lrbox}
\ifdim\dimexpr\ht\ontologypagebox+\dp\ontologypagebox\relax>\textheight
  \PackageError{ontology}{Visual frontmatter exceeds one page}{Shorten the plate heading or caption.}
\fi
\noindent\usebox{\ontologypagebox}
\clearpage
```

```{=latex}
\clearpage
\thispagestyle{empty}
\begin{lrbox}{\ontologypagebox}
\begin{minipage}{\textwidth}
\floatplacement{figure}{H}
\setkeys{Gin}{width=\linewidth,height=0.76\textheight,keepaspectratio}
```

# Matching GNN labels {#sec:gnn-bridge .unnumbered .unlisted}

![Each mark represents one declared GNN label. The bridge resolves 16 labels to 14 distinct ontology IDs. The baseline preserves punctuation and word boundaries. Preference and Preferences share a target.](../figures/gnn_bridge.png){#fig:gnn-bridge alt="Among 64 labels, 8 match under both rules, 8 under the bridge alone, 0 under the baseline alone and 48 under neither. Preference and Preferences converge on term-preference."}

```{=latex}
\end{minipage}
\end{lrbox}
\ifdim\dimexpr\ht\ontologypagebox+\dp\ontologypagebox\relax>\textheight
  \PackageError{ontology}{Visual frontmatter exceeds one page}{Shorten the plate heading or caption.}
\fi
\noindent\usebox{\ontologypagebox}
\clearpage
```

```{=latex}
\tableofcontents
\clearpage
```

# Abstract {#sec:abstract .unnumbered}

Researchers and software need a stable way to cite the Active Inference Ontology and trace its graph back to the historical terms list. We describe a versioned vocabulary that assigns persistent identifiers, preserves connection prose and spreadsheet provenance, and publishes checked JSON, CSV, browser, and manuscript artifacts. We assess how much of the source is documented, how the migration produces directed links, and which publication properties can be verified from the release.

Release v5 contains 429 terms and 238 directed mentions, derived from 40 records with connection prose. Core receives 111 mentions. Uniform target availability with each source's edge count held fixed would allocate 35.1 to Core. The concentration persists when the rule retains only maximal matching spans, with 84 of 172 remaining edges targeting Core. A separate normalization comparison resolves 16 of 64 downstream labels, compared with 8 under case folding and whitespace collapse. A binary state-space example shows why mapping names alone leaves scientific choices open. Changing the candidate future belief can lower generalized free energy while expected free energy stays fixed. A second test compares controlled models over every finite observation sequence. A one-state coin and a two-state sensor pass this test yet assign different expected free energies to the same experiment. A sensor with memory agrees on each first reading and fails on the second.

**Keywords** Active inference, controlled vocabulary, ontology engineering, data provenance, reproducible publication

# A Versioned Vocabulary for Active Inference {#sec:introduction}

Active inference connects accounts of perception and action with mathematical tools for probabilistic modeling, approximate inference, and planning [@friston2010; @parr2022; @dacosta2020]. A term list makes this literature easier to navigate, but a spreadsheet label can change and an entry in its connections column can mix technical relations with ordinary prose. A research group citing a particular term and a software project annotating a model both need to know which record a label identifies, where the record came from, and what an exported relation actually asserts.

The Active Inference Ontology publishes the Institute's May 25, 2023 content release as a versioned controlled vocabulary [@activeinferenceontology2023]. The structured source separates term identity, display label, curation status, descriptions, connections, and provenance. The vocabulary portrait in [@fig:vocabulary-portrait] shows how tag coverage varies across the curation lists. We examine three questions about the data, then use a state-space model to test what a successful name match leaves unspecified.

1. **Coverage.** Which descriptive fields are recorded, and how does their availability vary among curation lists? We report populated fields against a denominator of source records within each list and across the release.
2. **Graph structure and sensitivity.** How do mentions run among the curation lists, given unequal list sizes and note coverage? We reconstruct the stored graph, compare incoming counts with an outdegree-preserving uniform-target reference, and repeat the lexical analysis with a rule that discards contained spans. We also measure how many downstream labels resolve under two normalizations.
3. **Release integrity.** Which properties can a consumer verify from a checkout? We describe the checks on source shape, artifact bytes, history, and the four manuscript render receipts.

[@sec:methods] defines these measurements. [@sec:results] reports them for the current release, and [@sec:discussion] explains what they support for curation and downstream reuse.

The study uses the full released dataset and the pinned declared GNN labels. Its unit of observation is a source record, relation, or declared label, as appropriate. It evaluates published evidence and algorithmic choices within this release. Mapping quality across scientific traditions would require a separate set of expert judgments.

# Concept Schemes, Formal Ontologies, and Research Provenance {#sec:related-work}

## The role of domain scholarship

Scientific usage can distinguish concepts whose names share words. For example, variational free energy is an objective for approximate posterior inference, whereas expected free energy is evaluated under predicted outcomes in accounts of policy selection [@blei2017; @dacosta2020; @parr2022]. Parr and Friston [@parr2019] also treat future outcomes as latent variables in a generalized objective. A model reader needs to know whether a distribution is conditioned on observations, propagated through a transition or supplied as a candidate for optimization. Even the same state variable can have different laws under filtering and smoothing because the latter can condition on later observations [@sarkka2023].

## Labels, relations, and axioms

Gruber treats an explicit specification of a conceptualization as a basis for sharing and translating ontology commitments [@gruber1993]. Studer and colleagues emphasize formal specification and shared understanding [@studer1998]. SKOS formalizes a concept-scheme layer with preferred and alternative labels, direct and transitive hierarchy properties, and associative relations [@skos2009]. OWL 2 supports axioms with defined model-theoretic semantics and reasoning over those axioms [@owl2semantics2012]. The present JSON contract records stable term identifiers, display labels, aliases, and relation records specific to the release. A lexical `mentions` edge records a text match. A mapping to SKOS or OWL would require an explicit decision about the appropriate concept and property semantics.

These technologies support distinct checks. JSON Schema describes document structure and permitted values [@jsonschema2020]. SHACL validates RDF data graphs against shapes, including property value and cardinality requirements for selected focus nodes [@shacl2017]. OWL 2 reasoning depends on the interpretations permitted by the encoded axioms. The release uses JSON Schema and executable cross-record checks because its published object is a structured vocabulary and an evidence-bearing graph. It supplies the identity and provenance needed for later mappings and for evaluating the effect of those mappings.

Cross-vocabulary matching adds another layer. SSSOM represents a mapping with identified subject and object, a predicate, and metadata about how it was derived [@matentzoglu2022]. That model helps explain why a uniquely normalized label is a useful candidate for integration review. A reviewer can then document the claimed relation, the evidence, and the curation method for the particular mapping. The GNN bridge reports the mechanically resolved candidates and the declared labels still unresolved by its rule.

## Executable evidence and provenance

Computational reproducibility concerns repeating an analysis with the same inputs and methods, while replication concerns a new study and its evidence [@nasem2019]. The publication workflow records inputs, executable transformations, and the environment that produced the reader artifacts [@peng2011; @sandve2013; @wilson2017]. FAIR principles motivate persistent citation and machine-readable artifacts, with interoperability depending on how another community interprets their identifiers and relations [@wilkinson2016]. PROV-DM describes entities, activities, and agents in a general provenance model [@prov2013]. Here, a render receipt connects identified inputs, an invocation, a toolchain, and one output digest. This makes the observed computation inspectable within the publication's provenance scope.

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

![Separate verification paths for the ontology release and manuscript. Arrows trace release projections and hashes, then the four manuscript renders and their per-format receipts.](../figures/pipeline_provenance.png){#fig:pipeline width=92% alt="The upper lane checks and projects the canonical source, then verifies release hashes. The lower lane uses checked release evidence and authored text to render and verify PDF, HTML, DOCX, and EPUB."}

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

# Coverage, Connectivity, and Release Integrity {#sec:results}

## Vocabulary composition and documentation coverage

The source contains 429 terms distributed across three lists (Core=64, Entailed=73, Supplement=292), all with status `published`. The status field supports future draft, deprecated, merged, and retired records under the same export contract. [@tbl:profile] reports the release totals. [@fig:composition] shows list size and distinguishes tagged from untagged records within each list. The lists describe how the vocabulary was curated.

| Measure | Value |
|---|---:|
| Terms | 429 |
| Explicit relations | 238 |
| Distinct tags | 8 |
| Core terms | 64 |
| Entailed terms | 73 |
| Supplement terms | 292 |
| Published terms | 429 |

: Profile of the current ontology release. {#tbl:profile}


![Each list's share of all 429 source records and of the 74 with tags. Paired marks compare the two denominators on a common percentage scale.](../figures/term_composition.png){#fig:composition width=82% alt="Supplement dominates the full vocabulary. Core dominates the tagged subset with 64 of 74 tagged records. Entailed contributes no tagged records."}

```{=latex}
\clearpage
```

[@tbl:completeness] gives populated counts, missing counts, and coverage across the full vocabulary. [@tbl:coverage-by-list] preserves the per-list denominators shown in [@fig:metadata]. Core has a tag, primary definition, and correct example in every record. Connection prose is present in 36 of 64 Core records, 0 of 73 Entailed, and 4 of 292 Supplement. This concentration shapes how the source graph should be read. The smaller number of notes in the other lists reduces the opportunity for their terms to supply outgoing lexical edges.

| Field | Present | Missing | Coverage |
|---|---:|---:|---:|
| Tag | 74 | 355 | 17.2% |
| Primary definition | 104 | 325 | 24.2% |
| Correct example | 70 | 359 | 16.3% |
| Incorrect example | 70 | 359 | 16.3% |
| Connection text | 40 | 389 | 9.3% |

: Field coverage in the source record model. {#tbl:completeness}


| List | Terms | Tag | Primary def. | Correct ex. | Incorrect ex. | Connection text |
|---|---:|---:|---:|---:|---:|---:|
| Core | 64 | 64 | 64 | 64 | 64 | 36 |
| Entailed | 73 | 0 | 6 | 0 | 0 | 0 |
| Supplement | 292 | 10 | 34 | 6 | 6 | 4 |

: Populated fields by curation list. {#tbl:coverage-by-list}


![Coverage of five descriptive fields in the ontology source, by curation list and overall. Cell bar length represents the populated fraction. Labels give counts and percentages against column denominators. Connection prose is recorded for 40 of 429 terms.](../figures/metadata_completeness.png){#fig:metadata width=88% alt="Core has the highest coverage in all five fields. The last column pools all three curation lists."}

## Lexical evidence and graph reach

The graph contains 238 directed edges of type `mentions` [@tbl:relations]. Reapplying [@def:mention-graph] to all 429 records produced 0 records with a stored target set different from the reconstructed set. 40 records contain connection prose. In the graph, 40 nodes have outgoing edges, 116 have incoming edges, and the union contains 128 distinct nodes. There are 301 isolated records and 5 reciprocally connected pairs. The measurements describe recorded prose and lexical matches at different grains.

| Relation type | Edges |
|---|---:|
| mentions | 238 |

: Explicit relation types in the current graph. {#tbl:relations}


[@fig:term-network] shows the one-hop neighborhood of `term-active-inference`. It has 3 incoming edges and 8 outgoing edges across 10 distinct neighbors. Incoming sources are Policy, Preference, Prior. Outgoing targets are active, Agent, Generative Model, Hypothesis, Inference, Model, Policy, Temporal Depth.

## Directional structure across curation lists

[@tbl:relation-mixing] and [@fig:relations] show both endpoints of every mention. Core supplies 212 outgoing edges and receives 111 incoming edges. Given each source's observed outdegree and the list sizes, the uniform-target reference would allocate 35.1 incoming edges to Core. Entailed receives 48 edges despite supplying none. Overall, 131 of 238 edges connect different lists.

| Source list | Core | Entailed | Supplement | Outgoing |
|---|---:|---:|---:|---:|
| Core | 99 | 42 | 71 | 212 |
| Entailed | 0 | 0 | 0 | 0 |
| Supplement | 12 | 6 | 8 | 26 |
| Incoming | 111 | 48 | 79 | 238 |

: Directed mention counts by source and target curation list. {#tbl:relation-mixing}


![The 238 stored mentions by source and target curation list. Cells report counts and shares of each source row. Tone encodes row share, and margins report exact totals. Core supplies 212 edges.](../figures/relation_structure.png){#fig:relations width=82% alt="Core receives the largest number of mentions. Entailed receives 48 edges, and its outgoing row is empty of mentions."}

## Sensitivity to lexical choices

Under the maximal-span rule in [@eq:maximal-mentions], 172 edges remain. The variant removes 66 edges and changes the target sets of 24 of the 40 source records with prose. Core still receives 84 edges, close to half the retained graph. In the Active Inference note, the variant drops `Model` because its match is contained within `Generative Model`. The published rule retains both hits.

The GNN bridge resolves 16 of 64 declared labels under [@eq:gnn-match], with 48 unresolved. Under the baseline that retains punctuation and collapses whitespace, 8 labels have a unique match. For example, the current bridge can match `TransitionMatrix` to the alias `Transition Matrix` after removing spaces.

[@fig:gnn-bridge] separates the 8 labels resolved by both rules from the 8 resolved by the bridge alone. In this vocabulary, 0 labels resolve only under the baseline and 48 under neither rule. The bridge reaches 14 distinct IDs. Two pairs share targets. `Preference` and `Preferences` map to `term-preference`. Both `LikelihoodMapping` and `LikelihoodMatrix` map to `term-likelihood`.

The likelihood aliases identify the conditional observation law across models. In a discrete model, column $s$ of the matrix gives the distribution of outcomes given state $s$. Fixing the observed outcome selects a row and gives the likelihood across states. A continuous observation model can specify a density without a finite matrix. The shared ID alone tells a reader neither the array shape nor the order of its axes.

## A repeat reading distinguishes memory from independent noise

A one-state process tosses a fair coin at each step. A second process stores a bit, replaces it with a fresh fair bit at every step and reports the new bit. Both accept the controls hold and reset. Starting from a uniform bit, the paired rows for the empty sequence and a hold followed by zero are $(1,1/2,1/2)$ and $(1/2,1/2,0)$. Their difference is the row for a hold followed by one. Under either action every successor is a multiple of one of the two report rows. The two retained rows certify equal observation probabilities at every length by [@eq:trace-test].

Now let hold preserve the stored bit and let reset draw a new one. Every one-step probability still agrees. Two holds yielding two zeros have masses $1/4$ for the coin and $1/2$ for the persistent bit. A single reset between readings removes this difference. The control sequence is part of the evidence.

## Archived releases and current integrity

The historical entries in [@tbl:releases] and [@fig:release] identify earlier spreadsheets and other archived materials. The current entry identifies the structured release v5. [@tbl:artifacts] shows filenames and SHA-256 prefixes. The release manifest stores the full digests evaluated by the check in [@prop:release-integrity]. [@fig:validation] shows the source contract, release counts, and digest evidence.

![Artifact inventory by release entry in releases.json. Version order follows the manifest. Bar height counts tracked files, and labels give dates where recorded. The 4 archives list 3, 3, 5, and 2 files, and the current release lists 7.](../figures/release_history.png){#fig:release width=88% alt="Among the archives, v3 has the most recorded files. The current structured release has the tallest bar. The first three archive dates are unrecorded."}

| Release | Label | Date | State |
|---|---|---|---|
| v1 | Terms list candidate | not recorded | archived |
| v2 | T2.D1.L1.E1 | not recorded | archived |
| v3 | Version 3 | not recorded | archived |
| v4 | 12-12-2022 snapshot | 2022-12-12 | archived |
| v5 | May 25, 2023 | 2023-05-25 | current |

: Release lineage recorded by the manifest. {#tbl:releases}


| Kind | Path | SHA-256 prefix |
|---|---|---|
| source | `ontology.source.json` | `d6649d873a11…` |
| spreadsheet-export | `Ontology_v5_May_25_2023.csv` | `6d8c24975463…` |
| export | `ontology.json` | `6b9539868d7d…` |
| site | `site/index.html` | `d3fc63baa7bb…` |
| schema | `schemas/source-v2.json` | `6c6bf6235c49…` |
| schema | `schemas/export-v2.json` | `f6591a1a5c9c…` |
| schema | `schemas/manifest-v2.json` | `5797225849a5…` |

: Current-release artifact closure. {#tbl:artifacts}

# Interpretation, Reuse, and Curation Limits {#sec:discussion}

## Reasoning with a lexical graph

Reading the note alongside its edges helps explain the mixing matrix. The Core record `Accuracy` says “Accuracy is the inverse of Uncertainty” in [@fig:reading-guide]. The extractor produces a Core-to-Core edge to `Uncertainty` and a Core-to-Entailed edge to `inverse`. Both edges document a string match. A curated inverse relation would require a separate interpretation of how the terms are used. The scientific literature helps a reviewer make this distinction when the same words name different objectives, as in variational and expected free energy [@dacosta2020; @parr2022].

The sensitivity analysis makes the matching decision explicit. Keeping nested labels preserves every independently reproducible text hit and can yield separate entries for a longer phrase and its constituent words. Keeping only maximal spans prioritizes the most specific observed expression but can drop a potentially useful shorter term. The retained-edge counts measure sensitivity to the lexical rule. Estimating precision or recall would require independent judgments about intended terms and a protocol for resolving disagreements.

The Core target concentration exceeds the allocation expected from list size and observed source activity under the uniform reference. That gap prioritizes inspection of Core label usage in the recorded notes. The reference gives equally available status to every eligible target, while actual labels differ in length, overlap, and how often authors use them. Documentation is also uneven across lists. It gives Entailed terms the possibility of being targets without supplying evidence for outgoing edges. The matrix therefore characterizes directional lexical exposure in the released artifact. Claims about semantic centrality or assortative preference would require a study with independently defined relations, comparable documentation opportunities, and an appropriate statistical model [@newman2003].

## What a model annotation must specify

Consider a finite state-space model. At the observed time write $p(s,o)$ for joint mass at the measured outcome $o$ and $q$ for the trial state law. Fix the previous state law $h$ for a one-step forecast under policy $\pi$. The transition $B_\pi(s' \mid s)$ gives $r_\pi(s')=\sum_s h(s)B_\pi(s' \mid s)$. For the future sensor $A_s$, let $m_b=\sum_s b(s) A_s$ be the outcome law under a candidate state law $b$. Let $c$ be normalized outcome preferences. We use positive forecast and preference masses, $q$ supported on the observed joint slice, natural logarithms and zero contributions for zero weights.

For a fixed policy, suppress $\pi$ on $r$. Following the finite risk and ambiguity decomposition in [@parr2019, equations 19–20], define the observed, predictive and candidate-dependent quantities in [@eq:three-objectives].

$$
\begin{aligned}
F(q;o)&=\sum_s q(s)\log \frac{q(s)}{p(s,o)},\\
G(r)&=D_{\mathrm{KL}}(m_r\Vert c)+\sum_s r(s)H(A_s),\\
J(b)&=D_{\mathrm{KL}}(b\Vert r)+G(b),\\
\mathcal F(q,b)&=F(q;o)+J(b).
\end{aligned}
$$ {#eq:three-objectives}

Here $H$ denotes entropy. In $G(b)$ we evaluate the same risk and ambiguity expression under $b$, recomputing the outcome marginal. The policy's predictive expected free energy remains $G(r)$. Variational free energy $F$ retains the evidence factor in the joint mass. For a single policy, generalized free energy $\mathcal F$ includes the observation and the future contribution $J$. With multiple policies, average the conditional objectives under policy weights and add the KL divergence of those weights from the policy prior.

::: {.proposition #prop:energy-gap title="A change of candidate can raise or lower the future cost"}
In [@eq:three-objectives], $J(r)=G(r)$. If the sensor rows coincide, then $J(b)-G(r)=D_{\mathrm{KL}}(b\Vert r)$, since both the induced outcome law and conditional entropy stay fixed. For an identity sensor, $J(b)=D_{\mathrm{KL}}(b\Vert r)+D_{\mathrm{KL}}(b\Vert c)$. Set $Z=\sum_s \sqrt{r(s)c(s)}$ and $b^*(s)=\sqrt{r(s)c(s)}/Z$. Expanding both log ratios gives $J(b)=2D_{\mathrm{KL}}(b\Vert b^*)-2\log Z$. Thus $J(b^*)<J(r)$ whenever $r$ and $c$ differ.
:::

For the example in [@fig:reading-guide], use joint masses $(1/4,1/4)$ and a uniform recognition law. A reset transition makes $r$ uniform. The future sensor reveals the state and $b=c=(3/4,1/4)$. The observed cost is 0.693147 nats and the forecast cost is 0.143841 nats. At this candidate the full generalized cost is 0.823959 nats, below the sum of the first two scores. The displayed candidate illustrates the sign in [@prop:energy-gap] and need not minimize the objective.

The three records have distinct identifiers. The reviewed GNN declarations bind the variational and expected labels. They lack a declaration for generalized free energy. A consumer can carry that identifier separately with the equation and conditioning information. Generalized coordinates describe a state representation and alone imply no choice of objective.

## Which quantities survive a change of latent representation?

The agreement in [@eq:trace-test] extends to controllers that sample actions from the same law given the public history. For each sequence, multiply the two equal probabilities by the same product of action probabilities. A controller with private access to the hidden bit need not satisfy this premise.

Return to the two equivalent models. A single zero has probability $1/2$ in both, so exact-posterior $F$ in [@eq:three-objectives] is $\log 2$ nats. Uniform preferences make the outcome risk zero in both. Given the next hidden state, the coin still carries $\log 2$ nats of ambiguity while the fresh bit determines the reading. The two $G$ values are therefore $\log 2$ and zero. An implementation may preserve every observable prediction and change what counts as information about a latent variable. Transferring a policy score requires checking that variable, the objective and its conditioning law.

## Reuse, provenance, and quality

Consumer software can pin a release and join records on the identifiers in [@def:term-identity]. The normalization comparison shows a gain in candidate joins when spaces and punctuation are ignored. The same relaxation can produce collisions or conceal distinctions in another vocabulary, especially across scripts. A bridge user can inspect the recorded labels and aliases before deciding which equivalence, broader, narrower, or relatedness claim is appropriate. A reviewable mapping can record its asserted predicate, the justification, and both source releases [@matentzoglu2022].

The checks in [@prop:release-integrity] tie the structured release to its source and recorded bytes. An internally consistent set of hashes establishes integrity relative to a reference. For reproducibility, cite a reviewable repository revision or archive reference that identifies the inputs independently of the downloaded copy [@nasem2019].

## Scope of the snapshot and future curation

The release describes the May 2023 content snapshot. Earlier files remain archive evidence, and their absence of a v2 validation result is recorded explicitly. [@tbl:coverage-by-list] quantifies field presence. A definition's presence says that text was recorded. Assessment of correctness, adequate explanation, and coverage of current scientific usage requires expert review against a defined scope.

The source contract can carry curated relation types such as `broader`, `narrower`, `part_of`, and `causes`. A follow-up curation study could stratify reviewed source notes by list, annotate intended targets and relation types independently, then adjudicate disagreements. This would separate the problem of recognizing a mention from deciding a semantic relation. A SKOS or OWL projection could use reviewed edges and an explicit mapping policy, with validation scoped to the chosen representation [@skos2009; @owl2semantics2012; @shacl2017].

# A Baseline for Auditable Ontology Curation {#sec:conclusion}

The current release links stable term identities to their spreadsheet provenance, connection notes, and published artifacts. Directed mentions concentrate on Core targets even after accounting for list size and when contained label matches are suppressed. Cross-list mentions remain common, and Entailed terms illustrate how records can be visible as targets without contributing notes. Together these findings identify where lexical exposure and documentation warrant separate review.

Downstream consumers can pin the publication, join records by identifier, and inspect the prose behind individual graph edges. Curators can use the same evidence to prioritize missing documentation and review proposed semantic relations. Both uses benefit from keeping the cited vocabulary, its graph projection, and the checks that establish their byte identity available together.

The binary model gives a practical test for a proposed correspondence. Keep the forecast fixed, change the future candidate and recompute its predicted outcomes. A reported score that changes under this intervention requires an explicit account of where that candidate enters the objective. A vocabulary link alone cannot supply that account.

# Regenerating and Verifying the Publication {#sec:reproducibility}

## Verify the data and its projections

This manuscript edition is dated 2026-12-21 and describes the ontology content release v5, dated 2023-05-25. Work from the repository root in a disposable checkout with Python 3.11 or later, Pandoc, and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate strictly validates the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. `./run.sh gnn` checks conformance against the pinned downstream parser.

![Digest checks in releases.json, grouped by evidence type. The panel separates 7 current files from 13 historical files and reports the current manifest's validation summary.](../figures/validation_integrity.png){#fig:validation width=88% alt="Current digest checks are grouped into one source, three projections, and three schemas. Historical hashes have a separate check. The summary reports 429 terms, 8 tags, and 238 relations."}

## Rebuild all four editions

The manuscript render regenerates the resolved Markdown and figures, produces PDF, HTML, DOCX, and EPUB, and then verifies the results.

```text
./run.sh render
```

The byte comparison in [@eq:freshness] uses the same data and generation inputs as [@eq:deterministic-generation]. Let $p_k$ be the path where artifact $k$ was written.

$$
\operatorname{Fresh}(k) \Longleftrightarrow
 \operatorname{bytes}(p_k)=F_k(D_k,C_k).
$$ {#eq:freshness}

Use `./run.sh manuscript` to verify the stored publication. The read-only check uses the edition date in the generated `edition.json`. A deliberate rebuild uses the current publication date unless given `render --format all --date YYYY-MM-DD`. Pass the recorded date when attempting to reproduce a particular edition. The ontology source release date stays part of the data provenance.

The manuscript manifest records input hashes, generated figure and resolved section digests, and the output digest and receipt for each format. A local replay may differ in rasterizer, fonts, or Pandoc or TeX version. These inputs can change image bytes, layout, or the output package even when the source measurements agree. With `MANUSCRIPT_PORTABLE_CHECK=1` verification checks stored figure and cover hashes and figure-input fingerprints while omitting byte comparisons against newly generated images. That mode supports integrity checks across hosts. Comparison against a particular render requires the recorded edition date and toolchain [@nasem2019; @sandve2013].

## Reproduce the state-space example

Run `python3 scripts/free_energy_example.py` to recover the three term identifiers, the pinned label bindings and the scores in [@fig:reading-guide]. The manuscript uses the same calculation for the figure and numerical discussion. Compare the joint masses, reset law, sensor orientation, preference normalization and candidate in [@eq:three-objectives] before comparing scores from another implementation.

## Replay the controlled experiments

Run `python3 -m scripts.trace_equivalence` from the source root. The report checks seven labels against the reader revision and exported identifiers. It gives basis words for the fresh bit and a distinguishing word with both exact masses for the persistent bit. Run `python3 -m unittest discover -s tests -p test_trace_equivalence.py` for direct enumeration of small hidden paths, altered certificates and the two objective values. This example compares mathematical kernels. Native parsers require a separate test of axis order, control timing and observation semantics.

## Inspect and cite the release

[@fig:reading-guide] traces `term-accuracy` from the source note and row to its two exported links and browser record. The browser at `site/index.html` embeds the projection computed from `ontology.source.json`. The same ID locates the full record in `ontology.json`. The CSV provides the original eight-column spreadsheet projection. To audit a cell in [@tbl:relation-mixing], resolve both IDs for each `mentions` edge and count their ordered pair of curation lists, using the checked source as in `scripts/manuscript_analysis.py`.

Cite the archived content release with its version-specific DOI [@activeinferenceontology2023]. When relying on a generated v2 artifact, include its repository revision and recorded digest. The contents of `releases.json` identify release filenames and full digests. Give the stable ID and the release version when a reader needs to recover a particular term.

# References {#sec:references .unnumbered}

The bibliography includes the persistent identifier for the ontology content release, the scientific literature that defines its scope, and the standards used to interpret the publication contract.
