# Abstract {#sec:abstract .unnumbered}

This article describes the publication-grade data and software pipeline for the Active Inference Ontology. The release contains 429 terms and 238 explicit typed relations across the Core, Entailed, and Supplement lists. The ontology preserves the source prose while making identity, aliases, status, metadata, relations, provenance, schemas, and generated exports explicit. A deterministic command-line pipeline validates the source, produces JSON and CSV artifacts, builds a dependency-free browser, and records release hashes. A template-compatible manuscript layer derives its tables, figures, metrics, and provenance from the same release boundary. This design separates semantic curation from mechanical transformation: existing free-text connections are represented as `mentions`, while stronger relation types remain available for future reviewed curation. The resulting artifact supports machine reuse, human inspection, reproducible regeneration, and explicit quality reporting. We present the source model, graph and integrity formalism, implementation, release results, limitations, and reproducibility procedure. The current release is v5 (May 25, 2023), with source SHA-256 `5ce48583956ebf20769464864332cf66519dc51303bbe973862577a3288a0f59`.

**Keywords:** active inference; ontology engineering; knowledge representation; reproducible data; provenance; JSON Schema; software publication


# Introduction {#sec:introduction}

Active inference is used across neuroscience, cognitive science, biology, and theoretical approaches to adaptive agency. Its vocabulary spans mathematical constructs, modeling practices, empirical descriptors, and explanatory terms. A shared ontology can make those terms discoverable and comparable, but only if its records preserve provenance and distinguish documented content from later interpretation. The present repository provides such an artifact for the Active Inference Institute community.

The central contribution is a release process rather than a claim that the vocabulary is complete or universally settled. The current content is the May 25, 2023 release, represented without unsourced semantic rewriting. Its spreadsheet lineage is retained, while a structured source document becomes the sole editable model. Each term has a stable opaque identifier, a display label, aliases, curation status, list membership, optional tag, structured definitions and examples, raw connection prose, and explicit relation records. This separation is aligned with ontology-engineering practice: identifiers provide continuity while labels and descriptions remain revisable [@gruber1993; @studer1998].

The publication artifact addresses three practical questions. First, how can a historical terms list become a machine-readable graph without silently strengthening its semantics? Second, how can generated JSON, CSV, site, manuscript, and archive metadata be checked as one release? Third, how can a reader reproduce the reported counts and inspect the source evidence? The answers are formalized in [@sec:methods] and evaluated in [@sec:results].

The pipeline reports the current release as 429 terms, 238 explicit relations, and 8 populated tags. These counts describe the release artifact, not a measurement of the scientific validity or conceptual sufficiency of active inference. The distinction matters because ontology quality includes scope, coverage, consistency, and fitness for use, while automated validation can only establish the properties expressed by its contract.

The manuscript makes four contributions:

1. an explicit source model with stable term identity and typed graph edges;
2. deterministic export, site, manuscript, and release-manifest generation;
3. fail-closed structural, schema, freshness, and integrity validation; and
4. a transparent account of coverage, gaps, historical provenance, and future curation boundaries.


# Related Work {#sec:related-work}

Ontology engineering treats a vocabulary as an artifact whose conceptual commitments, identifiers, documentation, and maintenance process must be made explicit. Gruber's account of portable ontology specifications emphasizes shared conceptualization and explicit specification [@gruber1993]. Studer, Benjamins, and Fensel similarly frame ontology engineering as a knowledge-engineering activity involving conceptualization, formalization, and maintenance [@studer1998]. The present artifact adopts the maintenance implication: labels may change while stable identifiers preserve continuity, and relation semantics must be curated rather than inferred from incidental text matches.

The release is compatible with the distinction between controlled vocabulary and richer ontology. SKOS provides a standard model for concepts, labels, notes, and semantic relations [@skos2009]. This repository uses a deliberately smaller, domain-specific source contract: it records explicit term records and typed relations while retaining raw connection text. That choice makes the current migration auditable and leaves room for later mappings to SKOS, OWL, or other formal representation systems. The current relation graph should therefore be read as a curation record, not as a completed logical theory.

The scientific domain motivates the vocabulary but does not determine the pipeline. Free-energy and active-inference scholarship provides the conceptual context for terms concerning prediction, action, perception, learning, and adaptive regulation [@friston2010; @parr2022]. This manuscript does not adjudicate competing interpretations of those concepts. It documents how a community vocabulary is represented, validated, and released so that future conceptual work can cite a stable artifact.

