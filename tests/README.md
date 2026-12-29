# Regression tests

Run the suite through the gate arms (from the repository root):

```bash
python3 -m venv .venv
./run.sh deps   # install pinned dependencies
./run.sh fast   # tests/test_ontology.py and tests/test_sidecar.py
./run.sh full   # python3 -m unittest discover -s tests -v
```

`fast` is the inner-loop selection: the source, export, manifest, and sidecar
contracts, with no figure rasterization or rendering. `full` is what the public
workflow runs. [`../.github/workflows/ontology.yml`](../.github/workflows/ontology.yml)
calls the same arms, so a local run and a hosted run execute the same command.

Fixtures that need a repository copy use `copy_repository()` in
`test_ontology.py`, which copies repository content only: VCS state (`.git`),
local virtual environments, and interpreter caches are excluded, so the fixtures do
not depend on a host's Git configuration or in-tree `.venv`.

- `test_ontology.py` — source, export, and manifest contracts: schema
  validation, stable IDs across label renames, duplicate IDs/labels/aliases,
  self-relations and invalid statuses, allowed historical gaps, stale generated
  artifacts, manifest hashes/order/symlink escape, mention-relation
  conservatism, CSV audit, external migration output, and configured source
  selection.
- `test_free_energy_example.py` checks the functional crosswalk, three closed forms, ambiguity, support and a counterexample to unconditional addition.
- [The formal exchange tests](test_formal_exchange.py) check published terms, overlapping groups, exact products, impossible reports, policy odds and the distinction between unresolved and absent GNN labels. They also compose two stochastic groupings and independently permute states, cells and reports.
- `test_trace_equivalence.py` expands hidden paths directly, checks a sharp length bound and distinguishes predictive agreement from equality of policy scores.
- `test_manuscript.py` — release counts in generated variables, deterministic
  generation, committed PNG canvas and validity, template sections and labels,
  manifest tampering and closure, manifest counts and figure provenance,
  the cover and opening sequence on pages 1–5, the GNN match partition and
  alias collisions, transferred input digests, rendered format content and
  structure, the CLI check path, and lexical hygiene.
- `test_template_render.py` — the staged section and figure layout and the
  new-directory requirement for native output. Follow the
  [native Template guide](../docs/manuscript/TEMPLATE.md) to run the upstream renderer.
- `test_report_gate.py` — regression discovery and benchmark regeneration when
  the inventory is missing or stale.
- `test_sidecar.py` — structural checks for the InstituteOS `.aii/` sidecar:
  schema marker and required sections, repository identity and provenance,
  artifact paths and kinds, documentation paths, relations and links, and task
  commands. The authoritative sidecar validator is private; this is the public
  dependency-light check.
- `test_check_docs.py` — Markdown link destinations, heading and explicit
  anchors, exact-case path resolution, repository boundaries, and diagnostics.
- `gnn_bootstrap.py` checks shared pin-reader agreement, the exact installed Git
  revision, and audited URI handling. `./run.sh gnn` runs this module after
  installation, then calls the upstream pointer checker.

The tests load `schemas/source-v2.json`, `schemas/export-v2.json`, and
`schemas/manifest-v2.json` by name. Keep those filenames stable.

The [experiment tests](test_experiment_design.py) compare exact feedback planning with exhaustive enumeration of depth-three decision trees.

The [control budget tests](test_control_budget.py) enumerate causal binary trees and verify optimal decisions under unequal priors.

The [approximation tests](test_trace_approximation.py) compare feedback
experiments with coupling bounds and enumerate short continuous-mixture
records. The [projection tests](test_functional_projection.py) check the
signed cost identities and forbidden inputs. The parser-only
[model checks](gnn_midpoints.py) run under `./run.sh gnn`.
