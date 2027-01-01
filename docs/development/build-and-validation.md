# Build and Validation

Use this guide to set up a local checkout, select checks, and understand failures.
The [release workflow](../release/workflow.md#regenerate-and-validate) owns the
order for writing generated ontology artifacts.

## Local setup

The ontology scripts require Python 3.11 or later. For `./run.sh all` and
`./run.sh gnn` use Python 3.12 through 3.14. The [pinned GNN parser](../../.github/gnn-pin.json)
at v6.0.0 declares `Requires-Python: >=3.12,<3.15`. Python 3.15 can run
the [snapshot comparison](../integration/formal-exchange.md#review-several-candidates-against-one-baseline)
independently. Use the supported parser environment for final acceptance.

From the repository root, install the pinned dependencies.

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
freshness, and release provenance. The schema gate also compares the GNN
bridge's term IDs, counts, resolution states and provenance against the
live export and reviewed labels. Use `schema-check` to run the schema gate
independently of the general freshness checks.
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
| `./run.sh gnn` | The pinned GNN parser and its vocabulary, bridge, pointer and [two model checks](../../tests/gnn_midpoints.py). Requires network access to install. |
| `./run.sh render` | Render all publication formats with the [disposable checkout workflow](../manuscript/README.md#rendering-from-a-disposable-checkout). |
| `./run.sh bench` | Measure the component arms and regenerate the [gate report](../_generated/gate.md). |
| `./run.sh all` | Runs lint, ontology, manuscript, full, docs, and GNN checks. |

### Acceptance gates

Use `./run.sh all` after dependency setup to run the local acceptance suite.
The [regression suite guide](../../tests/README.md) describes the test modules,
and the [GNN conformance guide](../../.github/GNN.md) explains the pinned job.
Hosted GitHub Actions is currently unavailable for the organization, so the workflow does not run;
the local `./run.sh all` result recorded on the pull request is the required merge evidence.
The workflow keeps its `pull_request` and `push` triggers, so once hosted runs are available
again workflow run results establish hosted acceptance.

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

The reference rasterizer is the Institute workstation (host `institute`,
Arch Linux/Omarchy, kernel 7.3.6), chosen by the owner on 2026-12-09. Its
toolchain is recorded in [`reference-toolchain.json`](reference-toolchain.json)
by `scripts/reference_toolchain.py` (fingerprint `b5211f8704d223ef`):

| Component | Version |
| --- | --- |
| Platform | Linux x86_64 |
| Python | 3.12.16 |
| matplotlib | 3.11.2 (pinned in `requirements-manuscript.txt`) |
| NumPy | 2.5.5 |
| FreeType | 2.14.3 (bundled with the matplotlib wheel) |
| Fonts | DejaVu Sans and DejaVu Serif, regular and bold, bundled with matplotlib (sha256 in the JSON) |

`./run.sh manuscript` runs `scripts/reference_toolchain.py --check` first. On
the reference toolchain it byte-compares every regenerated figure and cover
asset with the committed files. On any other host it prints a notice and
falls back to `MANUSCRIPT_PORTABLE_CHECK=1`, which skips rerendering the
stored figures and cover assets; the stored hashes and render receipts are
still verified. Setting `MANUSCRIPT_PORTABLE_CHECK` explicitly (to `0` or `1`)
overrides the automatic choice. Portable figure tests in `./run.sh full` use
the portable setting.

Evidence (2026-12-09, reference host): two runs of `scripts/manuscript.py generate`
left every committed figure unchanged, and both produced these sha256 digests:

| File | sha256 |
| --- | --- |
| `cover.png` | `f6b28f414357b8e6cfef3d55cb1a407ae97c4d7d8d4aff5618a26f35571bbec4` |
| `cover.pdf` | `983f0601747ee65b92655a939932ed6fc8778bd0df191382fb196ea36969f635` |
| `cover.svg` | `711dff27881c7eb82df2ab822b5de5c73f20e7d69f25b05e18f25a5bf6acdc10` |
| `metadata_completeness.png` | `8c2c4b867c264f968aa3c54fa72d0c762a2adc4fae748012a1cddd31da0225eb` |
| `pipeline_provenance.png` | `dae8328dcb69cbb4cd2a742d8d03c87ee2bf7fde1d719a31e61fe79d541b9c20` |
| `reading_guide.png` | `aecad21ad9cbd2d407d7aa82fb52fbd9dcd3ced14a236a14c5e398537e1eba2e` |
| `relation_structure.png` | `630f5ab4a5d139a629c0fedecaeb515328c8eca3794f96096c58013572bbd4df` |
| `release_history.png` | `bbe20cf9cc315ec093a5d02de03d79453d6bd3a043d67715fa8bc53c04fd4150` |
| `term_composition.png` | `064e7f81e596c4da1b0bb4a1022ba5eb286135141eb9cfe8b23445af9c29a8ce` |
| `term_network.png` | `1abb1013110d2fa356d0e56677266eb9852043797c2a1f972d52e1c322bd7cb1` |
| `validation_integrity.png` | `580228522a3dc09c7e81f843f610c91cc8ee9d4afae0f10c541dfb9e18bb9d11` |
| `vocabulary_portrait.png` | `ece3cc5b505ab18c407866ba6ca57843e7540c7b052e6b27abf74d002ec51ebf` |

This table records the earlier edition. The [current figure registry](../manuscript/output/figures/figure_registry.json) also includes the GNN comparison.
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
