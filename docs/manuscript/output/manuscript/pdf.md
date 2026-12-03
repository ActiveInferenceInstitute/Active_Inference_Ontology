```{=latex}
\begin{titlepage}
\thispagestyle{empty}
\centering
\vspace*{0.34in}
{\sffamily\bfseries\fontsize{13}{17}\selectfont\color[HTML]{117C75} ONTOLOGY DATA DESCRIPTOR\par}
\vspace{0.24in}
{\sffamily\bfseries\fontsize{35}{41}\selectfont\color[HTML]{12283D} The Active Inference Ontology\par}
\vspace{0.13in}
{\sffamily\fontsize{17}{22}\selectfont\color[HTML]{4C6070} A versioned vocabulary and reproducible release pipeline\par}
\vfill
\includegraphics[width=\linewidth,height=0.64\textheight,keepaspectratio]{docs/manuscript/assets/cover.jpg}
\vfill
{\sffamily\bfseries\large Active Inference Institute\par}
\vspace{0.05in}
{\sffamily\color[HTML]{4C6070} Content release v5\quad\textbullet\quad Manuscript date 2026-07-17\par}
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

![The 429 records in the v5 vocabulary, grouped by curation list and by whether a tag is recorded.](../figures/vocabulary_portrait.png){#fig:vocabulary-portrait alt="Three bars split Core, Entailed, and Supplement records into tagged and untagged segments, each with the source count."}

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

![Every recorded edge meeting Active Inference in the release graph. Arrowheads point to the term mentioned. Policy connects in both directions in this neighborhood.](../figures/term_network.png){#fig:term-network alt="Active Inference has 3 incoming mentions from Policy, Preference, Prior and 8 outgoing mentions to active, Agent, Generative Model, Hypothesis, Inference, Model, Policy, Temporal Depth."}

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

# A guide to the release data {#sec:reading-guide .unnumbered .unlisted}

![Presence of five stored fields across all 429 records. The bottom key distinguishes canonical JSON from the export and browser.](../figures/reading_guide.png){#fig:reading-guide alt="Five horizontal rows contrast populated and empty values for tags, primary definitions, correct examples, incorrect examples, and connection prose. The guide below distinguishes the editable source from reader exports."}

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

Release v5 (May 25, 2023) contains 429 terms and 238 directed mentions. Connection prose appears in 40 records, so the graph reflects both the matching rule and the availability of source text. The downstream Generalized Notation Notation bridge resolves 15 of 64 declared labels under a separate normalization rule. The release and manuscript manifests bind archived files, current artifacts, and render inputs to their recorded digests. The resulting baseline supports citation and reuse, exposes gaps for domain reviewers, and shows which relationships still require semantic curation.

**Keywords** Active inference, controlled vocabulary, ontology engineering, data provenance, reproducible publication

# A Versioned Vocabulary for Active Inference {#sec:introduction}

Active inference connects accounts of perception and action with mathematical tools for probabilistic modeling, approximate inference, and planning [@friston2010; @parr2022; @dacosta2020]. A term list makes this literature easier to navigate, but a spreadsheet label can change and an entry in its connections column can mix technical relations with ordinary prose. A research group citing a particular term and a software project annotating a model both need to know which record a label identifies, where the record came from, and what an exported relation actually asserts.

The Active Inference Ontology publishes the Institute's May 25, 2023 content release as a versioned controlled vocabulary [@activeinferenceontology2023]. The structured source separates term identity, display label, curation status, descriptions, connections, and provenance. The vocabulary portrait in [@fig:vocabulary-portrait] shows how tag coverage varies across the curation lists. This article presents the source and its projections as a data descriptor and evaluates three questions.

1. **Coverage.** Which terms and descriptive fields are present? We report per-list counts, status, and field coverage against explicit denominators.
2. **Graph evidence.** Which links can be reproduced from the connection prose, and how much of the vocabulary do they touch? We reapply the written matching rule and report the source and target counts. For the downstream GNN bridge, we measure how many declared labels resolve.
3. **Release integrity.** Which properties can a consumer verify from a checkout? We describe the checks on source shape, artifact bytes, history, and the four manuscript render receipts.

[@sec:methods] defines these measurements. [@sec:results] reports them for the current release, and [@sec:discussion] explains what they support for curation and downstream reuse.

# Concept Schemes, Formal Ontologies, and Research Provenance {#sec:related-work}

## The role of domain scholarship

Scientific usage can distinguish concepts whose names share words. For example, variational free energy is an objective for approximate posterior inference, whereas expected free energy is evaluated under predicted outcomes in accounts of policy selection [@blei2017; @dacosta2020; @parr2022]. These are useful distinctions for vocabulary curation. A shared phrase can motivate cross-reading, while the mathematical commitments require the cited models and their assumptions.

## Labels, relations, and axioms

Gruber's and Studer's accounts of ontology engineering emphasize explicit specification and maintenance of a shared conceptualization [@gruber1993; @studer1998]. SKOS formalizes a concept-scheme layer with preferred and alternative labels, direct and transitive hierarchy properties, and associative relations [@skos2009]. OWL 2 supports axioms with defined model-theoretic semantics and reasoning over those axioms [@owl2semantics2012]. The present JSON contract records stable term identifiers, display labels, aliases, and relation records specific to the release. A lexical `mentions` edge records a text match. Any mapping to SKOS or OWL would require an explicit decision about the appropriate concept and property semantics.

## Executable evidence and provenance

Computational reproducibility depends on preserving inputs, executable transformations, and enough information about the environment to rerun them [@peng2011; @sandve2013; @wilson2017]. The FAIR principles motivate persistent citation and machine-readable artifacts, with interoperability depending on how another community interprets their identifiers and relations [@wilkinson2016]. PROV-DM describes entities, activities, and agents in a general provenance model [@prov2013]. The repository records a narrower executable chain of source, generator inputs, archive identities, and output digests. This chain is the basis for the integrity claims made here.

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

![Canonical source, validation, export, and publication flow.](../figures/pipeline_provenance.png){#fig:pipeline width=92% alt="Flowchart from source JSON through strict validation and deterministic generation to exports, the graph, the browser, and the manuscript."}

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


![Curation-list sizes and tag coverage in the current release.](../figures/term_composition.png){#fig:composition width=82% alt="Bars split each curation list into tagged and untagged records. Core is fully tagged, Entailed has no tagged records, and most Supplement records are untagged."}

[@tbl:completeness] gives populated counts, missing counts, and coverage across the full vocabulary. [@fig:metadata] shows the same denominator and contrasts the availability of descriptive fields. Core has a tag, a primary definition, and a correct example in every record. The aggregate reflects the many records in Entailed and Supplement with gaps that the source contract permits. In particular, 325 records lack a primary definition and 389 lack connection prose.

| Field | Present | Missing | Coverage |
|---|---:|---:|---:|
| Tag | 74 | 355 | 17.2% |
| Primary definition | 104 | 325 | 24.2% |
| Correct example | 70 | 359 | 16.3% |
| Incorrect example | 70 | 359 | 16.3% |
| Connection text | 40 | 389 | 9.3% |

: Field coverage in the source record model. {#tbl:completeness}


![Counts and coverage of five descriptive fields across all terms.](../figures/metadata_completeness.png){#fig:metadata width=88% alt="Bars show populated counts and percentages over 429 records for tag, primary definition, correct example, incorrect example, and connection prose."}

```{=latex}
\clearpage
```

## Lexical evidence and graph reach

The graph contains 238 directed edges of type `mentions` [@tbl:relations]. Reapplying [@def:mention-graph] to all 429 records produced 0 records with a stored target set different from the reconstructed set. 40 records contain connection prose. In the graph, 40 nodes have outgoing edges, 116 have incoming edges, and the union contains 128 distinct nodes. These measures describe the reach of the recorded prose and the extraction rule.

| Relation type | Edges |
|---|---:|
| mentions | 238 |

: Explicit relation types in the current graph. {#tbl:relations}


[@fig:relations] shows the directed one-hop neighborhood of Active Inference. The query selects the stable ID `term-active-inference` and retains its 3 incoming and 8 outgoing edges across 10 distinct neighbors. Incoming sources are Policy, Preference, Prior. Outgoing targets are active, Agent, Generative Model, Hypothesis, Inference, Model, Policy, Temporal Depth. [@fig:term-network] presents the same selection. Edge directions record which term's prose supplied the match.

![Directed one-hop neighborhood of Active Inference.](../figures/relation_structure.png){#fig:relations width=82% alt="Active Inference has 3 incoming and 8 outgoing directed mentions linking 10 distinct neighbors."}

For comparison, the GNN bridge resolves 15 of 64 declared downstream labels, with 49 remaining unresolved. This count uses the normalized-label rule in [@eq:gnn-match]. The graph contains directed relations between ontology records, while the bridge links some external vocabulary labels to stable ontology IDs.

## Archived releases and current integrity

The historical entries in [@tbl:releases] and [@fig:release] identify earlier spreadsheets and other archived materials. The current entry identifies the structured release v5. [@tbl:artifacts] shows filenames and SHA-256 prefixes. The release manifest stores the full digests evaluated by the check in [@prop:release-integrity]. [@fig:validation] shows the source contract, release counts, and digest evidence.

![Historical evidence and the current structured release in manifest order.](../figures/release_history.png){#fig:release width=88% alt="A publication sequence shows four archived historical entries followed by the current structured release v5. The manifest records dates where available."}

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
| source | `ontology.source.json` | `5ce48583956e…` |
| spreadsheet-export | `Ontology_v5_May_25_2023.csv` | `6d8c24975463…` |
| export | `ontology.json` | `7d1ef87d4f26…` |
| site | `site/index.html` | `206efc2fb627…` |
| schema | `schemas/source-v2.json` | `6c6bf6235c49…` |
| schema | `schemas/export-v2.json` | `f6591a1a5c9c…` |
| schema | `schemas/manifest-v2.json` | `5797225849a5…` |

: Current-release artifact closure. {#tbl:artifacts}

# Interpretation, Reuse, and Curation Limits {#sec:discussion}

## Reasoning with a lexical graph

The graph records language used in curated connection prose. In release v5, for example, the connection record for `Expected Free Energy` contains its own label. The self-edge rule suppresses a loop, while independent boundary matches yield links to `Free Energy`, `free`, and `energy`. A reader can explain each edge from the text. Its presence supplies evidence that a label occurs, and domain scholarship still determines how the corresponding concepts are related [@dacosta2020; @parr2022]. This is why the graph is useful for navigation and review even when the vocabulary lacks a curated hierarchy.

Sparse text constrains interpretation in the other direction. A node with no outgoing edges may lack connection prose entirely. A node with no incident edge has no match under this procedure and may still be scientifically related to many terms. Connectivity, centrality, and the apparent prominence of a term in the focal view all depend on source coverage and the matching rule. The graph profile is therefore a description of this snapshot.

## Reuse, provenance, and quality

Consumer software can pin a release and join records on the identifiers in [@def:term-identity]. The GNN resolution count tests where the current normalization rule can supply a unique join. An unresolved result identifies work for an integration reviewer, who may need a label revision or an explicit mapping. The normalization check establishes a string match, while conceptual equivalence requires domain review.

The checks in [@prop:release-integrity] tie the structured release to its source and recorded bytes. They support independent comparison of the same artifacts and make stale projections visible. The manifests establish byte agreement with a reference whose origin a consumer can identify and verify. The documented rendering environment also matters for byte comparison, particularly rasterizer, font, and publication-tool versions.

## Scope of the snapshot and future curation

The release describes the May 2023 content snapshot. Earlier files remain archive evidence, and their absence of a v2 validation result is recorded explicitly. Some terms lack tags, primary definitions, examples, or connection text. [@tbl:completeness] quantifies these gaps for readers selecting terminology or a subset for reuse.

The source contract can carry curated relation types such as `broader`, `narrower`, `part_of`, and `causes`. Publishing such edges would require evidence for the particular semantics, review of their direction and scope, and tests of the resulting graph. Additional proposals could address multilingual labels, explicit mappings to external identifiers, or a SKOS or OWL serialization. Each change would require a stated policy for existing identifiers, relation semantics, and provenance.

# A Baseline for Auditable Ontology Curation {#sec:conclusion}

The current release gives the Active Inference community a versioned vocabulary with stable identities, traceable descriptive records, a directed lexical graph, and verified publication artifacts. Coverage is uneven across lists and connection prose is concentrated in a small fraction of records. These are measured properties of the snapshot and provide a baseline for future curation.

Downstream consumers can pin the publication, join records by identifier, and inspect the prose behind individual graph edges. Curators can use the same evidence to prioritize missing documentation and review proposed semantic relations. Both uses benefit from keeping the cited vocabulary, its graph projection, and the checks that establish their byte identity available together.

# Regenerating and Verifying the Publication {#sec:reproducibility}

## Verify the data and its projections

Use a disposable checkout from the repository root with Python 3.11 or later, Pandoc and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate strictly validates the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. `./run.sh gnn` checks conformance against the pinned downstream parser.

![Source and manifest evidence for the current release.](../figures/validation_integrity.png){#fig:validation width=88% alt="An evidence panel lists the source schema, 429 terms, 8 tags, 238 directed edges, the source digest prefix, and the number of current artifact digests."}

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

Use `./run.sh manuscript` to verify the stored publication. The manuscript manifest records input hashes, every generated figure and resolved section digest, and the output digests and receipts for each of the four formats. With `MANUSCRIPT_PORTABLE_CHECK=1` the check verifies stored PNG hashes and figure-input fingerprints while omitting a comparison with newly rasterized PNGs. The receipts document the particular render environment and the bytes it produced.

## Inspect and cite the release

[@fig:reading-guide] shows which data fields readers can inspect and how they relate to the publication artifacts. The browser at `site/index.html` embeds the export projection computed from `ontology.source.json`. After locating a term, use its stable ID to find the record in `ontology.json` and its source provenance. The manuscript adds measured summaries of the same release. The CSV supports spreadsheet use and carries the original eight-column projection.

Cite the archived content release with its version-specific DOI [@activeinferenceontology2023]. When relying on a generated v2 artifact, include its repository revision and recorded digest. The contents of `releases.json` identify release filenames and full digests. Give the stable ID and the release version when a reader needs to recover a particular term.

# References {#sec:references .unnumbered}

The bibliography includes the persistent identifier for the ontology content release, the scientific literature that defines its scope, and the standards used to interpret the publication contract.
