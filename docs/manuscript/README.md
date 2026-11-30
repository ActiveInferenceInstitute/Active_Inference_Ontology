# Active Inference Ontology Manuscript

This directory contains the template-compatible source for the ontology data
descriptor. Edit the ordered Markdown sections, the bibliography, the preamble,
or the claim ledger as appropriate. The renderer resolves variables and
cross-references from the ontology release data. See the [documentation index](../documentation-index.md)
and the [build and validation guide](../development/build-and-validation.md).

## Read the stored manuscript

| Format | Manuscript | Render receipt |
| --- | --- | --- |
| PDF | [Read the PDF](output/pdf/active_inference_ontology.pdf) | [PDF receipt](output/pdf/active_inference_ontology.pdf.render.json) |
| HTML | [Open the HTML](output/html/active_inference_ontology.html) | [HTML receipt](output/html/active_inference_ontology.html.render.json) |
| DOCX | [Download the DOCX](output/docx/active_inference_ontology.docx) | [DOCX receipt](output/docx/active_inference_ontology.docx.render.json) |
| EPUB | [Download the EPUB](output/epub/active_inference_ontology.epub) | [EPUB receipt](output/epub/active_inference_ontology.epub.render.json) |

The [artifact manifest](artifact-manifest.json) records the input and output
hashes for these files. Use the read-only manuscript gate below to verify
whether those inputs match your checkout. [Resolved Markdown](output/manuscript/combined.md)
is the generated input handed to the renderer.

## Editable source

1. [Abstract](00_abstract.md)
2. [Introduction](01_introduction.md)
3. [Related work](02_related_work.md)
4. [Methods](03_methods.md)
5. [Results](04_results.md)
6. [Discussion](05_discussion.md)
7. [Conclusion](06_conclusion.md)
8. [Reproducibility](07_reproducibility.md)
9. [References](99_references.md) and [bibliography](references.bib)

The [syntax guide](SYNTAX.md) describes section, equation, figure, table, and
citation conventions. The [preamble guide](preamble.md) describes the LaTeX packages.

## Commands

Run the manuscript checks from the repository root. The public workflow selects
the same read-only gate.

```text
./run.sh manuscript        # read-only freshness, render provenance, validate --strict, check
./run.sh render            # render --format all, then check (Pandoc, pandoc-crossref, XeLaTeX, qpdf)
```

The underlying commands are `python3 scripts/manuscript.py` with the subcommands
`generate`, `manifest`, `render --format all`, `validate --strict`, and `check`.

The source sections contain `{{VARIABLE}}` markers. The generator resolves them
into `output/manuscript/` and computes PNG figures in `output/figures/`.
The `active-inference-ontology/manuscript/v2` manifest closes over the expected
inputs and generated outputs, including byte counts, SHA-256 values, and
figure-input digests.

Each successful format render records
`output/<format>/active_inference_ontology.<format>.render.json` with input hashes,
invocation/environment, toolchain identity, and output hash/size. `manifest`
does not create render provenance and rejects absent or stale render records.
A partial render updates only its own format and preserves other formats'
original receipts, including stale records.

Existing unbound publications require an explicitly admitted `render --format all`
in a separate disposable copy; never synthesize receipts from existing output
hashes. `./run.sh manuscript` checks existing evidence without regeneration;
`./run.sh render` renders all formats and then checks.

Local `generate --check` compares figure bytes directly. Set
`MANUSCRIPT_PORTABLE_CHECK=1` only where host rasterization differs. This affects
PNG-byte comparison, not input fingerprints, generated freshness, render
provenance, or output hashes. Preserve existing artifact edits; publication
requires separate integration custody. The root ontology pipeline remains
the canonical content and release gate.

For a supplemental scan of the rendered PDF, follow the
[pinned Template PDF validation guide](https://github.com/docxology/template/blob/8b2af45ba858e8419e1d9452610c261344ee8e6c/docs/modules/pdf-validation.md).
Run its standalone `pdf` command from the Template checkout with the absolute
path to [the stored PDF](output/pdf/active_inference_ontology.pdf).
Use this repository's `./run.sh manuscript` to verify the generated inputs and
the render receipts for all four formats.
