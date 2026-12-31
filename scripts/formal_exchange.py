"""Emit the finite, machine-readable examples for downstream formal work.

Run python3 -m scripts.formal_exchange. The ontology owns the vocabulary,
release evidence and examples. Consumers own theorem selection and review.
"""

import argparse
import re
import sys
from fractions import Fraction as Q
from pathlib import Path

from scripts import functional_projection, ontology, validate_gnn_conformance

SCHEMA = "active-inference-ontology/formal-exchange/v1"
TERM_IDS = (
    "term-action-planning",
    "term-ambiguity",
    "term-bayesian-inference",
    "term-bayesian-surprise",
    "term-belief-updating",
    "term-conditional-probability",
    "term-entropy",
    "term-epistemic-value",
    "term-expected-free-energy",
    "term-free-energy",
    "term-generalized-free-energy",
    "term-kullback-leibler-divergence",
    "term-likelihood",
    "term-outcome",
    "term-policy",
    "term-policy-posterior",
    "term-policy-prior",
    "term-policy-selection",
    "term-posterior",
    "term-prediction",
    "term-preference",
    "term-prior",
    "term-recognition-density",
    "term-risk",
    "term-surprisal",
    "term-surprise",
    "term-variational-free-energy",
)
INPUTS = {
    "source": "ontology.source.json",
    "export": "ontology.json",
    "manifest": "releases.json",
    "gnn_declared_labels": "GNN/declared-labels.json",
    "gnn_terms": "GNN/act_inf_ontology_terms.json",
    "gnn_terms_schema": "schemas/gnn-terms-v1.json",
}
# Strict release validation also reads these files. Keep the v1 owner set fixed.
VALIDATION_PATHS = {
    "csv_export": "Ontology_v5_May_25_2023.csv",
    "site": "site/index.html",
    "source_schema": "schemas/source-v2.json",
    "export_schema": "schemas/export-v2.json",
    "manifest_schema": "schemas/manifest-v2.json",
}
PRODUCERS = {
    "scripts/ontology.py": ontology.__file__,
    "scripts/validate_gnn_conformance.py": validate_gnn_conformance.__file__,
    "scripts/free_energy_example.py": functional_projection.energy.__file__,
    "scripts/functional_projection.py": functional_projection.__file__,
    "scripts/formal_exchange.py": __file__,
}
OWNERS = ("ontology.toml", ".github/gnn-pin.json", *INPUTS.values(), *PRODUCERS)

# Keep the source digests seen when this module loaded, including dependencies.
_IMPORTED_SHA256 = {name: ontology.sha256(Path(path)) for name, path in PRODUCERS.items()}


def _owners():
    owners = {name: ontology.sha256(ontology.ROOT / name) for name in OWNERS}
    for name, path in PRODUCERS.items():
        origin = ontology.resolve_path(Path(path))
        if origin != ontology.ROOT / name or owners[name] != _IMPORTED_SHA256[name]:
            raise ontology.OntologyError(f"Producer origin or bytes changed since import: {name}. Restart Python.")
    return owners


def _input_versions():
    """Look for replacements or restored edits between the two digest passes."""
    versions = {}
    for name in (*OWNERS, *VALIDATION_PATHS.values(), "scripts/ontology_site.html"):
        path = ontology.ROOT / name
        if ontology.resolve_path(path) != path or not path.is_file():
            raise ontology.OntologyError(f"Expected a regular repository file: {name}")
        info = path.stat()
        versions[name] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return versions


def _check_paths(config, paths):
    for key, expected in (INPUTS | VALIDATION_PATHS).items():
        path = paths.get(key)
        if (
            config["paths"].get(key) != expected
            or path is None
            or not path.is_relative_to(ontology.ROOT)
            or path.relative_to(ontology.ROOT).as_posix() != expected
        ):
            raise ontology.OntologyError(f"Unbound exchange input: {key} must be {expected}")


def _check_pin(pin, labels):
    if (
        pin.get("schema") != "gnn-importer-pin/v1"
        or pin.get("repository") != labels["repository"]
        or not isinstance(pin.get("tag"), str) or not pin["tag"].strip()
        or pin.get("tag") != labels.get("release")
        or labels.get("path") != f"src/gnn/{validate_gnn_conformance.VOCABULARY_PATH}"
        or pin.get("revision") != labels["commit"]
        or not re.fullmatch("[a-f0-9]{40}", labels["commit"])
    ):
        raise ontology.OntologyError("GNN pin disagrees with reviewed vocabulary provenance")


def _declared(terms, reviewed, bridge):
    """Verify every label against the full release before selecting the v1 terms."""
    expected = ontology.gnn_declared_resolutions(list(terms.values()), reviewed)
    if bridge.get("declared") != expected:
        raise ontology.OntologyError("GNN bridge disagrees with reviewed label resolutions")
    records = bridge.get("terms")
    if not isinstance(records, dict):
        raise ontology.OntologyError("GNN bridge is missing its term records")
    declared = {}
    for label, resolution in expected.items():
        term_id = resolution["id"]
        if term_id is not None:
            term = terms.get(term_id)
            if not term or term["status"] != "published":
                raise ontology.OntologyError(f"GNN label {label!r} requires a published term: {term_id}")
            if records.get(term["term"]) != ontology.gnn_term_record(term):
                raise ontology.OntologyError(f"GNN bridge target disagrees with the release: {label!r}")
        declared[label] = term_id
    return declared


