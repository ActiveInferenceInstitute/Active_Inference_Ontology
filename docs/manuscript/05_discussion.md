# Discussion {#sec:discussion}

The ontology provides a curated vocabulary with executable integrity checks. Stable identifiers and explicit statuses support curation across releases. The structured JSON exports use explicit nulls for absent definitions and examples. Applications can count gaps directly, and reviewers can inspect the preserved connection prose alongside each migrated edge.

The pipeline lets a reader regenerate the JSON, CSV, site, figures, tables, and manuscript from recorded inputs and the documented toolchain. The hashes identify the exact published bytes. Reproducing figure and publication bytes depends on the relevant renderer, rasterizer, and fonts. The executable checks establish the structural and integrity properties in [@sec:methods]. Conceptual coverage and relation semantics remain matters for domain review.

## Limitations

The primary limitation is temporal: the current content is a May 2023 snapshot. The repository records historical v1–v4 material but does not reinterpret those archives under the v2 source schema. The current release has {{MISSING_TAG}} terms without tags, {{MISSING_PRIMARY_DEFINITION}} without primary definitions, {{MISSING_CORRECT_EXAMPLE}} without correct examples, {{MISSING_INCORRECT_EXAMPLE}} without incorrect examples, and {{MISSING_CONNECTIONS}} without connection text. These are measured source properties, not silently repaired values.

The second limitation is semantic. The migration creates only `mentions` relations from textual references. It does not infer `broader`, `narrower`, `causes`, `part_of`, `inverse`, `prerequisite`, `contrasts`, or `related` edges. Future curation can add those relations with explicit review, provenance, and regression tests.

The third limitation is representational. The source schema is intentionally compact and does not yet provide multilingual labels, formal axioms, external concept identifiers, or a complete SKOS/OWL serialization. Those are extension points rather than hidden assumptions. The current design favors transparent preservation and deterministic publication while the conceptual model matures.
