# Regenerating and Verifying the Publication {#sec:reproducibility}

## Verify the data and its projections

This manuscript edition is dated {{MANUSCRIPT_DATE}} and describes the ontology content release {{RELEASE_VERSION}}, dated {{RELEASE_DATE}}. Work from the repository root in a disposable checkout with Python 3.11 or later, Pandoc, and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate strictly validates the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. `./run.sh gnn` checks conformance against the pinned downstream parser.

![Digest checks in releases.json, grouped by evidence type. The panel separates {{CURRENT_ARTIFACT_COUNT}} current files from {{ARCHIVED_ARTIFACT_COUNT}} historical files and reports the current manifest's validation summary.](output/figures/validation_integrity.png){#fig:validation width=88% alt="Current digest checks are grouped into one source, three projections, and three schemas. Historical hashes have a separate check. The summary reports {{TERM_COUNT}} terms, {{TAG_COUNT}} tags, and {{RELATION_COUNT}} relations."}

## Rebuild all four editions

The manuscript render regenerates the resolved Markdown and figures, produces PDF, HTML, DOCX, and EPUB, and then verifies the results.

```text
./run.sh render
```

The byte comparison in [@eq:freshness] uses the same data and generation inputs as [@eq:deterministic-generation]. Let $p_k$ be the path where artifact $k$ was written.

$$
\operatorname{Fresh}(k) \Longleftrightarrow
 \operatorname{bytes}(p_k)=F_k(D_k,C_k).
$$ {#eq:freshness}

Use `./run.sh manuscript` to verify the stored publication. The read-only check uses the edition date in the generated `edition.json`. A deliberate rebuild uses the current publication date unless given `render --format all --date YYYY-MM-DD`. Pass the recorded date when attempting to reproduce a particular edition. The ontology source release date stays part of the data provenance.

The manuscript manifest records input hashes, generated figure and resolved section digests, and the output digest and receipt for each format. A local replay may differ in rasterizer, fonts, or Pandoc or TeX version. These inputs can change image bytes, layout, or the output package even when the source measurements agree. With `MANUSCRIPT_PORTABLE_CHECK=1` verification checks stored figure and cover hashes and figure-input fingerprints while omitting byte comparisons against newly generated images. That mode supports integrity checks across hosts. Comparison against a particular render requires the recorded edition date and toolchain [@nasem2019; @sandve2013].

## Reproduce the state-space example

Run `python3 scripts/free_energy_example.py` to recover the three term identifiers, the pinned label bindings and the scores in [@fig:reading-guide]. The manuscript uses the same calculation for the figure and numerical discussion. Compare the joint masses, reset law, sensor orientation, preference normalization and candidate in [@eq:three-objectives] before comparing scores from another implementation.

## Replay the controlled experiments

Run `python3 -m scripts.trace_equivalence` from the source root. The report checks seven labels against the reader revision and exported identifiers. It gives basis words for the fresh bit and a distinguishing word with both exact masses for the persistent bit. Run `python3 -m unittest discover -s tests -p test_trace_equivalence.py` for direct enumeration of small hidden paths, altered certificates and the two objective values. This example compares mathematical kernels. Native parsers require a separate test of axis order, control timing and observation semantics.

## Inspect and cite the release

[@fig:reading-guide] traces `term-accuracy` from the source note and row to its two exported links and browser record. The browser at `site/index.html` embeds the projection computed from `ontology.source.json`. The same ID locates the full record in `ontology.json`. The CSV provides the original eight-column spreadsheet projection. To audit a cell in [@tbl:relation-mixing], resolve both IDs for each `mentions` edge and count their ordered pair of curation lists, using the checked source as in `scripts/manuscript_analysis.py`.

Cite the archived content release with its version-specific DOI [@activeinferenceontology2023]. When relying on a generated v2 artifact, include its repository revision and recorded digest. The contents of `releases.json` identify release filenames and full digests. Give the stable ID and the release version when a reader needs to recover a particular term.
