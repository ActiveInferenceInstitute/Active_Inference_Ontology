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

![Canonical source, validation, export, and publication flow.](output/figures/pipeline_provenance.png){#fig:pipeline width=92% alt="Flowchart from source JSON through strict validation and deterministic generation to exports, the graph, the browser, and the manuscript."}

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
