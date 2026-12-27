#!/usr/bin/env python3
"""Validate the ontology vocabulary bridge against the pinned GNN release.

The repository already treats ``GNN/declared-labels.json`` as reviewed input and
``GNN/act_inf_ontology_terms.json`` as its generated bridge. This check closes
the other half of that contract: it can install the GNN revision named by
``.github/gnn-pin.json`` and checks its recorded installation origin, vocabulary
digest, audited URI values, and parsed term set against the reviewed input.

Pin normalization belongs to ``gnn.importers.read_pin``; the gate separately
calls ``python -m gnn.importers check`` for pin, pointer, and specification
validation. The bootstrap reads the raw repository/revision pair for the
installer and its provenance check.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from importlib import metadata, resources
from importlib.util import find_spec
from pathlib import Path
from typing import Any

if __package__:
    from .ontology import GNN_TERMS_SCHEMA, OntologyError, load_gnn_declared_labels, read_json
else:
    from ontology import GNN_TERMS_SCHEMA, OntologyError, load_gnn_declared_labels, read_json

ROOT = Path(__file__).resolve().parent.parent
PIN_PATH = ROOT / ".github" / "gnn-pin.json"
DECLARED_PATH = ROOT / "GNN" / "declared-labels.json"
BRIDGE_PATH = ROOT / "GNN" / "act_inf_ontology_terms.json"
GNN_DISTRIBUTION = "generalized-notation-notation"
VOCABULARY_PATH = "ontology/act_inf_ontology_terms.json"


class ConformanceError(SystemExit):
    """Raised when the pinned parser and the ontology bridge disagree."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return read_json(path)
    except (OntologyError, OSError) as exc:
        raise ConformanceError(str(exc)) from exc


def _pip_bootstrap_diagnostic(returncode: int, stdout: str, stderr: str) -> str:
    """Classify pip failures without disclosing subprocess output."""
    outputs = (stdout.lower(), stderr.lower())
    # A Python incompatibility can itself cause the build dependency phase to fail.
    if any("requires a different python" in output for output in outputs):
        detail = "unsupported Python version; use an interpreter supported by the pinned parser and its build dependencies"
    elif any(
        marker in output
        for output in outputs
        for marker in (
            "installing build dependencies: finished with status 'error'",
            "pip subprocess to install build dependencies",
            "failed to install build dependencies",
            "when installing build dependencies",
        )
    ):
        detail = "could not install build dependencies; check their availability to pip"
    elif any(
        "clone succeeded, but checkout failed" in output
        or ("fatal: could not fetch " in output and " from promisor remote" in output)
        or re.search(r"(?m)^[ \t]*× git clone [^\r\n]+ did not run successfully\.[ \t]*\r?$", output)
        for output in outputs
    ):
        detail = "could not fetch or check out the Git source; check access to the pinned repository and revision"
    else:
        detail = "unclassified pip failure; check the pip environment and package index configuration"
    return f"installing the pinned GNN parser failed: pip exited with code {returncode}; {detail}"


