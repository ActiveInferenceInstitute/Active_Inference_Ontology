# Build and Validation

The toolchain is `scripts/ontology.py` and is configured by `ontology.toml`.
Build, export, and ordinary structural validation require Python 3.11+. For a fresh
checkout, install the gate dependencies into a dedicated environment before running
the checks.

```bash
python3 -m venv .venv
./run.sh deps
```

The command-line tools can also run individually. Use the virtual environment's
interpreter for commands that need installed dependencies.

```bash
.venv/bin/python scripts/ontology.py validate --strict
.venv/bin/python scripts/ontology.py schema-check
python3 scripts/ontology.py report
python3 scripts/ontology.py audit-csv INPUT.csv
```

Regeneration writes files. Run it after editing their inputs and follow the
[release workflow](../release/workflow.md) if the ontology or its projections change.

```bash
python3 scripts/ontology.py build
python3 scripts/ontology.py export-csv
python3 scripts/ontology.py site
python3 scripts/ontology.py gnn-terms
python3 scripts/ontology.py sync-manifest
```

## Gate entry point and arms

[`../run.sh`](../../run.sh) is the single gate entry point. Each arm runs the exact
command the public workflow runs, so `.github/workflows/ontology.yml` calls arms
instead of restating commands and there is no second copy to drift. With no arm
(`./run.sh`), it runs `fast` — the default is the cheap inner-loop selection, not the
full gate.

```bash
./run.sh deps         # install pinned gate and manuscript dependencies
./run.sh lint         # ruff, policy in ruff.toml
./run.sh ontology     # validate --strict, schema-check, build/export-csv/site --check, report, diff
./run.sh fast         # regression subset without the publication layer (inner loop)
./run.sh full         # python -m unittest discover -s tests -v
./run.sh docs         # scripts/check_docs.py: relative links, anchors, index coverage, gate report freshness
./run.sh manuscript   # read-only generated freshness, render provenance, validate --strict, check
./run.sh render       # render PDF/HTML/DOCX/EPUB (Pandoc, pandoc-crossref, XeLaTeX, qpdf)
./run.sh gnn          # pinned GNN parser conformance (installs the pin; needs network)
./run.sh bench        # measure every arm and regenerate docs/_generated/gate.md
./run.sh all          # every arm the public workflow runs
```

| Arm | Public job | Needs |
| --- | --- | --- |
| `deps` | `gate` | network on a cold environment |
| `lint`, `ontology`, `full`, `docs`, `manuscript` | `gate` | `requirements-manuscript.txt` |
| `gnn` | `gnn-conformance` | `requirements-gnn.txt` plus network for the pinned parser |
| `render` | manual | the full Pandoc/XeLaTeX/qpdf toolchain |
| `fast` | local inner loop | `requirements-ci.txt`, `PyYAML` |

Two selections are deliberate. `fast` runs `tests/test_ontology.py` and
`tests/test_sidecar.py`: the source, export, manifest, and sidecar contracts without
figure rasterization or rendering. `full` runs the whole suite, which the `full` arm is
the only definition of. The arms are individually runnable and composable
(`./run.sh lint docs`), so a focused change does not pay for unrelated arms.

The generated [gate report](../_generated/gate.md) records its measurement host,
each arm’s duration and outcome, and the current test and source-term counts.
Run `./run.sh bench` after changing the gate or adding tests. The benchmark
checks its new inventory in a temporary file before replacing the committed
report. Dependency installation uses the selected environment and its cache.

Interpreter selection: `PYTHON=/path/to/python ./run.sh …` overrides; otherwise the
arm uses `.venv/bin/python` when present, then `python3` from `PATH`. A local `.venv`
is ignored by Git and excluded from the lexical-hygiene scan, so `./run.sh deps` inside
the checkout is safe.

### Dependency pins

- `requirements-ci.txt` — gate dependencies: the JSON Schema validator and `ruff`.
- `requirements-manuscript.txt` — publication layer; it includes `-r requirements-ci.txt`
  so the two files never pin the same package twice and one install satisfies the
  `gate` job.
- `requirements-gnn.txt` — parser-side dependency for the `gnn` arm only.

## Validation coverage

Strict validation checks:

- source and export schema identifiers;
- source, export, and release-manifest JSON Schema validation;
- required release metadata and configured version;
- unique explicit IDs, labels, and aliases;
- allowed lists, tags, statuses, and relation types;
- required Core metadata;
- relation targets, duplicate relations, and self-relations;
- deterministic JSON, CSV, site, and GNN vocabulary bridge freshness;
- release paths, schema versions, counts, and SHA-256 hashes for current and archived artifacts.

The manifest validator also rejects duplicate release versions, non-numeric release
ordering, unsafe paths, duplicate artifacts, unknown artifact kinds, invalid dates,
and incomplete current-release metadata.

The quality report separately records historical missing tags, definitions, examples,
and connection text. Those values are visible data quality facts, not validation passes.

## Acceptance gates

`./run.sh all` is the local acceptance gate; the individual arms are listed
above. The public workflow uses the same arms on the selected `ubuntu-24.04`
runner. Local evidence does not establish hosted execution or acceptance.

The separate `gnn conformance (pinned)` CI job runs `./run.sh gnn`. Its bootstrap
uses the raw repository and revision from [`.github/gnn-pin.json`](../../.github/gnn-pin.json)
to install the exact commit and verifies the installation's recorded Git origin.
The installed `gnn.importers.read_pin` owns pin normalization in
`scripts/validate_gnn_conformance.py`, which checks the bundled vocabulary's
digest, audited URI values, and parsed term set against the reviewed input and
the generated bridge. The arm tests the bootstrap pair against `read_pin` and
calls the canonical checker:

