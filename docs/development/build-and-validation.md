# Build and Validation

Use this guide to set up a local checkout, select checks, and understand failures.
The [release workflow](../release/workflow.md#regenerate-and-validate) owns the
order for writing generated ontology artifacts.

## Local setup

From the repository root, use Python 3.11 or later and install the pinned dependencies.

```bash
python3 -m venv .venv
./run.sh deps
./run.sh fast
```

[`run.sh`](../../run.sh) uses the interpreter in `PYTHON` when set, then
`.venv/bin/python` when present, then `python3`. The CLI uses
[`ontology.toml`](../../ontology.toml) for paths and validation policy.
Run dependency-requiring CLI commands with the same environment.

```bash
.venv/bin/python scripts/ontology.py validate --strict
.venv/bin/python scripts/ontology.py schema-check
python3 scripts/ontology.py report
```

`validate --strict` adds JSON Schema checks to source integrity, generated
freshness, and release provenance. `schema-check` isolates the schema checks.
`report` produces JSON with quality counts and any integrity errors.

### Dependency pins

- [Gate dependencies](../../requirements-ci.txt) pin `jsonschema` and `ruff`.
- [Manuscript dependencies](../../requirements-manuscript.txt) include the gate
  pins plus matplotlib and PyYAML. This is the set `./run.sh deps` installs.
- [GNN dependencies](../../requirements-gnn.txt) and the
  [GNN parser pin](../../.github/gnn-pin.json) are installed by `./run.sh gnn`.

## Gate entry point and arms

Use `./run.sh` for the default `fast` checks. To run several arms in sequence,
use a command such as `./run.sh lint docs`. The
[public workflow](../../.github/workflows/ontology.yml) calls the same arms in
its jobs, with `ubuntu-24.04` and Python 3.12.

| Command | Use it for |
| --- | --- |
| `./run.sh fast` | Ontology and sidecar regressions during development. |
| `./run.sh lint` | Ruff checks for scripts and tests. |
| `./run.sh ontology` | Strict contracts, artifact freshness, release integrity, and report/diff smoke checks. |
| `./run.sh full` | The complete regression suite. |
| `./run.sh docs` | Local links, anchors, index coverage, and gate report inventory. |
| `./run.sh manuscript` | Read-only publication freshness and render provenance. |
| `./run.sh gnn` | The pinned GNN parser and its vocabulary, bridge, and pointer conformance. Requires network access to install. |
| `./run.sh render` | Render all publication formats with the [disposable checkout workflow](../manuscript/README.md#rendering-from-a-disposable-checkout). |
| `./run.sh bench` | Measure the component arms and regenerate the [gate report](../_generated/gate.md). |
| `./run.sh all` | Runs lint, ontology, manuscript, full, docs, and GNN checks. |

### Acceptance gates

Use `./run.sh all` after dependency setup to run the local acceptance suite.
The [regression suite guide](../../tests/README.md) describes the test modules,
and the [GNN conformance guide](../../.github/GNN.md) explains the pinned job.
Hosted GitHub Actions is currently unavailable for the organization, so the workflow does not run;
the local `./run.sh all` result is the acceptance evidence. Once hosted runs are available again,
use workflow run results to establish hosted acceptance.

## Validation coverage

`./run.sh ontology` verifies these parts of the release.

| Surface | Checks |
| --- | --- |
| Source | Configured release identity, valid statuses, lists, tags, Core fields, and unique IDs, labels, and aliases. |
| Relations | Configured types, valid targets, no duplicates, and no self-relations. |
| Generated projections | Byte freshness for JSON, CSV, HTML, and the GNN bridge. |
| Manifest | A single current release, ordering, artifact kinds and contained paths, release counts, and SHA-256 digests for current and archived files. |
| Schemas | Structured source, export, and release-manifest contracts. |

The quality report makes historical gaps in tags, definitions, examples, and
connection text visible. See the [source contract](../reference/source-data-contract.md)
for which fields are required.

### Common failures

| Message or check | Where to look |
| --- | --- |
| Missing JSON Schema dependency or Ruff | Run `./run.sh deps` and use `.venv/bin/python` for direct commands. |
| A generated export or the GNN bridge is missing or stale | Follow the [regeneration sequence](../release/workflow.md#regenerate-and-validate), then rerun the failing check. |
| A manifest digest or release count differs | Review the affected file. For an approved current-artifact change, follow the [release workflow](../release/workflow.md). For archive evidence, compare with the [recorded snapshot](../release/archive-and-provenance.md). |
| A manuscript freshness or provenance check fails | Read the [manuscript guide](../manuscript/README.md) for verification and provenance. |
| The gate report no longer matches the inventory | Regenerate the report with `./run.sh bench`. |

## Manuscript publication gate

`./run.sh manuscript` checks the stored publication and its render receipts in
place. For re-rendering, follow the
[disposable checkout workflow](../manuscript/README.md#rendering-from-a-disposable-checkout).

### Figure byte checks and host portability

On a host with different figure rasterization, use
`MANUSCRIPT_PORTABLE_CHECK=1 ./run.sh manuscript` to skip rerendering the
stored figures and cover assets during the check. The stored hashes and
render receipts are still verified. Portable figure tests in `./run.sh full`
use the same setting.
See the [manuscript guide](../manuscript/README.md) for figure fingerprints, hashes,
and receipts.

## Documentation gate

`./run.sh docs` checks single-line local Markdown link, image, and reference
destinations. Relative paths use exact filename case, and local Markdown fragments
resolve to heading slugs or explicit anchors. Examples in code and comments
are excluded. The checker skips dependency folders and the immutable historical
archive. See [`check_docs.py`](../../scripts/check_docs.py) for the supported syntax.

The gate also checks that the [documentation index](../documentation-index.md)
covers guides under `docs/`. The manuscript guide maintains its own section and
edition index. When changing gate arms, adding regression tests, or updating the
source-term count, run `./run.sh bench` to refresh the
[generated gate report](../_generated/gate.md).

## Private and manual checks

The public regression suite checks the InstituteOS sidecar schema marker,
required sections, artifact and documentation paths, and `owner/repo` relation
targets. Use the complete sidecar validator in an authorized environment with
access to the private `aii_platform` package.

```bash
python -m aii_platform.aii_sidecar.validate <repo>
python -m aii_platform.aii_sidecar.validate <repo> --scan
python -m aii_platform.aii_sidecar.run <repo> --list
```

See the [sidecar integration guide](../../.aii/docs/INTEGRATION.md).
