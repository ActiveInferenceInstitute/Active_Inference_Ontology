# Coverage, Connectivity, and Release Integrity {#sec:results}

## Vocabulary composition and documentation coverage

The source contains {{TERM_COUNT}} terms distributed across three lists ({{LIST_COUNTS}}), all with status `published`. The status field supports future draft, deprecated, merged, and retired records under the same export contract. [@tbl:profile] reports the release totals. [@fig:composition] shows list size and distinguishes tagged from untagged records within each list. The lists describe how the vocabulary was curated.

{{TABLE_PROFILE}}

![Tag coverage among the {{TERM_COUNT}} source records. One bar per curation list encodes total records and the tagged share. Direct labels show tagged counts, per-list denominators, and percentages. Core is 64 of 64, Entailed 0 of 73, and Supplement 10 of 292.](output/figures/term_composition.png){#fig:composition width=82% alt="Supplement is the largest list and nearly all its records lack a tag. Every Core term is tagged, while no Entailed term is tagged."}

[@tbl:completeness] gives populated counts, missing counts, and coverage across the full vocabulary. [@tbl:coverage-by-list] preserves the per-list denominators shown in [@fig:metadata]. Core has a tag, primary definition, and correct example in every record. Connection prose is present in 36 of 64 Core records, 0 of 73 Entailed, and 4 of 292 Supplement. This concentration shapes how the source graph should be read. The smaller number of notes in the other lists reduces the opportunity for their terms to supply outgoing lexical edges.

{{TABLE_COMPLETENESS}}

{{TABLE_COVERAGE_BY_LIST}}

![Coverage of five descriptive fields in the ontology source, by curation list and overall. Cell bar length represents the populated fraction. Labels give counts and percentages against column denominators. Connection prose is recorded for {{CONNECTION_TEXT_COUNT}} of {{TERM_COUNT}} terms.](output/figures/metadata_completeness.png){#fig:metadata width=88% alt="Core has the highest coverage in all five fields. The last column pools all three curation lists."}

```{=latex}
\clearpage
```

## Lexical evidence and graph reach

The graph contains {{RELATION_COUNT}} directed edges of type `mentions` [@tbl:relations]. Reapplying [@def:mention-graph] to all {{TERM_COUNT}} records produced {{MENTION_MISMATCH_COUNT}} records with a stored target set different from the reconstructed set. {{CONNECTION_TEXT_COUNT}} records contain connection prose. In the graph, {{GRAPH_SOURCE_COUNT}} nodes have outgoing edges, {{GRAPH_TARGET_COUNT}} have incoming edges, and the union contains {{GRAPH_TERM_COUNT}} distinct nodes. There are {{GRAPH_ISOLATED_COUNT}} isolated records and {{GRAPH_RECIPROCAL_PAIR_COUNT}} reciprocally connected pairs. The measurements describe recorded prose and lexical matches at different grains.

{{TABLE_RELATIONS}}

[@fig:relations] shows the directed one-hop neighborhood of Active Inference. The query selects the stable ID `term-active-inference` and retains its {{EGO_INCOMING_COUNT}} incoming and {{EGO_OUTGOING_COUNT}} outgoing edges across {{EGO_NEIGHBOR_COUNT}} distinct neighbors. Incoming sources are {{EGO_INCOMING_LABELS}}. Outgoing targets are {{EGO_OUTGOING_LABELS}}. [@fig:term-network] presents the same selection. Edge directions record which term's prose supplied the match.

![One-hop neighborhood of Active Inference in the released JSON graph. Arrows run from each connection note's owner to the mentioned term. Locator bars compare {{GRAPH_TERM_COUNT}} connected terms with {{TERM_COUNT}} total terms and {{EGO_EDGE_COUNT}} focal edges with {{RELATION_COUNT}} total edges.](output/figures/relation_structure.png){#fig:relations width=82% alt="Active Inference sits between {{EGO_INCOMING_COUNT}} sources and {{EGO_OUTGOING_COUNT}} targets. The two groups share Policy, giving {{EGO_NEIGHBOR_COUNT}} distinct neighbors."}

## Sensitivity to lexical choices

Under the maximal-span rule in [@eq:maximal-mentions], {{LONGEST_MENTION_EDGE_COUNT}} edges remain. The variant removes {{LONGEST_MENTION_REMOVED_COUNT}} edges and changes the target sets of {{LONGEST_MENTION_CHANGED_TERM_COUNT}} of the {{CONNECTION_TEXT_COUNT}} source records with prose. In the v5 focal note for Active Inference, the target `Model` is lost because its occurrence is contained in `Generative Model`. The published graph retains both. This comparison isolates the treatment of contained spans and makes visible the dependence of graph statistics on that choice.

The GNN bridge resolves {{GNN_RESOLVED_COUNT}} of {{GNN_DECLARED_COUNT}} declared labels under [@eq:gnn-match], with {{GNN_UNRESOLVED_COUNT}} unresolved. Under the baseline that retains punctuation and collapses whitespace, {{GNN_CASEFOLD_RESOLVED_COUNT}} labels have a unique match. For example, the current bridge can match `TransitionMatrix` to the alias `Transition Matrix` after removing spaces. These two counts describe how the rule affects the number of join candidates.

## Archived releases and current integrity

The historical entries in [@tbl:releases] and [@fig:release] identify earlier spreadsheets and other archived materials. The current entry identifies the structured release {{RELEASE_VERSION}}. [@tbl:artifacts] shows filenames and SHA-256 prefixes. The release manifest stores the full digests evaluated by the check in [@prop:release-integrity]. [@fig:validation] shows the source contract, release counts, and digest evidence.

![Artifact inventory by release entry in releases.json. Version order follows the manifest. Bar height counts tracked files, and labels give dates where recorded. The {{HISTORICAL_RELEASE_COUNT}} archives list 3, 3, 5, and 2 files, and the current release lists {{CURRENT_ARTIFACT_COUNT}}.](output/figures/release_history.png){#fig:release width=88% alt="Among the archives, v3 has the most recorded files. The current structured release has the tallest bar. The first three archive dates are unrecorded."}

{{TABLE_RELEASES}}

{{TABLE_ARTIFACTS}}
