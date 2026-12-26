# Agent guide — Active Inference Ontology

Orientation for AI agents and automation working in this repository.

## Ground truth

- `ontology.source.json` (schema `active-inference-ontology/source/v2`) is the
  only editable ontology surface; `ontology.toml` configures paths, release
  metadata, and validation policy.
- `ontology.json`, `Ontology_v5_May_25_2023.csv`, `site/index.html`,
  `releases.json`, `GNN/act_inf_ontology_terms.json`, and everything under
  `docs/manuscript/output/` are generated. Regenerate them with the CLI;
  never edit them by hand. `GNN/declared-labels.json` is reviewed input, not
  generated.
- `Archived versions/` is immutable historical evidence — never rewrite it.
- Every claim about counts, edges, tags, or hashes should be verified by
  running the CLI (or reading the manifest), not copied from prose.

## Review a proposed mapping

1. Match a stable ID in the source to its exported record. Read the definition
   and aliases before treating two spellings as the same concept.
2. Compare the reviewed label list with the generated bridge. Distinguish an
   absent label, an unresolved entry and a resolved ID. Do not manufacture a
   match by editing generated output.
3. Run the strict source and bridge checks below. If a downstream consumer
   pins an earlier export, report the exact revision and digest it uses.
   Changing a term here cannot update a consumer's pinned copy.

## Reading order

1. `README.md` — surfaces, CLI, source model.
2. `docs/README.md` routes readers by task. `docs/documentation-index.md` lists the
   guides by topic.
3. `.aii/README.md` and `.aii/AGENTS.md` — InstituteOS sidecar metadata.
4. `docs/manuscript/README.md` and `docs/manuscript/SYNTAX.md` cover manuscript
   conventions. `docs/manuscript/TEMPLATE.md` runs the pinned upstream renderer.

## Commands (from the repository root)

`run.sh` is the only definition of the gate commands; the public workflow calls the
same arms. Hosted GitHub Actions is currently unavailable for the organization, so
`./run.sh all` on a local checkout is the required acceptance evidence; record its
outcome on the pull request.

```bash
./run.sh             # default: the fast inner-loop selection
./run.sh deps        # install pinned dependencies
./run.sh all         # every arm the public workflow runs
./run.sh docs        # documentation links, anchors, index, generated numbers
```

For a single CLI invocation:

```bash
python3 scripts/ontology.py validate --strict   # full source/artifact gate
python3 scripts/ontology.py report              # quality + integrity report
python3 scripts/ontology.py gnn-terms --check   # GNN vocabulary bridge freshness
python3 -m scripts.preview_gnn_alias term-likelihood "Likelihood-Matrix"  # collision preview
python3 scripts/ontology.py diff OLD.json NEW.json
python3 scripts/manuscript.py validate --strict
python3 -m unittest discover -s tests -v   # regression suite
```

The full acceptance gate is documented in `CONTRIBUTING.md` and
`docs/development/build-and-validation.md`; measured arm wall time is generated into
`docs/_generated/gate.md` by its owning producer. The `manuscript` arm is read-only:
it checks existing generated freshness and per-format render provenance.
On hosts whose rasterization differs, `MANUSCRIPT_PORTABLE_CHECK=1` skips
fresh render comparisons for generated figures and cover assets. The check
still verifies their recorded hashes and render provenance. Render in an
admitted disposable copy, preserve pre-existing artifact edits, and leave
publication to the integration owner. The hosted workflow selects
`ubuntu-24.04`.

## Merge gate

In a dedicated checkout, confirm `git status --porcelain` is empty and save
the full `git rev-parse HEAD` **before** running `./run.sh all`. Capture the
exit status, then confirm HEAD is unchanged and the checkout is still clean.
Record the saved ID, command, exit status and both checks on the pull request.
Merge only a matching candidate with a clean, zero-exit receipt. Rerun the
gate if the revision or checkout changed. The workflow in
[`.github/workflows/ontology.yml`](.github/workflows/ontology.yml) is configured
for `pull_request` and `push` to `main` and becomes the hosted gate once the
organization's Actions availability is restored. The manuscript arm enforces the
portable check (`MANUSCRIPT_PORTABLE_CHECK=1` off the reference toolchain) while
still verifying stored asset hashes and render provenance.

## Conventions

- Conventional commits (`docs:`, `fix:`, `chore:`, `feat:`); multiple
  logical commits preferred over one large commit.
- The scoped worklog is `TO-DO.md` (hyphenated). A root `TODO.md` must not
  exist — a regression test enforces that.
- All prose must stay public-safe: no local paths, personal tooling,
  credentials, or internal workflow details.
- Do not commit generated artifacts as a side effect of unrelated changes;
  regenerate and commit them only when their inputs changed.
