# Manuscript Syntax

The manuscript follows the template project conventions.

- Write one labelled H1 per numbered Markdown file, and use H2 and H3 for subsections. The renderer numbers sections using their labels.
- Displayed equations use Pandoc-crossref labels such as `{#eq:ontology-model}` and references such as `[@eq:ontology-model]`.
- Figures declare a caption, a stable label, a width, and an explicit alternative. Refer to each figure from the prose. The generator copies the authored metadata to `output/figures/figure_registry.json`.
- Tables use a caption line with `{#tbl:name}`.
- Citations use `[@key]` and resolve against `references.bib`.
- Source variables use `{{UPPER_SNAKE_CASE}}` and are resolved only into `output/manuscript/`.

For example, a figure can declare its caption separately from what a reader
needs to know about the image.

```markdown
![Terms grouped by curation list.](output/figures/term_composition.png){#fig:composition width=82% alt="Horizontal bars compare the three curation lists. {{LIST_COUNTS}}."}
```

Refer to it with `[@fig:composition]`. Use the same pattern to refer to every
numbered table and equation. Keep the authored abstract in `00_abstract.md`
and the last heading in `99_references.md`; citeproc fills in the bibliography.
The renderer validates labels, references, image paths, citations, section order,
and generated hashes before a release is accepted.