def _vocabulary():
    config = ontology.load_config()
    _check_paths(config, ontology.configured_paths(config))
    source, paths, errors = ontology.load_and_validate(config, strict=True)
    if errors:
        raise ontology.OntologyError("\n".join(errors))
    _check_paths(config, paths)
    pin = ontology.read_json(ontology.ROOT / ".github/gnn-pin.json")
    reviewed = ontology.load_gnn_declared_labels(paths["gnn_declared_labels"])
    labels = reviewed["source"]
    _check_pin(pin, labels)
    bridge = ontology.read_json(paths["gnn_terms"])
    terms = {row["id"]: row for row in source["terms"]}
    declared = _declared(terms, reviewed, bridge)
    selected = {}
    for term_id in TERM_IDS:
        row = terms.get(term_id)
        if not row or row["status"] != "published":
            raise ontology.OntologyError(f"Missing published term: {term_id}")
        selected[term_id] = {k: row[k] for k in ("term", "status", "aliases", "definitions")}
    return {
        "release": source["release"],
        "terms": selected,
        "gnn": {
            "revision": labels["commit"],
            "vocabulary_sha256": labels["sha256"],
            "declared": declared,
        },
    }


def examples():
    """Small models with distinct observed and prospective experiments."""
    half, third, quarter = Q(1, 2), Q(1, 3), Q(1, 4)
    fair = (half, half)
    partition = dict(
        joint=(Q(1, 8), Q(1, 8), quarter),
        recognition=(quarter, quarter, half),
        prediction=(quarter, quarter, half),
        channel=((1, 0), (0, 1), fair),
        candidate=(quarter, 1 - quarter),
        preference=(third, 1 - third),
        grouping=((1, 0), (1, 0), (0, 1)),
    )
    bit = dict(
        joint=(quarter, quarter),
        recognition=fair,
        prediction=fair,
        channel=((1, 0), (0, 1)),
        candidate=(1, 0),
        preference=fair,
        grouping=(fair, fair),
    )
    return {
        "partition-posterior": partition,
        "partition-mismatch": {**partition, "recognition": (1, 0, 0)},
        "partition-predictive": {**partition, "candidate": fair},
        "overlap-blind": {**bit, "channel": (fair, fair)},
        "overlap-revealing": bit,
        "revealing-optimum": {
            **bit,
            "grouping": ((1, 0), (0, 1)),
            "preference": (Q(1, 5), Q(4, 5)),
            "candidate": (third, 1 - third),
        },
        "overlap-asymmetric": {
            **partition,
            "recognition": (half, 0, half),
            "grouping": ((1, 0), fair, (0, 1)),
            "channel": ((half, half, 0), (0, 1, 0), (0, third, 1 - third)),
            "preference": (half, third, Q(1, 6)),
        },
        "null-cell": {
            **bit,
            "joint": (0, third),
            "recognition": (0, 1),
            "prediction": (1, 0),
            "grouping": ((1, 0), (0, 1)),
        },
    }


def _posterior_gain(prior, channel):
    """Average posterior-to-prior KL. An impossible report has no update."""
    rows, terms = [], []
    for column in zip(*channel, strict=True):
        joint = tuple(Q(p) * x for p, x in zip(prior, column, strict=True))
        mass = sum(joint)
        row = tuple(x / mass for x in joint) if mass else None
        rows.append({"mass": str(mass), "posterior": list(map(str, row)) if row else None})
        if row:
            terms.extend(
                (mass * q, q / p) for p, q in zip(prior, row, strict=True) if q
            )
    return {"reports": rows, "mean_kl": functional_projection._power(tuple(terms))}


def _case(inputs):
    result = functional_projection.project_channel(**inputs, exact=True)
    # Never move floating values across the interface.
    return {
        "inputs": {
            "joint": result["fine"]["joint"],
            "recognition": result["fine"]["recognition"],
            "prediction": result["fine"]["prediction"],
            "channel": result["fine"]["channel"],
            "candidate": result["coarse"]["candidate"],
            "preference": result["preference"],
            "grouping": result["grouping"],
        },
        "posterior_gain": _posterior_gain(inputs["prediction"], inputs["channel"]),
        "costs": result["exact"],
    }


def _generate(*, as_text):
    versions = _input_versions()
    owners = _owners()
    document = {
        "schema": SCHEMA,
        "owners_sha256": owners,
        **_vocabulary(),
        "convention": {
            "cost": "minimize",
            "units": "nats",
            "difference": "coarse-minus-fine",
            "future_steps": 1,
            "policy_mass": "1",
            "channel_axes": ["state", "report"],
            "grouping_axes": ["state", "cell"],
            "lift": "predictive-bayes-reverse",
            "certificate": "log(ratio)/denominator",
        },
        "examples": {key: _case(value) for key, value in examples().items()},
    }
    result = ontology.canonical_json(document) if as_text else document
    if owners != _owners() or versions != _input_versions():
        raise ontology.OntologyError("Exchange inputs changed while reading")
    return result


def exchange():
    return _generate(as_text=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="compare a downstream copy without writing")
    args = parser.parse_args(argv)
    try:
        text = _generate(as_text=True)
        if args.check is None:
            sys.stdout.buffer.write(text.encode("utf-8"))
        elif not ontology.artifact_matches(args.check, text):
            raise ontology.OntologyError(f"Missing or stale formal exchange: {args.check}")
    except (ontology.OntologyError, OSError, ValueError, ArithmeticError) as exc:
        parser.exit(1, f"formal-exchange: {exc}\n")


if __name__ == "__main__":
    main()