```bash
python -m gnn.importers check --repo . --require-pointer \
    --workflow .github/workflows/ontology.yml --job gnn-conformance
```

The shared reader owns pin normalization and pin/pointer/specification validation;
the member retains its vocabulary checks and `gnn-terms --check`. The current
pin selects `v5.4.0` at `e2bba8ae2bb5c656558a59cfa5927229f3f4e436`.
The shared-reader cutover began with `v5.1.0`.
The pin, job key, and tested bootstrap exception are recorded in
[`.github/GNN.md`](../../.github/GNN.md).

`build`, `export-csv`, `site`, and `gnn-terms` write through temporary files
followed by atomic replacement. The `--check` forms are read-only and fail when a
generated artifact is missing or stale.

## Manuscript publication gate

The manuscript source under `docs/manuscript/` follows the template project conventions:
ordered sections, generated variables, labeled equations, a figure registry, a claim
ledger, and a validated bibliography. `scripts/manuscript.py` derives all reported
metrics from the ontology release, renders four formats with Pandoc and
`pandoc-crossref`, normalizes publication identifiers for reproducible bytes, and
records output hashes in `docs/manuscript/artifact-manifest.json`.
The `active-inference-ontology/manuscript/v2` manifest validates its complete
input/output closure, paths, hashes, byte counts, derived counts, and
figure-input digests. Each successful format render records
`output/<format>/active_inference_ontology.<format>.render.json` with input hashes,
invocation/environment, toolchain identity, and output hash/size.

Refreshing the manifest cannot create render provenance; absent or stale
render records fail. A partial render updates only its own format, preserving
other formats' original receipts, including stale records. Existing unbound
publications require an admitted `render --format all` in a separate disposable
copy. Never synthesize receipts from existing output hashes.
The complete render requires `requirements-manuscript.txt`, Pandoc,
`pandoc-crossref`, XeLaTeX, and qpdf.

### Figure byte checks and host portability

`generate --check` verifies figure **bytes** against the committed PNGs. Besides the
pinned toolchain (`matplotlib==3.11.2`), those bytes depend on matplotlib's rcParams,
which a host `matplotlibrc` (named by `MATPLOTLIBRC` or found in the user configuration
directory) can change without touching any repository input. Font hinting is the
measured case: `text.hinting` values `default`, `native`, `either`, and `no_autohint`
reproduce all six committed PNGs, while `no_hinting`, `none`, `auto`, and
`force_autohint` change all six. `figure_bytes` therefore renders inside matplotlib's
built-in defaults plus the explicit `FIGURE_RC` in `scripts/manuscript.py` (font family
and sizes, DPI, spines, and `text.hinting: default`), so no host configuration reaches
the figures. The regression suite renders every figure under conflicting rcParams and
requires identical bytes. The committed PNGs stay the published assets.

- On a host whose rasterization still differs (another platform or matplotlib build),
  set `MANUSCRIPT_PORTABLE_CHECK=1`
  (`MANUSCRIPT_PORTABLE_CHECK=1 ./run.sh full`). Only the raw PNG byte comparison is
  skipped; the registry input digests, generated-variable freshness, and manifest
  hashes stay enforced. The committed figure assets keep a structural check in the
  regression suite (valid PNG, expected canvas size).
- The `manuscript` arm is read-only: it checks generated freshness, existing
  hashes, and per-format render provenance without regenerating figures or
  refreshing the manifest first. `MANUSCRIPT_PORTABLE_CHECK=1` affects only
  cross-host PNG-byte comparison; it does not bypass input fingerprints,
  receipt/output binding, or other freshness checks. Use a separately admitted
  disposable copy for generation or rendering. Preserve pre-existing artifact
  edits and their custody; never use blanket checkout/reset/restore commands to
  clean publication outputs. Only the integration owner may publish reviewed
  generated changes.

See [`docs/manuscript/README.md`](../manuscript/README.md).

## Documentation gate

`./run.sh docs` runs [`../scripts/check_docs.py`](../../scripts/check_docs.py), which is the
repository's documentation check (there is no third-party documentation linter here). It
verifies three things:

- every relative link and image target in authored Markdown, including hidden
  documentation, resolves with exact lexical filename case; dependency trees are
  pruned rather than traversed;
- every in-repository fragment (`path#anchor`) matches a heading slug or an explicit
  `{#id}`/`<a id=…>` anchor in the target;
- [`documentation-index.md`](../documentation-index.md) lists every long-lived document under
  `docs/` (the ordered manuscript section set is indexed by its own hub page).

Inline code in a heading contributes its visible text to the heading slug.
Literal `{#id}` and HTML anchor examples inside inline code do not declare
fragment targets; fenced examples likewise remain outside the anchor inventory.

`Archived versions/` is immutable historical evidence and is excluded: its links cannot be
repaired without rewriting the archive. The same arm also runs
`scripts/report_gate.py --check`, which fails when [`_generated/gate.md`](../_generated/gate.md)
no longer matches the arm list, discovered test count, or source-term count.

## Private and manual checks

`.aii/` (the InstituteOS sidecar) is validated by the `aii_platform.aii_sidecar` validator,
which ships in a private kernel package and cannot be installed from public
infrastructure. It is therefore not part of the public workflow. Run it wherever that
environment and its credentials exist (maintainer host or a credentialed workflow):

```bash
python -m aii_platform.aii_sidecar.validate <repo>           # OK / problems
python -m aii_platform.aii_sidecar.validate <repo> --scan    # every sidecar under a tree
python -m aii_platform.aii_sidecar.run <repo> --list         # declared portable tasks
```

The public regression suite checks the `.aii/` schema marker, required sections,
artifact and documentation paths, and `owner/repo` relation targets using the
pinned public dependencies.
