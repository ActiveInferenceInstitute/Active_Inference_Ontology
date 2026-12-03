# Interpretation, Reuse, and Curation Limits {#sec:discussion}

## Reasoning with a lexical graph

The graph records language used in curated connection prose. In release {{RELEASE_VERSION}}, for example, the connection record for `Expected Free Energy` contains its own label. The self-edge rule suppresses a loop, while independent boundary matches yield links to `Free Energy`, `free`, and `energy`. A reader can explain each edge from the text. Its presence supplies evidence that a label occurs, and domain scholarship still determines how the corresponding concepts are related [@dacosta2020; @parr2022]. This is why the graph is useful for navigation and review even when the vocabulary lacks a curated hierarchy.

Sparse text constrains interpretation in the other direction. A node with no outgoing edges may lack connection prose entirely. A node with no incident edge has no match under this procedure and may still be scientifically related to many terms. Connectivity, centrality, and the apparent prominence of a term in the focal view all depend on source coverage and the matching rule. The graph profile is therefore a description of this snapshot.

## Reuse, provenance, and quality

Consumer software can pin a release and join records on the identifiers in [@def:term-identity]. The GNN resolution count tests where the current normalization rule can supply a unique join. An unresolved result identifies work for an integration reviewer, who may need a label revision or an explicit mapping. The normalization check establishes a string match, while conceptual equivalence requires domain review.

The checks in [@prop:release-integrity] tie the structured release to its source and recorded bytes. They support independent comparison of the same artifacts and make stale projections visible. The manifests establish byte agreement with a reference whose origin a consumer can identify and verify. The documented rendering environment also matters for byte comparison, particularly rasterizer, font, and publication-tool versions.

## Scope of the snapshot and future curation

The release describes the May 2023 content snapshot. Earlier files remain archive evidence, and their absence of a v2 validation result is recorded explicitly. Some terms lack tags, primary definitions, examples, or connection text. [@tbl:completeness] quantifies these gaps for readers selecting terminology or a subset for reuse.

The source contract can carry curated relation types such as `broader`, `narrower`, `part_of`, and `causes`. Publishing such edges would require evidence for the particular semantics, review of their direction and scope, and tests of the resulting graph. Additional proposals could address multilingual labels, explicit mappings to external identifiers, or a SKOS or OWL serialization. Each change would require a stated policy for existing identifiers, relation semantics, and provenance.
