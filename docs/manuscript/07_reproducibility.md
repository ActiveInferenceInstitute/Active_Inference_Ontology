# Regenerating and Verifying the Publication {#sec:reproducibility}

## Verify the data and its projections

Use a disposable checkout from the repository root with Python 3.11 or later, Pandoc and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate strictly validates the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. `./run.sh gnn` checks conformance against the pinned downstream parser.

![Source and manifest evidence for the current release.](output/figures/validation_integrity.png){#fig:validation width=88% alt="An evidence panel lists the source schema, {{TERM_COUNT}} terms, {{TAG_COUNT}} tags, {{RELATION_COUNT}} directed edges, the source digest prefix, and the number of current artifact digests."}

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

Use `./run.sh manuscript` to verify the stored publication. The manuscript manifest records input hashes, every generated figure and resolved section digest, and the output digests and receipts for each of the four formats. With `MANUSCRIPT_PORTABLE_CHECK=1` the check verifies stored PNG hashes and figure-input fingerprints while omitting a comparison with newly rasterized PNGs. The receipts document the particular render environment and the bytes it produced.

## Inspect and cite the release

[@fig:reading-guide] shows which data fields readers can inspect and how they relate to the publication artifacts. The browser at `site/index.html` embeds the export projection computed from `ontology.source.json`. After locating a term, use its stable ID to find the record in `ontology.json` and its source provenance. The manuscript adds measured summaries of the same release. The CSV supports spreadsheet use and carries the original eight-column projection.

Cite the archived content release with its version-specific DOI [@activeinferenceontology2023]. When relying on a generated v2 artifact, include its repository revision and recorded digest. The contents of `releases.json` identify release filenames and full digests. Give the stable ID and the release version when a reader needs to recover a particular term.
