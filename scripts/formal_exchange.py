"""Emit the finite, machine-readable examples for downstream formal work.

Run python3 -m scripts.formal_exchange. The ontology owns the vocabulary,
release evidence and examples. Consumers own theorem selection and review.
"""

import argparse
import re
import sys
from fractions import Fraction as Q
from pathlib import Path

from scripts import ontology
from scripts.functional_projection import _power, project_channel
from scripts.validate_gnn_conformance import VOCABULARY_PATH

SCHEMA = "active-inference-ontology/formal-exchange/v1"
TERM_IDS = (
    "term-ambiguity",
    "term-bayesian-inference",
    "term-bayesian-surprise",
    "term-conditional-probability",
    "term-entropy",
    "term-epistemic-value",
    "term-expected-free-energy",
    "term-generalized-free-energy",
    "term-kullback-leibler-divergence",
    "term-likelihood",
    "term-policy",
    "term-posterior",
    "term-preference",
    "term-prior",
    "term-recognition-density",
    "term-risk",
    "term-surprisal",
    "term-surprise",
    "term-variational-free-energy",
)
OWNERS = (
    "ontology.toml",
    "ontology.source.json",
    "ontology.json",
    "releases.json",
    ".github/gnn-pin.json",
    "GNN/declared-labels.json",
    "GNN/act_inf_ontology_terms.json",
    "schemas/gnn-terms-v1.json",
    "scripts/ontology.py",
    "scripts/validate_gnn_conformance.py",
    "scripts/free_energy_example.py",
    "scripts/functional_projection.py",
    "scripts/formal_exchange.py",
)


def _owners():
    return {name: ontology.sha256(ontology.ROOT / name) for name in OWNERS}


def _check_pin(pin, labels):
    if (
        pin.get("schema") != "gnn-importer-pin/v1"
        or pin.get("repository") != labels["repository"]
        or not isinstance(pin.get("tag"), str) or not pin["tag"].strip()
        or pin.get("tag") != labels.get("release")
        or labels.get("path") != f"src/gnn/{VOCABULARY_PATH}"
        or pin.get("revision") != labels["commit"]
        or not re.fullmatch("[a-f0-9]{40}", labels["commit"])
    ):
        raise ontology.OntologyError("GNN pin disagrees with reviewed vocabulary provenance")


def _vocabulary():
    config = ontology.load_config()
    source, paths, errors = ontology.load_and_validate(config, strict=True)
    if errors:
        raise ontology.OntologyError("\n".join(errors))
    for key in ("source", "export", "manifest", "gnn_declared_labels", "gnn_terms", "gnn_terms_schema"):
        if ontology.display_path(paths[key]) not in OWNERS:
            raise ontology.OntologyError(f"Unbound exchange input: {key}")
    pin = ontology.read_json(ontology.ROOT / ".github/gnn-pin.json")
    labels = ontology.load_gnn_declared_labels(paths["gnn_declared_labels"])["source"]
    _check_pin(pin, labels)
    bridge = ontology.read_json(paths["gnn_terms"])
    terms = {row["id"]: row for row in source["terms"]}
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
            "declared": {name: row["id"] for name, row in bridge["declared"].items()},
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
    return {"reports": rows, "mean_kl": _power(tuple(terms))}


def _case(inputs):
    result = project_channel(**inputs, exact=True)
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


def exchange():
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
    if owners != _owners():
        raise ontology.OntologyError("Exchange inputs changed while reading")
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="compare a downstream copy without writing")
    args = parser.parse_args(argv)
    try:
        text = ontology.canonical_json(exchange())
        if args.check is None:
            sys.stdout.buffer.write(text.encode("utf-8"))
        elif not ontology.artifact_matches(args.check, text):
            raise ontology.OntologyError(f"Missing or stale formal exchange: {args.check}")
    except (ontology.OntologyError, OSError, ValueError, ArithmeticError) as exc:
        parser.exit(1, f"formal-exchange: {exc}\n")


if __name__ == "__main__":
    main()
