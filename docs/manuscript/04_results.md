# Coverage, Connectivity, and Release Integrity {#sec:results}

## Vocabulary composition and documentation coverage

The source contains {{TERM_COUNT}} terms distributed across three lists ({{LIST_COUNTS}}), all with status `published`. The status field supports future draft, deprecated, merged, and retired records under the same export contract. [@tbl:profile] reports the release totals. [@fig:composition] shows list size and distinguishes tagged from untagged records within each list. The lists describe how the vocabulary was curated.

{{TABLE_PROFILE}}

![Each list's share of all {{TERM_COUNT}} source records and of the {{TAGGED_TERM_COUNT}} with tags. Paired marks compare the two denominators on a common percentage scale.](output/figures/term_composition.png){#fig:composition width=82% alt="Supplement dominates the full vocabulary. Core dominates the tagged subset with 64 of 74 tagged records. Entailed contributes no tagged records."}

```{=latex}
\clearpage
```

[@tbl:completeness] gives populated counts, missing counts, and coverage across the full vocabulary. [@tbl:coverage-by-list] preserves the per-list denominators shown in [@fig:metadata]. Core has a tag, primary definition, and correct example in every record. Connection prose is present in 36 of 64 Core records, 0 of 73 Entailed, and 4 of 292 Supplement. This concentration shapes how the source graph should be read. The smaller number of notes in the other lists reduces the opportunity for their terms to supply outgoing lexical edges.

{{TABLE_COMPLETENESS}}

{{TABLE_COVERAGE_BY_LIST}}

![Coverage of five descriptive fields in the ontology source, by curation list and overall. Cell bar length represents the populated fraction. Labels give counts and percentages against column denominators. Connection prose is recorded for {{CONNECTION_TEXT_COUNT}} of {{TERM_COUNT}} terms.](output/figures/metadata_completeness.png){#fig:metadata width=88% alt="Core has the highest coverage in all five fields. The last column pools all three curation lists."}

## Lexical evidence and graph reach

The graph contains {{RELATION_COUNT}} directed edges of type `mentions` [@tbl:relations]. Reapplying [@def:mention-graph] to all {{TERM_COUNT}} records produced {{MENTION_MISMATCH_COUNT}} records with a stored target set different from the reconstructed set. {{CONNECTION_TEXT_COUNT}} records contain connection prose. In the graph, {{GRAPH_SOURCE_COUNT}} nodes have outgoing edges, {{GRAPH_TARGET_COUNT}} have incoming edges, and the union contains {{GRAPH_TERM_COUNT}} distinct nodes. There are {{GRAPH_ISOLATED_COUNT}} isolated records and {{GRAPH_RECIPROCAL_PAIR_COUNT}} reciprocally connected pairs. The measurements describe recorded prose and lexical matches at different grains.

{{TABLE_RELATIONS}}

[@fig:term-network] shows the one-hop neighborhood of `term-active-inference`. It has {{EGO_INCOMING_COUNT}} incoming edges and {{EGO_OUTGOING_COUNT}} outgoing edges across {{EGO_NEIGHBOR_COUNT}} distinct neighbors. Incoming sources are {{EGO_INCOMING_LABELS}}. Outgoing targets are {{EGO_OUTGOING_LABELS}}.

## Directional structure across curation lists

[@tbl:relation-mixing] and [@fig:relations] show both endpoints of every mention. Core supplies {{MENTION_CORE_SOURCE_COUNT}} outgoing edges and receives {{MENTION_CORE_TARGET_COUNT}} incoming edges. Given each source's observed outdegree and the list sizes, the uniform-target reference would allocate {{MENTION_CORE_TARGET_EXPECTED}} incoming edges to Core. Entailed receives {{MENTION_ENTAILED_TARGET_COUNT}} edges despite supplying none. Overall, {{MENTION_CROSS_LIST_COUNT}} of {{RELATION_COUNT}} edges connect different lists.

{{TABLE_RELATION_MIXING}}

![The {{RELATION_COUNT}} stored mentions by source and target curation list. Cells report counts and shares of each source row. Tone encodes row share, and margins report exact totals. Core supplies {{MENTION_CORE_SOURCE_COUNT}} edges.](output/figures/relation_structure.png){#fig:relations width=82% alt="Core receives the largest number of mentions. Entailed receives {{MENTION_ENTAILED_TARGET_COUNT}} edges, and its outgoing row is empty of mentions."}

## Sensitivity to lexical choices

Under the maximal-span rule in [@eq:maximal-mentions], {{LONGEST_MENTION_EDGE_COUNT}} edges remain. The variant removes {{LONGEST_MENTION_REMOVED_COUNT}} edges and changes the target sets of {{LONGEST_MENTION_CHANGED_TERM_COUNT}} of the {{CONNECTION_TEXT_COUNT}} source records with prose. Core still receives {{LONGEST_MENTION_CORE_TARGET_COUNT}} edges, close to half the retained graph. In the Active Inference note, the variant drops `Model` because its match is contained within `Generative Model`. The published rule retains both hits.

The GNN bridge resolves {{GNN_RESOLVED_COUNT}} of {{GNN_DECLARED_COUNT}} declared labels under [@eq:gnn-match], with {{GNN_UNRESOLVED_COUNT}} unresolved. Under the baseline that retains punctuation and collapses whitespace, {{GNN_CASEFOLD_RESOLVED_COUNT}} labels have a unique match. For example, the current bridge can match `TransitionMatrix` to the alias `Transition Matrix` after removing spaces.

[@fig:gnn-bridge] separates the {{GNN_SHARED_COUNT}} labels resolved by both rules from the {{GNN_BRIDGE_ONLY_COUNT}} resolved by the bridge alone. In this vocabulary, {{GNN_CASEFOLD_ONLY_COUNT}} labels resolve only under the baseline and {{GNN_NEITHER_COUNT}} under neither rule. The bridge reaches {{GNN_TARGET_COUNT}} distinct IDs. Two pairs share targets. `Preference` and `Preferences` map to `term-preference`. Both `LikelihoodMapping` and `LikelihoodMatrix` map to `term-likelihood`.

The likelihood aliases identify the conditional observation law across models. In a discrete model, column $s$ of the matrix gives the distribution of outcomes given state $s$. Fixing the observed outcome selects a row and gives the likelihood across states. A continuous observation model can specify a density without a finite matrix. The shared ID alone tells a reader neither the array shape nor the order of its axes.

## A repeat reading distinguishes memory from independent noise

A one-state process tosses a fair coin at each step. A second process stores a bit, replaces it with a fresh fair bit at every step and reports the new bit. Both accept the controls hold and reset. Starting from a uniform bit, the paired rows for the empty sequence and a hold followed by zero are $(1,1/2,1/2)$ and $(1/2,1/2,0)$. Their difference is the row for a hold followed by one. Under either action every successor is a multiple of one of the two report rows. The two retained rows certify equal observation probabilities at every length by [@eq:trace-test].

Now let hold preserve the stored bit and let reset draw a new one. Every one-step probability still agrees. Two holds yielding two zeros have masses $1/4$ for the coin and $1/2$ for the persistent bit. A single reset between readings removes this difference. The control sequence is part of the evidence.

## Archived releases and current integrity

The historical entries in [@tbl:releases] and [@fig:release] identify earlier spreadsheets and other archived materials. The current entry identifies the structured release {{RELEASE_VERSION}}. [@tbl:artifacts] shows filenames and SHA-256 prefixes. The release manifest stores the full digests evaluated by the check in [@prop:release-integrity]. [@fig:validation] shows the source contract, release counts, and digest evidence.

![Artifact inventory by release entry in releases.json. Version order follows the manifest. Bar height counts tracked files, and labels give dates where recorded. The {{HISTORICAL_RELEASE_COUNT}} archives list 3, 3, 5, and 2 files, and the current release lists {{CURRENT_ARTIFACT_COUNT}}.](output/figures/release_history.png){#fig:release width=88% alt="Among the archives, v3 has the most recorded files. The current structured release has the tallest bar. The first three archive dates are unrecorded."}

{{TABLE_RELEASES}}

{{TABLE_ARTIFACTS}}
