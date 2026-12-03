# Curation Governance

## Roles

| Role | Responsibility |
| --- | --- |
| Proposer | Prepares a source change with motivation and evidence. |
| Curator | Checks identity, metadata, definitions, examples, and relations. |
| Domain reviewer | Checks technical meaning and relation semantics. |
| Release steward | Confirms tests, generated artifacts, hashes, archives, and sign-off. |

## Approval criteria

The source passes [validation](../development/build-and-validation.md#validation-coverage),
including stable identity, Core completeness, and relation integrity. The
generated projections and release manifest pass their freshness and integrity
checks. Reviewers inspect the quality report and [structured diff](../release/version-diff.md).
Changes in meaning or relation semantics include evidence in the curation proposal.

## Required checks

After following the [curation workflow](workflow.md), use the
[release validation sequence](../release/workflow.md#regenerate-and-validate) and run
`./run.sh full`. Content releases also require archive review and approval by
the curator, domain reviewer, and release steward. See [release sign-off](../release/workflow.md#final-sign-off).
