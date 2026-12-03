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
citation conventions. Edit [config.yaml](config.yaml) for publication metadata
and [preamble.md](preamble.md) for PDF typesetting.

## Upstream Template alignment

The manuscript uses Template's standalone project layout and its
[manuscript semantics](https://github.com/docxology/template/blob/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d/docs/guides/manuscript-semantics.md).
The source has numbered Markdown sections, a bibliography, a fenced LaTeX
preamble, and the upstream `paper`, `authors`, and `render.formats` configuration
keys. The figure registry binds each label, file, caption, and alternative text
to its source section. Run the [pinned Template renderer and PDF validator](TEMPLATE.md)
to produce and verify the native editions in a separate output directory.

The local renderer projects the same source to standalone Pandoc inputs and
resolves Pandoc-crossref labels before citeproc handles bibliography citations.
Local PDFs use citeproc and XeLaTeX. Template's native PDF uses natbib.

## Commands

Run the manuscript checks from the repository root. The public workflow selects
the same read-only gate.

```text
./run.sh manuscript        # read-only freshness, render provenance, validate --strict, check
./run.sh render            # render --format all, then check (Pandoc, pandoc-crossref, XeLaTeX, qpdf)
```

The underlying CLI is `scripts/manuscript.py` with the subcommands
`generate`, `manifest`, `render --format all`, `validate --strict`, and `check`.

The source sections contain `{{VARIABLE}}` markers. The generator resolves them
into `output/manuscript/`, derives `pandoc.yaml` and `preamble.tex` for the
local renderer, and computes PNG figures in `output/figures/`.
The `active-inference-ontology/manuscript/v2` manifest closes over the expected
inputs and generated outputs, including byte counts, SHA-256 values, and
figure-input digests.

Each successful format render records
`output/<format>/active_inference_ontology.<format>.render.json` with input hashes,
invocation/environment, toolchain identity, and output hash/size. `manifest`
does not create render provenance and rejects absent or stale render records.
A partial render updates only its own format and preserves other formats'
original receipts, including stale records. `check` verifies that each standalone
receipt agrees with the copy embedded in the artifact manifest.

Existing unbound publications require an explicitly admitted `render --format all`
in a separate disposable copy; never synthesize receipts from existing output
hashes. `./run.sh manuscript` checks existing evidence without regeneration;
`./run.sh render` renders all formats and then checks.

## Rendering from a disposable checkout

Run the release checks and renderer in the disposable checkout after regenerating
any ontology inputs that changed.

```bash
python3 -m venv .venv
./run.sh deps
./run.sh ontology
./run.sh render
```

`render` regenerates the resolved Markdown and figures, renders all four formats,
and verifies the finished artifacts. Use `.venv/bin/python scripts/manuscript.py render
--format html` for a format-specific preview. To qualify a publication, run the
full render and review the resulting artifacts and receipts together.

## Toolchain

Install Pandoc and a pandoc-crossref executable built for that exact Pandoc
release. The verified pair is [Pandoc 3.12.1](https://github.com/jgm/pandoc/releases/tag/3.12.1)
and [pandoc-crossref 0.3.26](https://github.com/lierdakil/pandoc-crossref/releases/tag/v0.3.26).
Check `pandoc --version` and `pandoc-crossref --version`. Install XeLaTeX and
qpdf for PDF output. The receipt records executable versions and hashes. TeX
and qpdf versions can affect the resulting PDF bytes.

## Verification and provenance

Use `./run.sh manuscript` to verify the generated inputs and all four render
receipts. The regression suite also checks internal links, bibliography
citations, equations, and figure alternatives in HTML, DOCX, and EPUB.
The standalone HTML uses embedded images and MathML. The PDF is an
untagged typeset edition.

Figure generation uses Matplotlib's built-in defaults and the settings pinned
in the renderer to isolate the output from local style overrides. When host
rasterizers differ, `MANUSCRIPT_PORTABLE_CHECK=1 ./run.sh manuscript` skips
new rasterization. The check still verifies each stored figure and its hash,
registry fingerprints, generated text, and render receipts.
