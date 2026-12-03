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

Put Pandoc 3.12.1, the pandoc-crossref 0.3.26 build for Pandoc 3.12.1,
XeLaTeX, and BibTeX on `PATH`. Install the LaTeX packages used by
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

When changing manuscript inputs, first run
`.venv/bin/python scripts/manuscript.py generate` in a disposable ontology
checkout to update the resolved Markdown and figures.

```bash
native_output="$(mktemp -d)/ontology-template"
.venv/bin/python scripts/render_template.py \
  --template "$template_checkout" \
  --output "$native_output"
```

The adapter checks the generated inputs and stages the numbered sections,
`config.yaml`, `preamble.md`, bibliography, and figures in a temporary Template
project. It runs
[`scripts/pipeline/stage_03_render.py`](https://github.com/docxology/template/blob/3f9062541a2c3f10b65ac1cf55ee80c2efaf169d/scripts/pipeline/stage_03_render.py)
with `--skip-manuscript-hydration` because the ontology generator has already
resolved the source variables. The manuscript's `render.formats` config
selects the four publications.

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

Template uses its own document templates, bibliography styles, and output
layout. Its render is a separate artifact set. Verify the stored ontology
publication and its hashes with `./run.sh manuscript`.
