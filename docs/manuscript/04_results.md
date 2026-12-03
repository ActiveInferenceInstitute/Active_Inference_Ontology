# Coverage, Connectivity, and Release Integrity {#sec:results}

## Vocabulary composition and documentation coverage

The source contains {{TERM_COUNT}} terms distributed across three lists ({{LIST_COUNTS}}), all with status `published`. The status field supports future draft, deprecated, merged, and retired records under the same export contract. [@tbl:profile] reports the release totals. [@fig:composition] shows list size and distinguishes tagged from untagged records within each list. The lists describe how the vocabulary was curated.

{{TABLE_PROFILE}}

![Curation-list sizes and tag coverage in the current release.](output/figures/term_composition.png){#fig:composition width=82% alt="Bars split each curation list into tagged and untagged records. Core is fully tagged, Entailed has no tagged records, and most Supplement records are untagged."}

[@tbl:completeness] gives populated counts, missing counts, and coverage across the full vocabulary. [@fig:metadata] shows the same denominator and contrasts the availability of descriptive fields. Core has a tag, a primary definition, and a correct example in every record. The aggregate reflects the many records in Entailed and Supplement with gaps that the source contract permits. In particular, {{MISSING_PRIMARY_DEFINITION}} records lack a primary definition and {{MISSING_CONNECTIONS}} lack connection prose.

{{TABLE_COMPLETENESS}}

![Counts and coverage of five descriptive fields across all terms.](output/figures/metadata_completeness.png){#fig:metadata width=88% alt="Bars show populated counts and percentages over {{TERM_COUNT}} records for tag, primary definition, correct example, incorrect example, and connection prose."}

```{=latex}
\clearpage
```

## Lexical evidence and graph reach

The graph contains {{RELATION_COUNT}} directed edges of type `mentions` [@tbl:relations]. Reapplying [@def:mention-graph] to all {{TERM_COUNT}} records produced {{MENTION_MISMATCH_COUNT}} records with a stored target set different from the reconstructed set. {{CONNECTION_TEXT_COUNT}} records contain connection prose. In the graph, {{GRAPH_SOURCE_COUNT}} nodes have outgoing edges, {{GRAPH_TARGET_COUNT}} have incoming edges, and the union contains {{GRAPH_TERM_COUNT}} distinct nodes. These measures describe the reach of the recorded prose and the extraction rule.

{{TABLE_RELATIONS}}

[@fig:relations] shows the directed one-hop neighborhood of Active Inference. The query selects the stable ID `term-active-inference` and retains its {{EGO_INCOMING_COUNT}} incoming and {{EGO_OUTGOING_COUNT}} outgoing edges across {{EGO_NEIGHBOR_COUNT}} distinct neighbors. Incoming sources are {{EGO_INCOMING_LABELS}}. Outgoing targets are {{EGO_OUTGOING_LABELS}}. [@fig:term-network] presents the same selection. Edge directions record which term's prose supplied the match.

![Directed one-hop neighborhood of Active Inference.](output/figures/relation_structure.png){#fig:relations width=82% alt="Active Inference has {{EGO_INCOMING_COUNT}} incoming and {{EGO_OUTGOING_COUNT}} outgoing directed mentions linking {{EGO_NEIGHBOR_COUNT}} distinct neighbors."}

For comparison, the GNN bridge resolves {{GNN_RESOLVED_COUNT}} of {{GNN_DECLARED_COUNT}} declared downstream labels, with {{GNN_UNRESOLVED_COUNT}} remaining unresolved. This count uses the normalized-label rule in [@eq:gnn-match]. The graph contains directed relations between ontology records, while the bridge links some external vocabulary labels to stable ontology IDs.

## Archived releases and current integrity

The historical entries in [@tbl:releases] and [@fig:release] identify earlier spreadsheets and other archived materials. The current entry identifies the structured release {{RELEASE_VERSION}}. [@tbl:artifacts] shows filenames and SHA-256 prefixes. The release manifest stores the full digests evaluated by the check in [@prop:release-integrity]. [@fig:validation] shows the source contract, release counts, and digest evidence.

![Historical evidence and the current structured release in manifest order.](output/figures/release_history.png){#fig:release width=88% alt="A publication sequence shows four archived historical entries followed by the current structured release {{RELEASE_VERSION}}. The manifest records dates where available."}

{{TABLE_RELEASES}}

{{TABLE_ARTIFACTS}}
