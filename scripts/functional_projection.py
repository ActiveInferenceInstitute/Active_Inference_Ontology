"""Compare three finite costs before and after grouping hidden states.

Run python3 -m scripts.functional_projection. See
docs/integration/functional-projection.md for the assumptions and identities.
"""

import json
import math
from fractions import Fraction as Q

from scripts import free_energy_example as energy
from scripts.trace_approximation import grid
from scripts.trace_equivalence import Matrix, Row


def _law(values: Row, *, slice_mass: bool = False) -> Row:
    if not values or any(type(x) not in (int, Q) or x < 0 for x in values):
        raise ValueError("Expected finite nonnegative rational masses")
    mass = sum(values)
    if not (0 < mass <= 1 if slice_mass else mass == 1):
        raise ValueError("Invalid total mass")
    return tuple(map(Q, values))


def _log(x: Q) -> float:
    return math.log(x.numerator) - math.log(x.denominator)


def _scores(joint, recognition, prediction, channel, candidate, preference):
    vfe = energy.variational(recognition, joint)
    efe = energy.expected(prediction, channel, preference)
    gfe = energy.generalized(vfe, candidate, prediction, channel, preference)
    return {
        "joint": list(map(str, joint)),
        "recognition": list(map(str, recognition)),
        "prediction": list(map(str, prediction)),
        "channel": [list(map(str, row)) for row in channel],
        "candidate": list(map(str, candidate)),
        "nats": {"VFE": vfe, "EFE": efe, "GFE": gfe},
    }


def project(
    *,
    joint: Row,
    recognition: Row,
    prediction: Row,
    channel: Matrix,
    candidate: Row,
    preference: Row,
    cells: tuple[int, ...],
) -> dict:
    """Evaluate both models and independently reconstruct each signed change.

    The candidate is a law on coarse cells. On each cell lift it using the
    predicted conditional state law. Channel rows describe future outcomes.
    """
    j = _law(joint, slice_mass=True)
    q, r, v, c = map(_law, (recognition, prediction, candidate, preference))
    a = tuple(map(_law, channel))
    if not (len(j) == len(q) == len(r) == len(a) == len(cells)):
        raise ValueError("Supply one row and one cell per state")
    if any(len(row) != len(c) for row in a):
        raise ValueError("Match the channel and preference alphabets")
    if any(type(z) is not int for z in cells) or set(cells) != set(range(len(v))):
        raise ValueError("Use every candidate index as a cell")
    if not all(r) or not all(c) or any(qi and not ji for qi, ji in zip(q, j)):
        raise ValueError("Positive prediction, preference and observed support required")

    groups = [[i for i, label in enumerate(cells) if label == z] for z in range(len(v))]

    def group(row):
        return tuple(sum(row[i] for i in g) for g in groups)

    coarse_j, coarse_q, coarse_r = map(group, (j, q, r))
    pooled = tuple(
        tuple(sum(r[i] * a[i][y] for i in g) / coarse_r[z] for y in range(len(c)))
        for z, g in enumerate(groups)
    )
    u = tuple(v[z] * r[i] / coarse_r[z] for i, z in enumerate(cells))
    fine = _scores(j, q, r, a, u, c)
    coarse = _scores(coarse_j, coarse_q, coarse_r, pooled, v, c)
    observed = math.fsum(
        q[i] * _log(q[i] * coarse_j[z] / (j[i] * coarse_q[z])) for i, z in enumerate(cells) if q[i]
    )

    def lost(law):
        return math.fsum(
            law[i] * p * _log(p / pooled[z][y])
            for i, z in enumerate(cells)
            for y, p in enumerate(a[i])
            if p
        )

    predictive = lost(r)
    inferred = lost(u)
    changes = {"VFE": -observed, "EFE": predictive, "GFE": inferred - observed}
    for key, gap in changes.items():
        measured = coarse["nats"][key] - fine["nats"][key]
        if not math.isfinite(measured) or not math.isclose(measured, gap, abs_tol=1e-12):
            raise ArithmeticError(f"{key} failed the independent projection identity")
    return {
        "cells": list(cells),
        "preference": list(map(str, c)),
        "fine": fine,
        "coarse": coarse,
        "within_cell_nats": {
            "observed_kl": observed,
            "predictive_information": predictive,
            "candidate_information": inferred,
        },
        "coarse_minus_fine": changes,
    }


def report() -> dict:
    """Condition on an initial success and use a fresh independent future draw."""
    declared = energy.report()
    model = grid(4)
    r = model.start
    channel = tuple(
        tuple(sum(model.kernels["hold", y][i]) for y in ("0", "1")) for i in range(len(r))
    )
    joint = tuple(s * row[1] for s, row in zip(r, channel))
    common = dict(
        joint=joint,
        prediction=r,
        channel=channel,
        cells=(0, 0, 1, 1),
        candidate=(Q(1, 4), Q(3, 4)),
        preference=(Q(1, 2), Q(1, 2)),
    )
    return {
        "schema": "active-inference-ontology/functional-projection/v1",
        "gnn_revision": declared["gnn_revision"],
        "objectives": {
            key: {"term_id": record["term_id"], "pinned_label": record["pinned_label"]}
            for key, record in declared["functionals"].items()
        },
        "convention": {
            "cost": "minimize",
            "units": "nats",
            "policy_mass": "1",
            "future_steps": 1,
            "observed": "success",
            "future": "independent draw, hold",
            "channel_axes": ["state", "report"],
            "reports": ["failure", "success"],
            "EFE": "predicted outcome risk plus expected conditional entropy",
            "GFE": "VFE plus future state KL plus candidate risk and ambiguity",
            "VFE": "recognition log ratio against observed joint slice",
        },
        "posterior": project(recognition=tuple(x / sum(joint) for x in joint), **common),
        "uniform": project(recognition=r, **common),
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
