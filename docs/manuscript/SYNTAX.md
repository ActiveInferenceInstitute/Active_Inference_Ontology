# Manuscript Syntax

Use the ordered Markdown source described in the [manuscript guide](README.md).
Stable labels let the renderers assign numbers and resolve references.

## Sections and formalism

Write one labeled H1 per numbered body file. Use H2 and H3 for subsections.
Define symbols and what the formula establishes in nearby prose. For displayed
equations, add a stable `eq:` label after the closing delimiter and cite that
label from the text.

```markdown
Let $T$ be the set of term records in the release.

$$
N = \lvert T \rvert
$$ {#eq:term-count}

The denominator in [@eq:term-count] includes every term record.
```

Use a table caption with a `tbl:` label and refer to the table with
`[@tbl:label]`. Keep labels stable when changing section titles or moving an
equation, figure, or table.

## Definitions, propositions, and theorems

Use fenced Divs for numbered formalisms. The formalism filter numbers each
kind independently across the complete manuscript and resolves the labels
before Pandoc-crossref handles the equations and figures.

```markdown
::: {.definition #def:stable-identity title="Stable term identity"}
The stable ID identifies one term record in a validated source.
:::

::: {.proposition #prop:identity-under-renaming}
When the source keeps the same ID, a display-label edit preserves the term identity.
:::

See [@def:stable-identity] and [@prop:identity-under-renaming].
```

Use `.theorem` with a `thm:` label for theorem statements. Put an optional
display title in `title="..."`. Cite these blocks by label and let the filter
assign the number. The local renderer includes the
[pinned Template formalism filter](../../scripts/filters/formalism.lua).

## Cover, opening figures, and body figures

Use `paper.cover.image` and `paper.cover.alt` in [config.yaml](config.yaml) for
the illustrated cover. Each `paper.frontmatter` file provides one heading with
`.unnumbered .unlisted` and one labeled opening figure. Keep body figures in the
numbered section that discusses them. Use the same figure syntax in both places.

```markdown
![Term records grouped by curation list.](output/figures/term_composition.png){#fig:composition width=82% alt="Horizontal bars compare the three curation lists. {{LIST_COUNTS}}."}
```

Give each figure a caption, a stable `fig:` label, a width, and explicit
alternative text. The caption identifies the plotted quantity, units or
denominator, and any selection or interpretation that matters. The alternative
describes the visual structure and the information conveyed by it. Keep the
caption in manuscript text and use the artwork for the marks, labels, and
legend. Refer to the figure with `[@fig:composition]`.

For a graph sample, describe which vertices and edges appear and what the
arrow means. Use the source relation type and include its meaning in prose.
For a chart of proportions, state what is counted and the denominator.

## Citations and generated values

Place `[@key]` next to the claim supported by that source and maintain the
corresponding entry in [references.bib](references.bib). Keep the authored
abstract in `00_abstract.md` and the final References heading in
`99_references.md`. The renderer fills in the bibliography.

Use `{{UPPER_SNAKE_CASE}}` for generated quantities. Update the
[claim ledger](data/claim_ledger.yaml) when changing the repository evidence
or citations for a tracked claim. Use the
[render and verification workflows](README.md#rendering-from-a-disposable-checkout)
to check the resolved text, figures, links, and citations.
