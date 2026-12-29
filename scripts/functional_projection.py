"""Compare three finite costs before and after grouping hidden states.

Run python3 -m scripts.functional_projection. See
docs/integration/functional-projection.md for the assumptions and identities.
"""

import json
import math
from decimal import Context, Decimal, localcontext
from fractions import Fraction as Q
from sys import float_info

from scripts import free_energy_example as energy

Row = tuple[Q | int, ...]
Matrix = tuple[Row, ...]


def _law(values: Row, *, slice_mass: bool = False) -> Row:
    if not values or any(type(x) not in (int, Q) or x < 0 for x in values):
        raise ValueError("Expected finite nonnegative rational masses")
    mass = sum(values)
    if not (0 < mass <= 1 if slice_mass else mass == 1):
        raise ValueError("Invalid total mass")
    return tuple(map(Q, values))


def _log(x: Q) -> float:
    """Take one logarithm after forming a ratio in the normal float range."""
    if abs(x - 1) < Q(1, 2):
        return math.log1p(x - 1)
    return math.log(x)


def _scores(joint, recognition, prediction, channel, candidate, costs):
    return {
        "joint": list(map(str, joint)),
        "recognition": list(map(str, recognition)),
        "prediction": list(map(str, prediction)),
        "channel": [list(map(str, row)) for row in channel],
        "candidate": list(map(str, candidate)),
        "nats": {name: _nats(value) for name, value in costs.items()},
    }


def _push(law: Row, kernel: Matrix) -> Row:
    """Marginalize a row-stochastic kernel with exact weights."""
    return tuple(sum(w * p for w, p in zip(law, col, strict=True)) for col in zip(*kernel, strict=True))


def _sum_by(size, entries):
    """Sum an edge list without materializing a dense partition matrix."""
    masses = [Q(0)] * size
    for index, mass in entries:
        masses[index] += mass
    return tuple(masses)


# A term is a weight and a positive ratio. It contributes weight * log(ratio).
Terms = tuple[tuple[Q, Q], ...]


def _decimal_score(terms: Terms) -> Decimal:
    def decimal(x):
        return Decimal(x.numerator) / Decimal(x.denominator)

    return sum((decimal(w) * decimal(x).ln() for w, x in terms), Decimal(0))


def _nats(terms: Terms) -> float:
    # When one ratio would overflow or become subnormal, keep the entire
    # sum in the same precision. Large terms can cancel within a single gap.
    if any(
        not float_info.min <= x <= float_info.max or 0 < abs(w) < float_info.min
        for w, x in terms
    ):
        with localcontext(Context(prec=50)):
            return float(_decimal_score(terms))
    return math.fsum(weight * _log(ratio) for weight, ratio in terms)


def _matches_gap(fine, coarse, gap, fine_terms: Terms, coarse_terms: Terms) -> bool:
    """Check the independently derived gap even when large common costs cancel."""
    def close(x, y):
        return math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-12)

    if not all(map(math.isfinite, (fine, coarse, gap))):
        return False
    if close(coarse - fine, gap):
        return True

    # Subtract before rounding either absolute score to binary64. Keep the
    # original tolerance and check all three reported numbers independently.
    with localcontext(Context(prec=50)):
        low, high = _decimal_score(fine_terms), _decimal_score(coarse_terms)
        return close(fine, float(low)) and close(coarse, float(high)) and close(gap, float(high - low))


def _power(terms: Terms) -> dict:
    """Encode a small exact example as log(product) / denominator.

    Bound both the multiplier and product size before exponentiation. The
    numerical interface works without this optional exact representation.
    """
    terms = tuple((w, x) for w, x in terms if w and x != 1)
    scale = 1
    for weight, _ in terms:
        scale = math.lcm(scale, weight.denominator)
        if scale > 1_000_000:
            raise ValueError("Exact example has too large a common denominator")
    product = Q(1)
    remaining = 12_000
    for weight, ratio in terms:
        exponent = int(weight * scale)
        remaining -= abs(exponent) * max(ratio.numerator.bit_length(), ratio.denominator.bit_length())
        if remaining < 0:
            raise ValueError("Exact example exceeds the product size bound")
        product *= ratio ** exponent
    return {"ratio": str(product), "denominator": scale}


def _cost_terms(j, q, r, a, b, c):
    """Express each absolute cost in natural-log units, preserving evidence."""
    def divergence(law, ref):
        return tuple((p, p / x) for p, x in zip(law, ref, strict=True) if p)

    def future(law):
        ambiguity = tuple(
            (-w * p, p)
            for w, row in zip(law, a, strict=True) if w
            for p in row if p
        )
        return divergence(_push(law, a), c) + ambiguity

    past = divergence(q, j)
    return {"VFE": past, "EFE": future(r), "GFE": past + divergence(b, r) + future(b)}


def project_channel(
    *,
    joint: Row,
    recognition: Row,
    prediction: Row,
    channel: Matrix,
    candidate: Row,
    preference: Row,
    grouping: Matrix,
    exact: bool = False,
) -> dict:
    """Group via P(cell | state), using the predictive Bayes inverse to lift.

    This also handles overlapping cells. A reverse step can then forget
    which cell generated the state, contracting the state complexity.
    Set exact=True for bounded rational products in natural-log units.
    """
    if type(exact) is not bool:
        raise ValueError("exact must be a boolean")
    group = tuple(map(_law, grouping))
    if len(group) != len(prediction) or any(len(row) != len(candidate) for row in group):
        raise ValueError("Match the grouping columns to the candidate cells")
    edges = tuple(
        (i, z, mass) for i, row in enumerate(group) for z, mass in enumerate(row) if mass
    )
    result, reverse = _project(
        joint, recognition, prediction, channel, candidate, preference, edges, exact
    )
    result["grouping"] = [list(map(str, row)) for row in group]
    lift = [["0"] * len(prediction) for _ in candidate]
    for z, i, mass in reverse:
        lift[z][i] = str(mass)
    result["lift"] = lift
    return result


