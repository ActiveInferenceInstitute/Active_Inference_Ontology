# Reproducibility {#sec:reproducibility}

Use a disposable checkout from the repository root with Python 3.11 or later, Pandoc and a compatible pandoc-crossref build. PDF additionally uses XeLaTeX and qpdf. Install the pinned Python dependencies and verify the ontology release before rendering.

```text
./run.sh deps
./run.sh ontology
```

The ontology gate includes strict validation of the source, release manifest, and generated projections, including the GNN bridge. After an approved source edit, regenerate the JSON, CSV, site, and GNN projections with `build`, `export-csv`, `site`, and `gnn-terms`, then run `sync-manifest` and repeat the ontology gate. Use `./run.sh gnn` to check conformance against the pinned downstream parser.

![Selected integrity checks applied to the current generated release.](output/figures/validation_integrity.png){#fig:validation width=88% alt="Five bars marked PASS summarize checks of the source, JSON export, CSV, browser site, and release manifest."}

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
