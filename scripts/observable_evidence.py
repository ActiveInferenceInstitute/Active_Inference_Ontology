"""Independently check the delayed-retry GNN study using published bindings."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction as Q
from itertools import product
from math import comb
from pathlib import Path

from scripts.trace_equivalence import Model, _bindings, compare, verify

REPORTS = ("blank", "zero", "one")
POLICIES = ("candidate", "comparator")
D = (Q(1), Q(0))
A = ((Q(3, 4), Q(3, 4)), (Q(1, 4), Q(0)), (Q(0), Q(1, 4)))
B = ((Q(4, 5), Q(1, 2)), (Q(1, 5), Q(1, 2)))


def queue(h):
    """Read the old command. Only replace draws a new command from policy h."""
    kernels = {}
    for action, y in product(("replace", "hold"), range(3)):
        kernels[action, REPORTS[y]] = tuple(
            tuple(A[y][i] * (B[j][h] if action == "replace" else int(i == j)) for j in range(2))
            for i in range(2)
        )
    return Model(D, kernels)


def trace(model, events):
    row = model.start
    for event in events:
        row = tuple(
            sum(x * p for x, p in zip(row, col, strict=True))
            for col in zip(*model.kernels[event], strict=True)
        )
    return sum(row)


def reveal(model, word, operation):
    # The first replacement is made after a policy-independent report.
    return sum(
        trace(model, (("replace", y),) + tuple((operation, z) for z in word)) for y in REPORTS
    )


def count_pairs(n):
    """Group independent words by counts, retaining both masses with multiplicity."""
    for zero in range(n + 1):
        for one in range(n - zero + 1):
            blank = n - zero - one
            weight = Q(comb(n, zero) * comb(n - zero, one) * 30**blank, 40**n)
            yield weight * 8**zero * 2**one, weight * 5 ** (zero + one)


def decision(pairs):
    """Solve the finite size-constrained decision using upper tails of both laws."""
    masses = defaultdict(Q)
    for a, b in pairs:
        if b:
            masses[a / b] += b
        elif a:
            raise ValueError("Unexpected singular observation")
    if sum(masses.values()) != 1 or sum(s * x for s, x in masses.items()) != 1:
        raise ValueError("Invalid pair of observation laws")
    size = Q(1, 10)
    remaining = size
    hit = Q(0)
    for score in sorted(masses, reverse=True):
        if remaining <= masses[score]:
            return {
                "cutoff": score,
                "tie_probability": remaining / masses[score],
                "power": hit + remaining * score,
                "false_positive": size,
            }
        remaining -= masses[score]
        hit += score * masses[score]
    raise ValueError("No threshold")


def records(model):
    """Enumerate schedules first. Removing a flag coarsens a record before testing."""
    seen = defaultdict(Q)
    hidden = defaultdict(Q)
    held = {}
    for word in product(REPORTS, repeat=4):
        held[word] = reveal(model, word, "hold")
        for mask in product((False, True), repeat=3):
            if any(not new and x != y for x, y, new in zip(word[:-1], word[1:], mask, strict=True)):
                continue
            fresh = tuple(y for y, new in zip(word, (True,) + mask, strict=True) if new)
            mass = reveal(model, fresh, "replace") / 8
            seen[word, mask] += mass
            hidden[word] += mass
    return {"held": held, "hidden": hidden, "marked": seen}


def expected():
    left, right = map(queue, range(2))
    first = tuple(trace(left, (("replace", y),)) for y in REPORTS)
    fresh = [[reveal(model, (y,), "replace") for y in REPORTS] for model in (left, right)]
    sizes = (1, 4, 48, 63, 64)
    blocks = {str(n): decision(count_pairs(n)) for n in sizes}
    p, q = fresh
    rule = blocks["64"]
    replay = {}
    for label, dist in (("power", p), ("false_positive", q)):
        total = Q(0)
        for a, b, m in zip(p, q, dist, strict=True):
            ratio = (a / b) ** 64
            total += m * (
                rule["tie_probability"] if ratio == rule["cutoff"] else int(ratio > rule["cutoff"])
            )
        replay[label] = total
    a, b = map(records, (left, right))
    four = {k: decision((a[k][w], b[k][w]) for w in a[k]) for k in a}
    data = {
        "schema": "observable-evidence/v1",
        "reports": REPORTS,
        "policies": POLICIES,
        "D": D,
        "A": A,
        "B": B,
        "first": first,
        "fresh": fresh,
        "blocks": blocks,
        "replayed64": replay,
        "four": four,
    }
    return json.loads(json.dumps(data, default=str))


def unique(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError("Duplicate field in study")
    return data


def report(path=None):
    revision, terms = _bindings()
    roles = {
        "HiddenState": "pending command",
        "Observation": "delayed report",
        "Prior": "D",
        "LikelihoodMapping": "A",
        "Policy": "column of B",
        "TransitionMatrix": "hold identity or replace with identical rows from B",
    }
    left, right = map(queue, range(2))
    proof = compare(left, right)
    if proof.equivalent or not verify(left, right, proof) or len(proof.witness) != 2:
        raise ValueError("Unverified separating word")
    study = expected()
    if path is not None:
        observed = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if observed != study:
            raise ValueError("Study differs from independent rational reconstruction")
    return {
        "gnn_revision": revision,
        "roles": {terms[k]: v for k, v in roles.items()},
        "witness": proof.witness,
        "masses": proof.masses,
        "external_study_checked": path is not None,
        "study": study,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", nargs="?", type=Path)
    print(json.dumps(report(cli.parse_args().study), default=str, sort_keys=True, indent=2))
