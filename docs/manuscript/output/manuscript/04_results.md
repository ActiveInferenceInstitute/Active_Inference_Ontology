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


![Tag coverage among the 429 source records. One bar per curation list encodes total records and the tagged share. Direct labels show tagged counts, per-list denominators, and percentages. Core is 64 of 64, Entailed 0 of 73, and Supplement 10 of 292.](../figures/term_composition.png){#fig:composition width=82% alt="Supplement is the largest list and nearly all its records lack a tag. Every Core term is tagged, while no Entailed term is tagged."}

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

```{=latex}
\clearpage
```

## Lexical evidence and graph reach

The graph contains 238 directed edges of type `mentions` [@tbl:relations]. Reapplying [@def:mention-graph] to all 429 records produced 0 records with a stored target set different from the reconstructed set. 40 records contain connection prose. In the graph, 40 nodes have outgoing edges, 116 have incoming edges, and the union contains 128 distinct nodes. There are 301 isolated records and 5 reciprocally connected pairs. The measurements describe recorded prose and lexical matches at different grains.

| Relation type | Edges |
|---|---:|
| mentions | 238 |

: Explicit relation types in the current graph. {#tbl:relations}


[@fig:relations] shows the directed one-hop neighborhood of Active Inference. The query selects the stable ID `term-active-inference` and retains its 3 incoming and 8 outgoing edges across 10 distinct neighbors. Incoming sources are Policy, Preference, Prior. Outgoing targets are active, Agent, Generative Model, Hypothesis, Inference, Model, Policy, Temporal Depth. [@fig:term-network] presents the same selection. Edge directions record which term's prose supplied the match.

![One-hop neighborhood of Active Inference in the released JSON graph. Arrows run from each connection note's owner to the mentioned term. Locator bars compare 128 connected terms with 429 total terms and 11 focal edges with 238 total edges.](../figures/relation_structure.png){#fig:relations width=82% alt="Active Inference sits between 3 sources and 8 targets. The two groups share Policy, giving 10 distinct neighbors."}

## Sensitivity to lexical choices

Under the maximal-span rule in [@eq:maximal-mentions], 172 edges remain. The variant removes 66 edges and changes the target sets of 24 of the 40 source records with prose. In the v5 focal note for Active Inference, the target `Model` is lost because its occurrence is contained in `Generative Model`. The published graph retains both. This comparison isolates the treatment of contained spans and makes visible the dependence of graph statistics on that choice.

The GNN bridge resolves 15 of 64 declared labels under [@eq:gnn-match], with 49 unresolved. Under the baseline that retains punctuation and collapses whitespace, 8 labels have a unique match. For example, the current bridge can match `TransitionMatrix` to the alias `Transition Matrix` after removing spaces. These two counts describe how the rule affects the number of join candidates.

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
| source | `ontology.source.json` | `5ce48583956e…` |
| spreadsheet-export | `Ontology_v5_May_25_2023.csv` | `6d8c24975463…` |
| export | `ontology.json` | `7d1ef87d4f26…` |
| site | `site/index.html` | `206efc2fb627…` |
| schema | `schemas/source-v2.json` | `6c6bf6235c49…` |
| schema | `schemas/export-v2.json` | `f6591a1a5c9c…` |
| schema | `schemas/manifest-v2.json` | `5797225849a5…` |

: Current-release artifact closure. {#tbl:artifacts}