Reproducibility literature places unique identifiers, explicit data transformations, version control, and executable workflows at the center of trustworthy computational work [@peng2011; @wilson2017; @sandve2013]. FAIR principles further emphasize that data should be findable, accessible, interoperable, and reusable [@wilkinson2016]. The pipeline operationalizes these principles through a canonical source, deterministic generators, machine-readable schemas, SHA-256 manifests, an executable validation suite, and a browser artifact that exposes provenance to readers.

Finally, W3C PROV-DM provides a general vocabulary for describing entities, activities, and agents in provenance records [@prov2013]. The present manifest is narrower: it records source and generated-file hashes, release metadata, and validation summaries. It is intentionally sufficient for this repository's release boundary and can be mapped to a richer provenance model in a future integration.


# Methods {#sec:methods}

## Source model

Let the ontology release be the tuple

$$
\mathcal{O} = (T, R, M, P)
$$ {#eq:ontology-model}

In [@eq:ontology-model], $T$ is the finite set of term records, $R$ is the set of typed relation records, $M$ is release and schema metadata, and $P$ is the provenance and integrity record. A term record $t \in T$ contains a stable identifier, display label, aliases, status, list, nullable tag, definitions, examples, connection prose, outgoing relations, and source filename and row. Editors curate terms in `ontology.source.json`. The eight-column CSV reproduces the spreadsheet projection. The structured JSON retains fields such as aliases and relation records for machine use.

The identity rule is explicit:

$$
\operatorname{id}(t) = i_t, \qquad i_t \in \mathcal{I}, \qquad \operatorname{label}(t) \in \mathcal{L}
$$ {#eq:term-identity}

The validator checks identifier uniqueness independently from the labels in [@eq:term-identity]. It compares labels and aliases after folding case and collapsing whitespace. Migration assigned identifiers from historical display labels because the spreadsheet had no stable identifier column. Subsequent label changes retain the assigned identifier.

## Relation graph and migration

The graph exported to `ontology.json` is

$$
G = (V, E), \qquad V = \{i_t : t \in T\}, \qquad E \subseteq V \times \mathcal{R} \times V
$$ {#eq:typed-graph}

In [@eq:typed-graph], $\mathcal{R}$ is the configured relation vocabulary. During migration, the converter searches the case-folded connection prose for each other term's canonical label. The characters immediately before and after a match, where present, must be non-word characters. Each distinct matched target yields one directed `mentions` edge per source term. Stronger relation types require separate curation. The validator rejects self-relations, unknown targets, duplicate edges, invalid identifiers, and unsupported relation types.

The Generalized Notation Notation (GNN) vocabulary bridge is a separate projection for downstream annotation. It compares declared labels against ontology labels and aliases after case folding and removing characters outside ASCII letters and digits. A unique match resolves to the stable term identifier. Labels without a unique match remain explicitly unresolved.

The publication workflow is summarized in [@fig:pipeline].

![Canonical source, validation, export, and publication flow.](../figures/pipeline_provenance.png){#fig:pipeline width=92% alt="Flowchart from source JSON through strict validation and deterministic generation to exports, the graph, the browser, and the manuscript."}

## Deterministic generation and validation

Each artifact is generated from its declared data and generation inputs.

$$
\operatorname{artifact}_k = F_k(D_k, C_k), \qquad H_k = \operatorname{SHA256}(\operatorname{bytes}(\operatorname{artifact}_k))
$$ {#eq:deterministic-generation}

In [@eq:deterministic-generation], $D_k$ denotes the data inputs for generator $F_k$ and $C_k$ includes the applicable configuration, template, and toolchain. JSON keys and graph edges are sorted, and CSV rows follow source order. Figure generation fixes data, styles, dimensions, and metadata. Rasterizer and rendering tool versions can affect figure and publication bytes. The release and manuscript manifests record the hashes for their respective artifacts. Atomic replacement prevents readers from seeing partially written text artifacts.

Validation is expressed as a conjunction of configured predicates:

$$
\operatorname{Valid}(\mathcal{O}, C) = \bigwedge_{p \in \Pi_C} p(\mathcal{O}, C)
$$ {#eq:validation-predicate}

The predicates in [@eq:validation-predicate] check JSON shape, required fields, allowed values, identifiers and targets, cross-record uniqueness, byte freshness for the JSON export, CSV, site, and GNN bridge, and manifest paths, hashes, and numeric release order. Strict validation also checks the source, export, and release manifest against their published JSON Schemas with the pinned `jsonschema` dependency [@jsonschema2020]. Core terms require tags, primary definitions, and correct examples. The report counts permitted gaps in Entailed and Supplement terms.

## Release integrity

For every listed artifact, the manifest binds a resolved release path to a digest.

$$
\operatorname{ManifestOK}(a) \Longleftrightarrow \operatorname{exists}(a.path) \land \operatorname{SHA256}(a.path) = a.sha256
$$ {#eq:manifest-integrity}

The check in [@eq:manifest-integrity] applies to the source, CSV, JSON export, site, and three schemas listed in the current release manifest. The separate manuscript manifest records inputs and outputs for the resolved source, figures, and four renders. The historical releases retain their archived bytes and digests. Their validation summaries mark the v2 assessment as unevaluated.


# Results {#sec:results}

## Release profile

The generated profile is shown in [@tbl:profile]. The source contains 429 terms, distributed as Core=64, Entailed=73, Supplement=292. All current terms have status `published`; the status field remains explicit so later releases can record draft, deprecated, merged, or retired records without changing the export shape.

| Measure | Value |
|---|---:|
| Terms | 429 |
| Explicit relations | 238 |
| Distinct tags | 8 |
| Core terms | 64 |
| Entailed terms | 73 |
| Supplement terms | 292 |
| Published terms | 429 |

: Profile of the current ontology release. {#tbl:profile}


[@fig:composition] visualizes the list distribution. The largest list is Supplement, while Core and Entailed provide smaller curated subsets. The distribution is descriptive of this release and should not be interpreted as a ranking of scientific importance.

![Terms grouped by curation list in the current release.](../figures/term_composition.png){#fig:composition width=82% alt="Horizontal bars show term counts by list. Core=64, Entailed=73, Supplement=292."}

## Graph structure

The graph contains 238 edges. [@tbl:relations] and [@fig:relations] show that every current edge has type `mentions`. Each edge points from the term with the connection record to the named term according to the exact-label rule in [@sec:methods]. The prose remains available for interpretation and curation.

| Relation type | Edges |
|---|---:|
| mentions | 238 |

: Explicit relation types in the current graph. {#tbl:relations}


![Distribution of explicit relation types.](../figures/relation_structure.png){#fig:relations width=82% alt="Bar chart of relation counts. mentions=238."}

## Metadata coverage

The source preserves historical sparsity rather than fabricating values. [@tbl:completeness] reports populated and missing fields, and [@fig:metadata] compares their coverage. Core terms satisfy the configured required metadata contract, while blank optional metadata in Entailed and Supplement records remains visible in the report. This distinction prevents structural completeness from being confused with content completeness.

| Field | Present | Missing | Coverage |
|---|---:|---:|---:|
| Tag | 74 | 355 | 17.2% |
| Primary definition | 104 | 325 | 24.2% |
| Correct example | 70 | 359 | 16.3% |
| Incorrect example | 70 | 359 | 16.3% |
| Connection text | 40 | 389 | 9.3% |

: Field coverage in the source record model. {#tbl:completeness}


![Coverage of optional and required descriptive fields.](../figures/metadata_completeness.png){#fig:metadata width=88% alt="Five bars show the proportion of populated records for tags, primary definitions, both example types, and connection text out of 429 terms."}

## Release and artifact integrity

The manifest records release lineage in [@tbl:releases]. [@tbl:artifacts] shows the current artifact paths and SHA-256 prefixes. The manifest stores the full digests. [@fig:release] shows the sequence up to the current structured release, v5. [@fig:validation] summarizes selected integrity checks for the current release.

![Historical release sequence and current validation boundary.](../figures/release_history.png){#fig:release width=88% alt="Timeline of releases in manifest order, beginning with the historical terms list and ending at the structured release v5."}

| Release | Label | Date | State |
|---|---|---|---|
| v1 | Terms list candidate | not recorded | archived |
| v2 | T2.D1.L1.E1 | not recorded | archived |
| v3 | Version 3 | not recorded | archived |
| v4 | 12-12-2022 snapshot | 2022-12-12 | archived |
| v5 | May 25, 2023 | 2023-05-25 | current |

: Release lineage recorded by the manifest. {#tbl:releases}


| Kind | Path | SHA-256 prefix |
|---|---|---|
| source | `ontology.source.json` | `5ce48583956e…` |
| spreadsheet-export | `Ontology_v5_May_25_2023.csv` | `6d8c24975463…` |
| export | `ontology.json` | `7d1ef87d4f26…` |
| site | `site/index.html` | `206efc2fb627…` |
| schema | `schemas/source-v2.json` | `6c6bf6235c49…` |
| schema | `schemas/export-v2.json` | `f6591a1a5c9c…` |
| schema | `schemas/manifest-v2.json` | `5797225849a5…` |

: Current-release artifact closure. {#tbl:artifacts}


# Discussion {#sec:discussion}

The ontology provides a curated vocabulary with executable integrity checks. Stable identifiers and explicit statuses support curation across releases. The structured JSON exports use explicit nulls for absent definitions and examples. Applications can count gaps directly, and reviewers can inspect the preserved connection prose alongside each migrated edge.

The pipeline lets a reader regenerate the JSON, CSV, site, figures, tables, and manuscript from recorded inputs and the documented toolchain. The hashes identify the exact published bytes. Reproducing figure and publication bytes depends on the relevant renderer, rasterizer, and fonts. The executable checks establish the structural and integrity properties in [@sec:methods]. Conceptual coverage and relation semantics remain matters for domain review.

## Limitations

The primary limitation is temporal: the current content is a May 2023 snapshot. The repository records historical v1–v4 material but does not reinterpret those archives under the v2 source schema. The current release has 355 terms without tags, 325 without primary definitions, 359 without correct examples, 359 without incorrect examples, and 389 without connection text. These are measured source properties, not silently repaired values.

The second limitation is semantic. The migration creates only `mentions` relations from textual references. It does not infer `broader`, `narrower`, `causes`, `part_of`, `inverse`, `prerequisite`, `contrasts`, or `related` edges. Future curation can add those relations with explicit review, provenance, and regression tests.

The third limitation is representational. The source schema is intentionally compact and does not yet provide multilingual labels, formal axioms, external concept identifiers, or a complete SKOS/OWL serialization. Those are extension points rather than hidden assumptions. The current design favors transparent preservation and deterministic publication while the conceptual model matures.


# Conclusion {#sec:conclusion}

This work turns a historical active-inference terms list into a reproducible publication artifact. The release has one canonical structured source, stable term identities, explicit metadata, a conservative typed graph, generated exports, a dependency-free browser, release hashes, and strict executable validation. The manuscript is generated from the same release boundary, so the reported metrics, tables, figures, and provenance can be regenerated rather than copied by hand.

The immediate value is operational: researchers and software can cite a stable release, inspect its source, distinguish explicit relations from later interpretation, and detect stale or tampered artifacts. The longer-term value is curatorial: future revisions can add aliases, statuses, stronger reviewed relations, mappings, and richer provenance while retaining the identity and validation contracts established here.

The current release should therefore be used as a documented baseline for community review. Its measured gaps and conservative relation policy are part of the artifact’s meaning. They define where future scholarship and curation can contribute without obscuring the provenance of the current vocabulary.


# Reproducibility {#sec:reproducibility}

Use a disposable checkout from the repository root with Python 3.11 or later, Pandoc and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate includes strict validation of the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. Use `./run.sh gnn` to check conformance against the pinned downstream parser.

![Selected integrity checks applied to the current generated release.](../figures/validation_integrity.png){#fig:validation width=88% alt="Five bars marked PASS summarize checks of the source, JSON export, CSV, browser site, and release manifest."}

The manuscript render regenerates the resolved Markdown and figures, creates PDF, HTML, DOCX, and EPUB files, and verifies the finished artifacts.

```text
./run.sh render
```

The freshness condition for a generated artifact is

$$
\operatorname{Fresh}(a) \Longleftrightarrow a_{generated} = F_a(\operatorname{source}, \operatorname{configuration}, \operatorname{toolchain})
$$ {#eq:freshness}

Use `./run.sh manuscript` to verify stored publications without rendering. The manuscript manifest records the source, export, and release-manifest hashes, each figure and resolved section digest, and the four publication digests with per-format render receipts. The check verifies those hashes and the recorded render inputs. With `MANUSCRIPT_PORTABLE_CHECK=1`, the check verifies stored PNG hashes and figure-input fingerprints while omitting a comparison with newly rasterized PNGs. The equality in [@eq:freshness] applies to a particular generation configuration and toolchain. The release manifest independently checks the ontology artifacts in [@sec:methods].

The regression suite exercises source migration, stable identity, duplicate detection, malformed data, relation targets, schema rejection, release ordering, case-only changes, CSV diagnostics, external migration output, sidecar invocation, and generated-artifact freshness. The manuscript suite adds deterministic figure bytes, source-variable accuracy, label/reference resolution, bibliography completeness, image existence, output smoke checks, manifest tampering, and active lexical hygiene.

The browser at `site/index.html` embeds the export projection computed directly from `ontology.source.json`. It exposes provenance, aliases, definitions, examples, status, tags, and incoming and outgoing relation neighborhoods. The manuscript derives its release metrics from the same canonical source and the verified release manifest. Cite the published dataset with its version and persistent identifier [@activeinferenceontology2023].


# References {#sec:references .unnumbered}
