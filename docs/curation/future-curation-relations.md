# Future Curation: Typed Relations and Alias-Aware Mention Extraction

**Status** Declined (owner, 2026-12-09): mention relations stay exact-phrase only. Neither
option below is adopted; the exact-phrase contract and its regression test
(`test_mention_relations_are_exact_word_boundary_and_conservative`) stay. This page is kept as
the record of what was considered.
**Owner:** Active Inference Institute (semantic curation lead + release maintainer).
**Last updated:** 2026-08-01

## Purpose

Both options change the curated graph. Adoption requires domain-curator review
of the proposed edge counts and meanings before updating `ontology.source.json`.

## Current contract (what exists and must not regress)

- `scripts/ontology.py::mention_relations` creates a `mentions` edge for every **exact,
  case-insensitive, word-boundary** occurrence of another term's canonical label in the
  owning term's `connectionsText`.
- Matching uses the canonical label's exact spelling, apart from case. See the
  [source contract](../reference/source-data-contract.md#identity-and-relation-policy).
- Stronger relation types are already representable in the v2 schema
  (`relation_types` in `ontology.toml`) but are only added deliberately.

## Option A — Alias-aware mention pass (codified, low-risk)

**What:** extend `mention_relations` to also match each term's curated `aliases`, still
word-boundary and case-insensitive, still emitting only `mentions`.

**Why it matters:** today an alias like "FEP" for "Free Energy Principle" produces no edge
even when it is the exact phrase used in another term's connections text. Aliases were
already curated as non-canonical labels in the source, so matching them is a mechanical
completion rather than a semantic invention.

**Risks / controls:**
- Alias collisions across terms are already rejected by `validate_source`; the pass must
  run before that guarantee so a shared alias does not become a spurious multi-target edge
  (dedupe to one `mentions` edge per unique target).
- Any alias that casefolds to another term's canonical label must be skipped to avoid
  doubling.
- Compare the edge-count change with the current [release manifest](../../releases.json).
  Record the result in the release notes and regenerate the affected ontology
  and manuscript artifacts.

## Option B — Reviewed native typed-relation curation

**What:** curators add explicit `related` / `part_of` / `broader` / `narrower` /
`prerequisite` / `contrasts` / `causes` / `inverse` edges directly in
`ontology.source.json`, each with provenance and a regression test.

**Why it matters:** the manuscript's central claim is that free-text connections are
preserved as auditable `mentions` "without automatic semantic strengthening." Native
typed relations are the reviewed path to real semantics.

**Risks / controls:**
- Every edge is human-reviewed; the validator already enforces known targets, known types,
  no self-loops, and no duplicates.
- Edges must carry a justification in the claim ledger or a curation note so provenance is
  preserved; `diff` already reports `relationChanges`.

## Recommendation

Pursue **Option A** first (it is mechanical, within the existing conservative contract,
reversible, and directly addresses the documented gap), then layer **Option B** edges by
curator review. Before either lands:

1. Approve this proposal (owner + curator sign-off).
2. Implement `mention_relations` alias support with the regression tests above.
3. Follow the [release workflow](../release/workflow.md#regenerate-and-validate)
   to rebuild projections before synchronizing the manifest.
4. Review the [version diff](../release/version-diff.md), record the count change
   in the release notes, and complete [release sign-off](../release/workflow.md#final-sign-off).
