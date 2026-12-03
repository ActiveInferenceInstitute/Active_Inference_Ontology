# Interpretation, Reuse, and Curation Limits {#sec:discussion}

## Reasoning with a lexical graph

Reading the note alongside its edges helps explain the mixing matrix. The Core record `Accuracy` says “Accuracy is the inverse of Uncertainty” in [@fig:reading-guide]. The extractor produces a Core-to-Core edge to `Uncertainty` and a Core-to-Entailed edge to `inverse`. Both edges document a string match. A curated inverse relation would require a separate interpretation of how the terms are used. The scientific literature helps a reviewer make this distinction when the same words name different objectives, as in variational and expected free energy [@dacosta2020; @parr2022].

The sensitivity analysis makes the matching decision explicit. Keeping nested labels preserves every independently reproducible text hit and can yield separate entries for a longer phrase and its constituent words. Keeping only maximal spans prioritizes the most specific observed expression but can drop a potentially useful shorter term. The retained-edge counts measure sensitivity to the lexical rule. Estimating precision or recall would require independent judgments about intended terms and a protocol for resolving disagreements.

The Core target concentration exceeds the allocation expected from list size and observed source activity under the uniform reference. That gap prioritizes inspection of Core label usage in the recorded notes. The reference gives equally available status to every eligible target, while actual labels differ in length, overlap, and how often authors use them. Documentation is also uneven across lists. It gives Entailed terms the possibility of being targets without supplying evidence for outgoing edges. The matrix therefore characterizes directional lexical exposure in the released artifact. Claims about semantic centrality or assortative preference would require a study with independently defined relations, comparable documentation opportunities, and an appropriate statistical model [@newman2003].

## Reuse, provenance, and quality

Consumer software can pin a release and join records on the identifiers in [@def:term-identity]. The normalization comparison shows a gain in candidate joins when spaces and punctuation are ignored. The same relaxation can produce collisions or conceal distinctions in another vocabulary, especially across scripts. A bridge user can inspect the recorded labels and aliases before deciding which equivalence, broader, narrower, or relatedness claim is appropriate. A reviewable mapping can record its asserted predicate, the justification, and both source releases [@matentzoglu2022].

The checks in [@prop:release-integrity] tie the structured release to its source and recorded bytes. An internally consistent set of hashes establishes integrity relative to a reference. For reproducibility, cite a reviewable repository revision or archive reference that identifies the inputs independently of the downloaded copy [@nasem2019].

## Scope of the snapshot and future curation

The release describes the May 2023 content snapshot. Earlier files remain archive evidence, and their absence of a v2 validation result is recorded explicitly. [@tbl:coverage-by-list] quantifies field presence. A definition's presence says that text was recorded. Assessment of correctness, adequate explanation, and coverage of current scientific usage requires expert review against a defined scope.

The source contract can carry curated relation types such as `broader`, `narrower`, `part_of`, and `causes`. A follow-up curation study could stratify reviewed source notes by list, annotate intended targets and relation types independently, then adjudicate disagreements. This would separate the problem of recognizing a mention from deciding a semantic relation. A SKOS or OWL projection could use reviewed edges and an explicit mapping policy, with validation scoped to the chosen representation [@skos2009; @owl2semantics2012; @shacl2017].
