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
