# Contributing to the Active Inference Ontology

Thank you for contributing. The repository publishes a controlled vocabulary of
Active Inference and Free Energy Principle concepts as a reproducible data and
software artifact (see [`README.md`](README.md)).

## Where to start

- Read [`README.md`](README.md) for the repository surfaces and the CLI.
- Start with the [documentation hub](docs/README.md) or browse the
  [documentation index](docs/documentation-index.md).
- For curation topics, read [`docs/curation/workflow.md`](docs/curation/workflow.md)
  and [`docs/curation/governance.md`](docs/curation/governance.md) first.

## What is editable

- `ontology.source.json` is the only editable ontology surface. It is the
  canonical source for every generated artifact.
- `ontology.toml` configures paths, release metadata, and validation policy.
- Edit the guides under `docs/` and the [manuscript source sections](docs/manuscript/README.md#editable-source).
  Regenerate the [gate report](docs/_generated/README.md) with `./run.sh bench`.
- Python tooling lives under `scripts/` and regressions under `tests/`. Edit
  the [browser template](scripts/ontology_site.html) to change the generated site.

Regenerate `ontology.json`, `Ontology_v5_May_25_2023.csv`, `site/index.html`,
`GNN/act_inf_ontology_terms.json`, the current-release fields in
`releases.json`, and the manuscript outputs with their pipeline commands.

## Making a change

1. Open an issue for semantic or curation changes so the review roles in
   [`docs/curation/governance.md`](docs/curation/governance.md) can weigh in
   before a proposal becomes a diff.
2. Edit the source or docs directly for mechanical fixes (typos, broken
   links, stale prose, small refactors).
3. Run the acceptance gates below.
4. Open a pull request against `main` and summarize what changed and why.

## Curation rules

- Assign every term a stable opaque `id` (`term-...`) and preserve it when a
  label changes; put the former label in `aliases` for discovery.
- Only exact, word-boundary occurrences of canonical labels become `mentions`
  relations. Do not hand-add `mentions`; stronger relation types require
  explicit curator review and provenance.
- Retire terms with `deprecated`, `merged`, or `retired` status rather than
  deleting published records.
- Historical files under `Archived versions/` are immutable source evidence;
  never rewrite them. Add a new snapshot folder for new releases.

## Code and manuscript rules

- `scripts/ontology.py` and `scripts/manuscript.py` are Python 3.11+ with no
  runtime dependency beyond the pinned `requirements-ci.txt` and
  `requirements-manuscript.txt` files. Keep it that way.
- Follow `ruff.toml` (correctness rules only; line length is not enforced) and
  keep changes focused.
- The manuscript is generated from the ontology source and manifest. See
  [`docs/manuscript/README.md`](docs/manuscript/README.md) and
  [`docs/manuscript/SYNTAX.md`](docs/manuscript/SYNTAX.md) before touching
  manuscript sections. Never edit `docs/manuscript/output/` by hand.
- The repository intentionally has no root `TODO.md` (a regression test
  enforces this). Track scoped, deferred work in the hyphenated
  `TO-DO.md` worklog instead.

## Acceptance gates

[`run.sh`](run.sh) is the gate entry point. `./run.sh` with no arm runs
`fast`. From the repository root, create the local Python environment
and install the pinned dependencies:

```bash
python3 -m venv .venv
./run.sh deps
```

Run the gates that cover your changes. Hosted GitHub Actions is currently
unavailable for the organization, so the workflow does not run yet
(`pull_request` and `push` triggers are configured for when it resumes);
use a dedicated local checkout for the merge receipt:

1. Check that `git status --porcelain` is empty and save the full commit ID
   from `git rev-parse HEAD` before invoking `./run.sh all`.
2. Capture the command's exit status immediately. Recheck the full commit ID
   and clean status. Discard the run if either changed or could not be checked.
3. Record the saved ID, command, exit status and cleanliness checks in the
   pull request. Merge only if the exit status was zero and the candidate still
   matches that ID. If the candidate changes, rerun from step 1.

```bash
./run.sh fast          # inner loop: source, export, manifest, sidecar contracts
./run.sh all           # every arm the public workflow runs
./run.sh lint          # static analysis (policy in ruff.toml)
./run.sh ontology      # source, schema, export, CSV, site, GNN bridge checks
./run.sh full          # complete regression suite
./run.sh docs          # documentation links, anchors, index, generated gate numbers
./run.sh manuscript    # read-only manuscript freshness and render provenance
./run.sh gnn           # pinned GNN parser conformance (installs the pin; needs network)
```

`./run.sh manuscript` checks the stored publication artifacts and their render
receipts in place. The [manuscript guide](docs/manuscript/README.md) covers the
publication toolchain and figure verification. The
[native Template guide](docs/manuscript/TEMPLATE.md) covers running upstream
Stage 03 and its PDF validator.
Measured arm wall time and the test and term counts are recorded in the
[generated gate report](docs/_generated/gate.md).

## Release changes

Content releases and release metadata require the full release process in
[`docs/release/workflow.md`](docs/release/workflow.md): update
`ontology.toml`, regenerate artifacts, run `sync-manifest`, review the report
and diff, and confirm the archive and manifest state.

## License and attribution

The repository is licensed under CC BY 4.0 (see [`LICENSE`](LICENSE)). For
citation, use the Zenodo DOI in [`CITATION.cff`](CITATION.cff) together with
the content release, source filename, and repository commit or tag.
