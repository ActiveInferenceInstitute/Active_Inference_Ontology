# Interpretation, Reuse, and Curation Limits {#sec:discussion}

## Reasoning with a lexical graph

The graph records language used in curated connection prose. In release {{RELEASE_VERSION}}, for example, the connection record for `Expected Free Energy` contains its own label. The self-edge rule suppresses a loop, while independent boundary matches yield links to `Free Energy`, `free`, and `energy`. A reader can explain each edge from the text. Its presence supplies evidence that a label occurs, and domain scholarship still determines how the corresponding concepts are related [@dacosta2020; @parr2022]. This is why the graph is useful for navigation and review even when the vocabulary lacks a curated hierarchy.

The sensitivity analysis makes the matching decision explicit. Keeping nested labels preserves every independently reproducible text hit and can yield separate entries for a longer phrase and its constituent words. Keeping only maximal spans prioritizes the most specific observed expression but can drop a potentially useful shorter term. The retained-edge counts measure sensitivity to the lexical rule. Estimating precision or recall would require independent judgments about intended terms and a protocol for resolving disagreements.

Sparse text also constrains interpretation. Some records can appear as targets while having no prose from which to generate outgoing edges. The unequal distribution of notes across lists makes degree and reciprocity dependent on documentation opportunities. Reciprocity counts two lexical matches in opposite directions and can be inspected in the notes. Semantic symmetry would require independent domain curation. The focal network was selected around a named stable identifier and illustrates the graph contract.

## Reuse, provenance, and quality

Consumer software can pin a release and join records on the identifiers in [@def:term-identity]. The normalization comparison shows a gain in candidate joins when spaces and punctuation are ignored. The same relaxation can produce collisions or conceal distinctions in another vocabulary, especially across scripts. A bridge user can inspect the recorded labels and aliases before deciding which equivalence, broader, narrower, or relatedness claim is appropriate. A reviewable mapping can record its asserted predicate, the justification, and both source releases [@matentzoglu2022].

The checks in [@prop:release-integrity] tie the structured release to its source and recorded bytes. They support comparison of the same artifacts and make stale projections visible. The manifests establish byte agreement with a reference whose origin a consumer can identify and verify. A changed checkout that replaces both files and their digests can still be internally consistent, so cite a reviewable repository revision or archive reference independently of the downloaded bytes.

## Scope of the snapshot and future curation

The release describes the May 2023 content snapshot. Earlier files remain archive evidence, and their absence of a v2 validation result is recorded explicitly. [@tbl:coverage-by-list] quantifies field presence. A definition's presence says that text was recorded. Assessment of correctness, adequate explanation, and coverage of current scientific usage requires expert review against a defined scope.

The source contract can carry curated relation types such as `broader`, `narrower`, `part_of`, and `causes`. A follow-up curation study could stratify reviewed source notes by list, annotate intended targets and relation types independently, then adjudicate disagreements. This would separate the problem of recognizing a mention from deciding a semantic relation. A SKOS or OWL projection could use reviewed edges and an explicit mapping policy, with validation scoped to the chosen representation [@skos2009; @owl2semantics2012; @shacl2017].
