# Maintaining the documentation

Start with the [repository agent guide](../AGENTS.md) for the editable source,
generated outputs, and checks. The [documentation home](README.md) routes readers
by task. The [documentation index](documentation-index.md) lists the modules and
their pages.

## Where changes belong

| Change | Owning guide |
| --- | --- |
| Field meanings, identity, allowed values, or shapes | [Data reference](reference/README.md) |
| Ontology editing, evidence, or reviewer responsibilities | [Curation](curation/README.md) |
| Local setup, command selection, and gate behavior | [Development](development/README.md) |
| Downstream consumer examples and mapping integrations | [Integration](integration/README.md) |
| Regeneration order, release metadata, archives, or version comparisons | [Releases](release/README.md) |
| Manuscript authoring, rendering, or publication evidence | [Manuscript](manuscript/README.md) and its [agent guide](manuscript/AGENTS.md) |

Keep each procedure in its owning guide and link there from related pages. When
adding, renaming, or removing a guide, update the relevant topic README and the
documentation index. Manuscript sections and editions are indexed by the
manuscript guide.

## Checks

Use relative links with descriptive text. Verify facts about the current release
with `python3 scripts/ontology.py report` or by inspecting
[`releases.json`](../releases.json). Link to the [generated gate report](_generated/gate.md)
for arm timings and inventory counts.

Run `./run.sh docs` from the repository root after documentation changes. See the
[documentation gate](development/build-and-validation.md#documentation-gate) for
coverage and the procedure for refreshing measured results.
