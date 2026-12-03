# A Versioned Vocabulary for Active Inference {#sec:introduction}

Active inference connects accounts of perception and action with mathematical tools for probabilistic modeling, approximate inference, and planning [@friston2010; @parr2022; @dacosta2020]. A term list makes this literature easier to navigate, but a spreadsheet label can change and an entry in its connections column can mix technical relations with ordinary prose. A research group citing a particular term and a software project annotating a model both need to know which record a label identifies, where the record came from, and what an exported relation actually asserts.

The Active Inference Ontology publishes the Institute's {{RELEASE_LABEL}} content release as a versioned controlled vocabulary [@activeinferenceontology2023]. The structured source separates term identity, display label, curation status, descriptions, connections, and provenance. The vocabulary portrait in [@fig:vocabulary-portrait] shows how tag coverage varies across the curation lists. This article presents the source and its projections as a data descriptor and evaluates three questions.

1. **Coverage.** Which terms and descriptive fields are present? We report per-list counts, status, and field coverage against explicit denominators.
2. **Graph evidence.** Which links can be reproduced from the connection prose, and how much of the vocabulary do they touch? We reapply the written matching rule and report the source and target counts. For the downstream GNN bridge, we measure how many declared labels resolve.
3. **Release integrity.** Which properties can a consumer verify from a checkout? We describe the checks on source shape, artifact bytes, history, and the four manuscript render receipts.

[@sec:methods] defines these measurements. [@sec:results] reports them for the current release, and [@sec:discussion] explains what they support for curation and downstream reuse.
