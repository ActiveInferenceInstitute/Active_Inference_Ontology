# Curation Workflow

Edit [`ontology.source.json`](../../ontology.source.json). Use the
[source data contract](../reference/source-data-contract.md) for required fields and
the [governance guide](governance.md) for semantic review and approval.

## Add or edit a term

1. Assign a unique `term-...` ID to a new record. Preserve the ID when editing a
   published record.
2. Set the display label, aliases, status, list, and tag. For Core terms, include
   a tag, primary definition, and correct example. Include the source provenance
   required by the contract and retain it for imported records.
3. Preserve free-text discussion in `connectionsText`. When a relation asserts
   more than a textual mention, record the evidence for its direction and type in
   the review. Use stable target IDs in the source.

## Rename, retire, or merge

- Keep the existing `id` when changing `term`. Add the former label to `aliases`
  when it remains useful for lookup and is unique across terms.
- Retain published records when applying `deprecated`, `merged`, or `retired`
  status. Document any reviewed replacement and its stable ID in the curation proposal.

## Review the generated changes

Run the [regeneration and validation sequence](../release/workflow.md#regenerate-and-validate).
Review the quality report for gaps in historical records and the structured diff
for identity, metadata, and relation changes. Verify that a rename appears under
the same ID, and check each new relation's direction, type, and target.
