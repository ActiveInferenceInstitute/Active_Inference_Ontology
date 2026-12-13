# Active Inference Ontology Manuscript

**Daniel Ari Friedman**

Active Inference Institute

This directory contains the template-compatible source for the ontology data
descriptor. Edit the ordered Markdown sections, the bibliography, the preamble,
or the claim ledger as appropriate. The renderer resolves variables and
cross-references from the ontology release data. See the [documentation index](../documentation-index.md)
and the [build and validation guide](../development/build-and-validation.md).

## Mathematical supplement

[State resolution, observation sequences and three free energy functionals](representation-resolution.md)
extends the discussion with a finite error certificate, a continuous sensor
and projection identities. The separate supplement includes links to the
native GNN models and reproducible numerical results. The four stored
formats below contain the original data descriptor.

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
assembles the opening figures and body in reading order. The PDF renderer
uses `output/manuscript/pdf.md` for the fixed-page layout.
For tagged editions and checksum verification, see the
[GitHub publication guide](../release/publication.md#download-and-verify).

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

## Cover and opening figures

The generator draws the cover from the [canonical ontology source](../../ontology.source.json).
Each term has a node on its curation-list rail, with a larger node for a term
incident to an edge. Each plotted path connects two stored `mentions`
endpoints. The cover omits arrowheads at this scale. Open the directed
network on page 3 to inspect direction for the focal sample.
[`paper.cover.alt` in the manuscript config](config.yaml) describes the cover.

The same drawing produces an [SVG cover](output/figures/cover.svg) for the
standalone HTML, a [vector PDF cover](output/figures/cover.pdf) for the local
PDF, and a [PNG cover](output/figures/cover.png) for local DOCX and EPUB and
the native Template renderer.
The manuscript date is typeset from the edition metadata.

| PDF page | Content |
| --- | --- |
| 1 | Title, edition date, record and edge counts, graph and concentration of incoming mentions in Core. |
| 2 | [Vocabulary portrait](00a_vocabulary.md) with tagged and untagged records by curation list, plus counts by tag. |
| 3 | [Directed term network](00b_network.md) with the one-hop neighborhood around **Active Inference** and its scale relative to the release graph. |
| 4 | [Release reading guide](00c_reading_guide.md) with the Accuracy note, its two outgoing mentions and three distinct free energy scores. |
| 5 | [Matching GNN labels](00d_gnn_bridge.md) with one symbol per declaration, both normalization rules and a shared stable ID. |

The four opening figure pages follow the ordered `paper.frontmatter` sources
in [config.yaml](config.yaml). Each contains one primary figure with a separate
caption. The local PDF renderer reads body margins from `metadata.geometry`.
The native Template renderer applies the geometry setting from
[preamble.md](preamble.md). Keep those values aligned when adjusting the margins.

The cover and figures use black and gray on white, with red accents.
Counts, labels and shapes also identify the comparisons. On page 4 the
[finite example](../../scripts/free_energy_example.py) supplies the costs in
nats. Its source is part of each render receipt. The
[discussion](05_discussion.md) derives the effect of changing the candidate
law. The [state-space guide](../integration/state-space-models.md) checks
sensor orientation with a second, asymmetric example.

The network figure shows every recorded incident `mentions` edge for the focal
term. Arrows run from the source term with a connection note to the term it names.
One arrow in each direction represents reciprocal mentions. The sample shows
the focal term and its direct neighbors. Read the complete graph in the
[JSON export](../../ontology.json). [Relation contract](../reference/json-export-contract.md#graph)

The coverage figure divides each populated field count by the number of
records in its column. The **All** column uses the complete release. Graph
links and field coverage describe recorded metadata. The integrity figure shows
digest prefixes for quick identification. Compare the full digests in the
[release manifest](../../releases.json). [Source contract](../reference/source-data-contract.md)

The sensitivity analyses compare lexical mention extraction under two overlap
rules and GNN label resolution under two normalizers. [Recompute the page 5 counts](../integration/gnn-matching.md) to check the label comparison. See the
[methods](03_methods.md) for the comparison rules and the
[computed variables](data/manuscript_variables.json) for the measured results.

HTML and EPUB follow the same reading order and reflow with the viewport or
reader settings. DOCX layout depends on the word processor. Check the fixed
page numbers in the PDF and the figure order and captions in the other editions.

## Upstream Template alignment

The manuscript uses Template's standalone project layout and its
[manuscript semantics](https://github.com/docxology/template/blob/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d/docs/guides/manuscript-semantics.md).
The source has numbered Markdown sections, a bibliography, a fenced LaTeX
preamble, and the upstream `paper`, `authors`, and `render.formats` configuration
keys. The figure registry binds each label, file, caption, and alternative text
to its source section. Run the [pinned Template renderer and PDF validator](TEMPLATE.md)
to produce and verify the native editions in a separate output directory.

The local renderer projects the same source to standalone Pandoc inputs.
The [pinned Template formalism filter](../../scripts/filters/formalism.lua) numbers
and links definitions, propositions, and theorems before Pandoc-crossref resolves
equations, figures, and tables. Local PDFs use citeproc and XeLaTeX. Template's
native PDF uses its built-in copy of the filter and natbib for bibliography
citations. [Formalism syntax](SYNTAX.md#definitions-propositions-and-theorems)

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
into `output/manuscript/`, derives local and native metadata and cover inputs,
and generates the cover and data figures in `output/figures/`.
The `active-inference-ontology/manuscript/v2` manifest closes over the expected
inputs and generated outputs, including the cover, formalism filter, byte
counts, SHA-256 values, and figure-input digests.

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

### Manuscript edition date

Fresh generation and rendering take today's calendar date in
`publication.timezone`. This project uses `America/Los_Angeles`. The generator
records the date and timezone in [edition.json](output/manuscript/edition.json) and projects
the date into the local and native rendering metadata. The ontology's v5
content release carries its own date, May 25, 2023.

Use `--date YYYY-MM-DD` on `generate` or `render` to select a repeatable
edition date. For example, these two commands select December 3, 2026.

```bash
.venv/bin/python scripts/manuscript.py generate --date 2026-12-03
.venv/bin/python scripts/manuscript.py render --format all --date 2026-12-03
```

`render` generates its own inputs, so use the first command to prepare inputs
independently or for the [native Template adapter](TEMPLATE.md). Use a full
render to publish a new date across all formats. To preview a single format
with the stored edition's date, pass that date explicitly.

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

### Separate generation and typesetting

When the [reference rasterizer](../development/build-and-validation.md)
and publishing tools run on different hosts, first generate an edition in
a disposable reference copy. Verify it without portable mode.

```bash
python scripts/reference_toolchain.py --check
python scripts/manuscript.py generate
MANUSCRIPT_PORTABLE_CHECK=0 python scripts/manuscript.py generate --check
```

Save the printed **Render inputs SHA-256** independently. Transfer the complete
source and generated files without modification. On the typesetting host,
use that recorded digest as `digest` in the command below.

```bash
MANUSCRIPT_PORTABLE_CHECK=1 python scripts/manuscript.py render --format all --inputs-sha256 "${digest:?missing reference digest}"
MANUSCRIPT_PORTABLE_CHECK=1 ./run.sh manuscript
```

This mode keeps the recorded edition date. It checks the input paths and
their file hashes before rendering and again for each format, then renders
fresh publications and receipts. The digest identifies bytes. It cannot
authenticate the machine that generated them. Verify the transferred
publications and receipts on the reference copy with
`MANUSCRIPT_PORTABLE_CHECK=0 ./run.sh manuscript` before accepting them.
For a single host use the ordinary full render above.

## Toolchain

Install Pandoc and a pandoc-crossref executable built for that exact Pandoc
release. The verified pair is [Pandoc 3.12.1](https://github.com/jgm/pandoc/releases/tag/3.12.1)
and [pandoc-crossref 0.3.26](https://github.com/lierdakil/pandoc-crossref/releases/tag/v0.3.26).
Check `pandoc --version` and `pandoc-crossref --version`. Install XeLaTeX and
qpdf for PDF output. The receipt records executable versions and hashes. TeX
and qpdf versions can affect the resulting PDF bytes.

## Verification and provenance

Use `./run.sh manuscript` to verify the generated inputs and all four render
receipts. The check uses the stored edition date, so the artifact record can
be verified on a later day. The render sets `SOURCE_DATE_EPOCH` to midnight UTC
on that day and uses the same day for EPUB archive timestamps.
The regression suite also checks internal links, bibliography
citations, equations, and figure alternatives in HTML, DOCX, and EPUB.
The standalone HTML uses embedded images and MathML. The PDF is an
untagged typeset edition.

Figure generation uses Matplotlib's built-in defaults and the settings pinned
in the renderer to isolate the output from local style overrides. When host
rasterizers differ, `MANUSCRIPT_PORTABLE_CHECK=1 ./run.sh manuscript` skips
the figure and cover render comparisons. The check still verifies the stored
artifact hashes, registry fingerprints, edition metadata, generated text, and
render receipts.

### Review a rendered edition

Run the checks below from the publication checkout after rendering. Poppler's
`pdfinfo`, `pdftoppm`, `pdfimages`, and `pdftotext` help with a page-by-page review.

```bash
./run.sh manuscript
pdf=docs/manuscript/output/pdf/active_inference_ontology.pdf
review_dir=$(mktemp -d)
pdfinfo "$pdf"
pdftoppm -f 1 -l 5 -r 144 -png "$pdf" "$review_dir/page"
pdfimages -f 1 -l 5 -list "$pdf"
pdftotext -f 1 -l 5 -layout "$pdf" "$review_dir/opening-pages.txt"
```

Open the five page images to check the cover, figure order, legibility, separate
captions, and page edges. The image inventory lists the primary image on each
figure page and may list that image's transparency mask separately. Inspect the
local PDF's vector cover using the page preview. Review the body at its
configured text margins. Check
that numbers and references resolve for equations and formalisms, and that the
scholarly claims point to the appropriate citations and repository evidence.
In HTML, DOCX, and EPUB, check that the visual order, captions, accessible
alternatives, and references survive reflow. For a native Template render,
repeat the inspection on its own PDF path. [Template render guide](TEMPLATE.md)
