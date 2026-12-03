# Concept Schemes, Formal Ontologies, and Research Provenance {#sec:related-work}

## The role of domain scholarship

Scientific usage can distinguish concepts whose names share words. For example, variational free energy is an objective for approximate posterior inference, whereas expected free energy is evaluated under predicted outcomes in accounts of policy selection [@blei2017; @dacosta2020; @parr2022]. These are useful distinctions for vocabulary curation. A shared phrase can motivate cross-reading, while the mathematical commitments require the cited models and their assumptions.

## Labels, relations, and axioms

Gruber's and Studer's accounts of ontology engineering emphasize explicit specification and maintenance of a shared conceptualization [@gruber1993; @studer1998]. SKOS formalizes a concept-scheme layer with preferred and alternative labels, direct and transitive hierarchy properties, and associative relations [@skos2009]. OWL 2 supports axioms with defined model-theoretic semantics and reasoning over those axioms [@owl2semantics2012]. The present JSON contract records stable term identifiers, display labels, aliases, and relation records specific to the release. A lexical `mentions` edge records a text match. Any mapping to SKOS or OWL would require an explicit decision about the appropriate concept and property semantics.

## Executable evidence and provenance

Computational reproducibility depends on preserving inputs, executable transformations, and enough information about the environment to rerun them [@peng2011; @sandve2013; @wilson2017]. The FAIR principles motivate persistent citation and machine-readable artifacts, with interoperability depending on how another community interprets their identifiers and relations [@wilkinson2016]. PROV-DM describes entities, activities, and agents in a general provenance model [@prov2013]. The repository records a narrower executable chain of source, generator inputs, archive identities, and output digests. This chain is the basis for the integrity claims made here.