def install_pin(repository: str, revision: str) -> None:
    """Install the pinned parser revision into the active interpreter."""

    specification = (
        f"{GNN_DISTRIBUTION} @ git+https://github.com/{repository}.git@{revision}"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-deps",
            "--force-reinstall",
            specification,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise ConformanceError(
            _pip_bootstrap_diagnostic(result.returncode, result.stdout, result.stderr)
        )


def bootstrap_pin(path: Path) -> tuple[str, str]:
    """Extract only the raw install pair before the pinned reader exists."""
    document = _read_json(path)
    repository = document.get("repository")
    revision = document.get("revision")
    if not isinstance(repository, str) or not isinstance(revision, str):
        raise ConformanceError(f"{path} must record repository and revision strings")
    return repository, revision


def verify_installed_revision(repository: str, revision: str) -> None:
    """Check the distribution's pip-recorded Git origin and resolved commit."""
    try:
        distribution = metadata.distribution(GNN_DISTRIBUTION)
        raw_origin = distribution.read_text("direct_url.json")
        origin = json.loads(raw_origin) if raw_origin is not None else None
    except (metadata.PackageNotFoundError, OSError, ValueError) as exc:
        raise ConformanceError(f"cannot read installed GNN provenance: {exc}. Run ./run.sh gnn.") from exc

    if isinstance(origin, dict):
        url = origin.get("url")
        vcs = origin.get("vcs_info")
        expected_url = f"https://github.com/{repository}".casefold()
        if (
            isinstance(url, str)
            and url.casefold().rstrip("/").removesuffix(".git") == expected_url
            and isinstance(vcs, dict)
            and vcs.get("vcs") == "git"
            and vcs.get("commit_id") == revision
        ):
            module = find_spec("gnn")
            package_path = Path(distribution.locate_file("gnn/__init__.py"))
            if module and module.origin and Path(module.origin).resolve() == package_path.resolve():
                return
            raise ConformanceError(
                "Python would import GNN from outside the pinned installation. Run ./run.sh gnn in a clean environment."
            )
    raise ConformanceError(
        "installed GNN origin does not match the pinned repository and revision. Run ./run.sh gnn."
    )


def verify_reviewed_uris(vocabulary: Any, labels: list[dict[str, Any]]) -> None:
    if not isinstance(vocabulary, dict):
        raise ConformanceError("pinned GNN vocabulary must be a JSON object")
    for entry in labels:
        label = entry["label"]
        actual = vocabulary.get(label)
        if not isinstance(actual, dict) or actual.get("uri") != entry.get("declaredUri"):
            raise ConformanceError(f"declaredUri for {label!r} does not match the pinned GNN vocabulary")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--install",
        action="store_true",
        help="install the parser revision pinned in .github/gnn-pin.json before verifying",
    )
    args = parser.parse_args(argv)
    install_pair = bootstrap_pin(PIN_PATH)
    if args.install:
        install_pin(*install_pair)
    verify_installed_revision(*install_pair)

    from gnn.importers import PinError, read_pin

    try:
        pin = read_pin(PIN_PATH)
        declared = load_gnn_declared_labels(DECLARED_PATH)
    except (OntologyError, OSError, PinError) as exc:
        raise ConformanceError(str(exc)) from exc
    bridge = _read_json(BRIDGE_PATH)

    repository = pin.repository
    revision = pin.commit
    tag = pin.tag
    if not tag:
        raise ConformanceError("GNN pin must record a release tag")

    source = declared["source"]
    if source.get("repository") != repository:
        raise ConformanceError("declared-labels repository does not match the GNN pin")
    if source.get("commit") != revision:
        raise ConformanceError("declared-labels commit does not match the GNN pin")
    if source.get("release") != tag:
        raise ConformanceError("declared-labels release does not match the GNN pin")
    if source["path"] != f"src/gnn/{VOCABULARY_PATH}":
        raise ConformanceError("declared-labels path does not identify the bundled GNN vocabulary")

    labels = declared["labels"]
    expected_labels = {entry["label"] for entry in labels}

    import gnn
    from gnn.ontology.processor import load_defined_ontology_terms

    expected_version = tag.removeprefix("v")
    if gnn.__version__ != expected_version:
        raise ConformanceError(
            f"installed GNN version {gnn.__version__!r} does not match {tag!r}"
        )

    vocabulary = resources.files("gnn").joinpath(VOCABULARY_PATH)
    try:
        with resources.as_file(vocabulary) as path:
            vocabulary_bytes = path.read_bytes()
            actual_digest = hashlib.sha256(vocabulary_bytes).hexdigest()
            if actual_digest != source["sha256"]:
                raise ConformanceError(
                    "pinned GNN vocabulary digest does not match declared-labels provenance"
                )
            raw_vocabulary = json.loads(vocabulary_bytes)
            actual_labels = set(load_defined_ontology_terms(path))
    except (OSError, ValueError) as exc:
        raise ConformanceError(f"cannot read the installed GNN vocabulary: {exc}") from exc
    if actual_labels != expected_labels:
        missing = sorted(expected_labels - actual_labels)
        extra = sorted(actual_labels - expected_labels)
        raise ConformanceError(
            f"GNN vocabulary mismatch; missing={missing!r} extra={extra!r}"
        )
    verify_reviewed_uris(raw_vocabulary, labels)

    if bridge.get("schema") != GNN_TERMS_SCHEMA:
        raise ConformanceError(f"bridge schema must be {GNN_TERMS_SCHEMA}")
    declared_bridge = bridge.get("declared")
    if not isinstance(declared_bridge, dict):
        raise ConformanceError("bridge is missing the declared mapping")
    if set(declared_bridge) != expected_labels:
        raise ConformanceError("bridge declared labels do not match the GNN pin")

    resolved = 0
    for label in sorted(expected_labels):
        entry = declared_bridge[label]
        if not isinstance(entry, dict):
            raise ConformanceError(f"bridge entry for {label!r} is not an object")
        status = entry.get("status")
        identifier = entry.get("id")
        if status == "resolved":
            if not isinstance(identifier, str) or not identifier.startswith("term-"):
                raise ConformanceError(
                    f"resolved bridge label {label!r} lacks a term identifier"
                )
            resolved += 1
        elif status == "unresolved":
            if identifier is not None:
                raise ConformanceError(
                    f"unresolved bridge label {label!r} carries an identifier"
                )
        else:
            raise ConformanceError(
                f"bridge label {label!r} has unknown status {status!r}"
            )

    print(
        json.dumps(
            {
                "gnn-version": gnn.__version__,
                "pin-revision": revision,
                "vocabulary-sha256": actual_digest,
                "declared-labels": len(expected_labels),
                "resolved": resolved,
                "unresolved": len(expected_labels) - resolved,
                "bridge": "verified",
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
