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