def _project(joint, recognition, prediction, channel, candidate, preference, edges, exact):
    j = _law(joint, slice_mass=True)
    q, r, b, c = map(_law, (recognition, prediction, candidate, preference))
    a = tuple(map(_law, channel))
    if not (len(j) == len(q) == len(r) == len(a)):
        raise ValueError("Supply one row and one cell per state")
    if any(len(row) != len(c) for row in a):
        raise ValueError("Match the channel and preference alphabets")
    if not all(c) or any(qi and not ji for qi, ji in zip(q, j, strict=True)):
        raise ValueError("Positive preference and observed support required")

    def group(law):
        return _sum_by(len(b), ((z, law[i] * mass) for i, z, mass in edges))

    cj, cq, cr = map(group, (j, q, r))
    if any(weight and not mass for weight, mass in zip(b, cr, strict=True)):
        raise ValueError("Candidate needs positive predicted mass on its support")
    # Null cells use the original prediction as an explicit fallback. Neither
    # the prediction nor a supported candidate can assign weight to that row.
    lift = tuple(
        (z, i, r[i] * mass / cr[z]) for i, z, mass in edges if r[i]
    ) + tuple(
        (z, i, mass) for z, total in enumerate(cr) if not total
        for i, mass in enumerate(r) if mass
    )

    def expand(law):
        return _sum_by(len(r), ((i, law[z] * mass) for z, i, mass in lift))

    pooled = tuple(zip(*(
        _sum_by(len(b), ((z, mass * a[i][y]) for z, i, mass in lift))
        for y in range(len(c))
    ), strict=True))
    u = expand(b)
    if expand(cr) != r or _push(b, pooled) != _push(u, a) or _push(cr, pooled) != _push(r, a):
        raise ArithmeticError("Inconsistent Bayes lift or report marginal")

    observed = tuple(
        (q[i] * mass, q[i] * cj[z] / (j[i] * cq[z]))
        for i, z, mass in edges if q[i]
    )

    def within(law: Row) -> Terms:
        return tuple(
            (law[z] * mass * p, p / pooled[z][y])
            for z, i, mass in lift if law[z]
            for y, p in enumerate(a[i]) if p
        )

    # KL(b || cr) - KL(u || r), expressed as conditional KL on the
    # reverse experiment. No subtraction of almost equal KL scores.
    state = tuple(
        (b[z] * mass, b[z] * r[i] / (cr[z] * u[i]))
        for z, i, mass in lift if b[z]
    )
    predictive, inferred = within(cr), within(b)
    negative = tuple((-w, ratio) for w, ratio in observed)
    terms = {"VFE": negative, "EFE": predictive, "GFE": inferred + state + negative}
    components = {
        "observed_kl": observed,
        "predictive_information": predictive,
        "candidate_information": inferred,
        "state_kl_loss": state,
    }
    fine_costs = _cost_terms(j, q, r, a, u, c)
    coarse_costs = _cost_terms(cj, cq, cr, pooled, b, c)
    certificates = {}
    if exact:
        for key, entries in (
            ("fine", fine_costs),
            ("coarse", coarse_costs),
            ("components", components),
            ("coarse_minus_fine", terms),
        ):
            certificates[key] = {name: _power(value) for name, value in entries.items()}
    fine = _scores(j, q, r, a, u, fine_costs)
    coarse = _scores(cj, cq, cr, pooled, b, coarse_costs)
    changes = {key: _nats(value) for key, value in terms.items()}
    for key, gap in changes.items():
        if not _matches_gap(
            fine["nats"][key], coarse["nats"][key], gap, fine_costs[key], coarse_costs[key]
        ):
            raise ArithmeticError(f"{key} failed the independent projection identity")
    result = {
        "preference": list(map(str, c)),
        "fine": fine,
        "coarse": coarse,
        "within_cell_nats": {k: _nats(v) for k, v in components.items()},
        "coarse_minus_fine": changes,
    }
    if exact:
        result["exact"] = certificates
    return result, lift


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
    """Use a partition and preserve the original v1 report shape."""
    if any(type(z) is not int for z in cells) or set(cells) != set(range(len(candidate))):
        raise ValueError("Use every candidate index as a cell")
    if len(cells) != len(prediction):
        raise ValueError("Supply one row and one cell per state")
    if not all(prediction):
        raise ValueError("Positive prediction required")
    edges = tuple((i, label, Q(1)) for i, label in enumerate(cells))
    result, _ = _project(
        joint, recognition, prediction, channel, candidate, preference, edges, False
    )
    if result["within_cell_nats"].pop("state_kl_loss") != 0:
        raise ArithmeticError("A partition must preserve lifted state complexity")
    return {"cells": list(cells), **result}


def report() -> dict:
    """Condition on an initial success and use a fresh independent future draw."""
    from scripts.trace_approximation import grid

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
