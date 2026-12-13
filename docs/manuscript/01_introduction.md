# A Versioned Vocabulary for Active Inference {#sec:introduction}

Active inference connects accounts of perception and action with mathematical tools for probabilistic modeling, approximate inference, and planning [@friston2010; @parr2022; @dacosta2020]. A term list makes this literature easier to navigate, but a spreadsheet label can change and an entry in its connections column can mix technical relations with ordinary prose. A research group citing a particular term and a software project annotating a model both need to know which record a label identifies, where the record came from, and what an exported relation actually asserts.

The Active Inference Ontology publishes the Institute's {{RELEASE_LABEL}} content release as a versioned controlled vocabulary [@activeinferenceontology2023]. The structured source separates term identity, display label, curation status, descriptions, connections, and provenance. The vocabulary portrait in [@fig:vocabulary-portrait] shows how tag coverage varies across the curation lists. We examine three questions about the data, then use a state-space model to test what a successful name match leaves unspecified.

1. **Coverage.** Which descriptive fields are recorded, and how does their availability vary among curation lists? We report populated fields against a denominator of source records within each list and across the release.
2. **Graph structure and sensitivity.** How do mentions run among the curation lists, given unequal list sizes and note coverage? We reconstruct the stored graph, compare incoming counts with an outdegree-preserving uniform-target reference, and repeat the lexical analysis with a rule that discards contained spans. We also measure how many downstream labels resolve under two normalizations.
3. **Release integrity.** Which properties can a consumer verify from a checkout? We describe the checks on source shape, artifact bytes, history, and the four manuscript render receipts.

[@sec:methods] defines these measurements. [@sec:results] reports them for the current release, and [@sec:discussion] explains what they support for curation and downstream reuse.

The study uses the full released dataset and the pinned declared GNN labels. Its unit of observation is a source record, relation, or declared label, as appropriate. It evaluates published evidence and algorithmic choices within this release. Mapping quality across scientific traditions would require a separate set of expert judgments.
