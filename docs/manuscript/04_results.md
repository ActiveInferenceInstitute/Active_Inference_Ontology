# Results {#sec:results}

## Release profile

The generated profile is shown in [@tbl:profile]. The source contains {{TERM_COUNT}} terms, distributed as {{LIST_COUNTS}}. All current terms have status `published`; the status field remains explicit so later releases can record draft, deprecated, merged, or retired records without changing the export shape.

{{TABLE_PROFILE}}

[@fig:composition] visualizes the list distribution. The largest list is Supplement, while Core and Entailed provide smaller curated subsets. The distribution is descriptive of this release and should not be interpreted as a ranking of scientific importance.

![Terms grouped by curation list in the current release.](output/figures/term_composition.png){#fig:composition width=82% alt="Horizontal bars show term counts by list. {{LIST_COUNTS}}."}

## Graph structure

The graph contains {{RELATION_COUNT}} edges. [@tbl:relations] and [@fig:relations] show that every current edge has type `mentions`. Each edge points from the term with the connection record to the named term according to the exact-label rule in [@sec:methods]. The prose remains available for interpretation and curation.

{{TABLE_RELATIONS}}

![Distribution of explicit relation types.](output/figures/relation_structure.png){#fig:relations width=82% alt="Bar chart of relation counts. {{RELATION_COUNTS}}."}

## Metadata coverage

The source preserves historical sparsity rather than fabricating values. [@tbl:completeness] reports populated and missing fields, and [@fig:metadata] compares their coverage. Core terms satisfy the configured required metadata contract, while blank optional metadata in Entailed and Supplement records remains visible in the report. This distinction prevents structural completeness from being confused with content completeness.

{{TABLE_COMPLETENESS}}

![Coverage of optional and required descriptive fields.](output/figures/metadata_completeness.png){#fig:metadata width=88% alt="Five bars show the proportion of populated records for tags, primary definitions, both example types, and connection text out of {{TERM_COUNT}} terms."}

## Release and artifact integrity

The manifest records release lineage in [@tbl:releases]. [@tbl:artifacts] shows the current artifact paths and SHA-256 prefixes. The manifest stores the full digests. [@fig:release] shows the sequence up to the current structured release, {{RELEASE_VERSION}}. [@fig:validation] summarizes selected integrity checks for the current release.

![Historical release sequence and current validation boundary.](output/figures/release_history.png){#fig:release width=88% alt="Timeline of releases in manifest order, beginning with the historical terms list and ending at the structured release {{RELEASE_VERSION}}."}

{{TABLE_RELEASES}}

{{TABLE_ARTIFACTS}}
