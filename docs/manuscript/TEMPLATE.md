# Render with docxology/template

Use this guide to run Template's native Stage 03 renderer against the ontology
manuscript. The [manuscript guide](README.md) covers the repository's own
render receipts and publication checks.

## Set up Template

The adapter uses commit `3f9062541a2c3f10b65ac1cf55ee80c2efaf169d` of
[`docxology/template`](https://github.com/docxology/template/tree/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d).
Create Template's Python environment with Python 3.14 and `uv`.

```bash
template_checkout=$(mktemp -d)
git clone --filter=blob:none --no-checkout https://github.com/docxology/template.git "$template_checkout"
git -C "$template_checkout" checkout --detach 3f9062541a2c3f10b65ac1cf55ee80c2efaf169d
(cd "$template_checkout" && uv sync --locked --no-default-groups --python 3.14)
```

Put Pandoc, a matching build of pandoc-crossref 0.3.26, XeLaTeX and BibTeX
on `PATH`. This edition used Pandoc 3.14 with the 3.14 build of the filter.
For Pandoc 3.12.1, use the filter built against 3.12.1. Install the LaTeX packages used by
[Template's renderer](https://github.com/docxology/template/blob/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d/docs/usage/output-formats.md).
If you already have the pinned commit and a prepared environment, pass their
paths directly. The adapter defaults to the Template checkout's
`.venv/bin/python` and accepts `--template-python` for a different executable.

## Run Stage 03

From the ontology repository root, create the local environment if needed.

```bash
python3 -m venv .venv
./run.sh deps
```

For a new native edition, run
`.venv/bin/python scripts/manuscript.py generate` in a disposable ontology
checkout. It chooses the manuscript date and generates the resolved Markdown,
cover, figures, and native configuration. Use `generate --date YYYY-MM-DD`
to select a specific date. [Manuscript edition date](README.md#manuscript-edition-date)

```bash
native_output="$(mktemp -d)/ontology-template"
.venv/bin/python scripts/render_template.py \
  --template "$template_checkout" \
  --output "$native_output"
```

The adapter checks the stored generated inputs and stages the numbered
sections, preamble, bibliography, generated PNG cover, and figures in a
temporary Template project. It stages `output/manuscript/template.yaml` as
`config.yaml`, so the native editions use the recorded manuscript date. It runs
[`scripts/pipeline/stage_03_render.py`](https://github.com/docxology/template/blob/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d/scripts/pipeline/stage_03_render.py)
with `--skip-manuscript-hydration` because the ontology generator has already
resolved the source variables. The manuscript's `render.formats` config
selects the four publications. Template reads the cover and the ordered opening
figures from `paper.cover` and `paper.frontmatter` in the staged configuration.
It processes the
[fenced formalism blocks](SYNTAX.md#definitions-propositions-and-theorems)
with its built-in filter before equation cross-references and bibliography citations.

The adapter checks that all four combined files exist and runs
[Template's standalone PDF validator](https://github.com/docxology/template/blob/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d/docs/modules/pdf-validation.md)
for unresolved references, missing citations, and content outside the page bounds.

## Read the outputs

The output directory keeps Template's supporting files and stage log together.

| Format | Path under the output directory |
| --- | --- |
| PDF | `pdf/active_inference_ontology_combined.pdf` |
| HTML | `web/index.html` |
| DOCX | `docx/active_inference_ontology_combined.docx` |
| EPUB | `epub/active_inference_ontology_combined.epub` |
| Stage log | `template-stage-03.log` |
| PDF validation log | `template-pdf-validation.log` |

## Verify the opening sequence

Review the native PDF's first five pages against the [opening figure plan](README.md#cover-and-opening-figures).
Confirm the GNN comparison fills page 5 and the contents follow it.
Use the same [page review commands](README.md#review-a-rendered-edition), with
`pdf="$native_output/pdf/active_inference_ontology_combined.pdf"`. Template applies
its own typography and bibliography styles. Review the native HTML, DOCX, and
EPUB for the reading order and figure captions. Native PDF, HTML, and EPUB
include the illustrated cover. For an illustrated DOCX, use the
[stored DOCX edition](output/docx/active_inference_ontology.docx).

The native files and validation logs have their own output directory. To check
the hashes and receipts of the stored ontology publication, run `./run.sh manuscript`.
