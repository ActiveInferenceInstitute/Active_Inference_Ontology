# Regenerating and Verifying the Publication {#sec:reproducibility}

## Verify the data and its projections

This manuscript edition is dated {{MANUSCRIPT_DATE}} and describes the ontology content release {{RELEASE_VERSION}}, dated {{RELEASE_DATE}}. Work from the repository root in a disposable checkout with Python 3.11 or later, Pandoc, and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate strictly validates the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. `./run.sh gnn` checks conformance against the pinned downstream parser.

![The {{CURRENT_ARTIFACT_COUNT}} current artifact entries in releases.json. Each row gives the artifact kind, path, and first 12 hexadecimal characters of its SHA-256 digest. The manifest supplies full digests for verification.](output/figures/validation_integrity.png){#fig:validation width=88% alt="The digest inventory lists the canonical source, JSON and CSV exports, browser, and three schema files. The footer reports {{TERM_COUNT}} terms, {{TAG_COUNT}} tags, and {{RELATION_COUNT}} relations."}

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

## Inspect and cite the release

[@fig:reading-guide] shows which data fields readers can inspect and how they relate to the publication artifacts. The browser at `site/index.html` embeds the export projection computed from `ontology.source.json`. After locating a term, use its stable ID to find the record in `ontology.json` and its source provenance. The manuscript adds measured summaries of the same release. The CSV supports spreadsheet use and carries the original eight-column projection.

Cite the archived content release with its version-specific DOI [@activeinferenceontology2023]. When relying on a generated v2 artifact, include its repository revision and recorded digest. The contents of `releases.json` identify release filenames and full digests. Give the stable ID and the release version when a reader needs to recover a particular term.
