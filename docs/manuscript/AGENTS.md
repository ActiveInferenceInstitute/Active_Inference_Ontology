# Manuscript Operations

The Markdown sections in this directory are the editable manuscript source.
`scripts/manuscript.py` generates the cover, metrics, tables, figures, resolved
sections, and publication files.

Use this order for a release:

1. Validate the ontology source and its generated release closure.
2. In an admitted disposable publication copy, generate resolved sources and
   figures. Generation and rendering use today's date in the publication
   timezone by default. Pass `--date` to select a specific edition.
3. Use `render --format all` for a full publication.
4. Run strict manuscript validation and final freshness/provenance checks.
5. Publish only reviewed artifacts under integration custody; never backfill provenance for existing files.

Regenerate files below `output/` with their producer. The manuscript checks
verify the stored edition date and artifacts. The source model and its release
manifest define the underlying ontology release.
