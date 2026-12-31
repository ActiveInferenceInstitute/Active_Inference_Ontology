"""One policy, one observation and one future step. See the integration guide.

Use the supplied masses even when a law sums only approximately to one.
Such rounding can leave a signed residual in the log sum. Scores are float
approximations and a sufficiently small nonzero score can round to zero.
"""

import json
import math
from decimal import MAX_EMAX, MIN_EMIN, Context, Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Law = tuple[float, ...]
Channel = tuple[Law, ...]  # One outcome distribution per state.
_Masses = tuple[Decimal, ...]

# The decimal exponent range holds even the product of two minimum binary64
# subnormals. Keep guard digits beyond the 10^-324 scale so cancellation of
# first-order log terms can still leave a representable second-order cost.
_WORK = Context(prec=360, Emin=MIN_EMIN, Emax=MAX_EMAX)
_MASS_TOLERANCE = 1e-12
# x log(x/y) ≥ x - y. Allow the tolerated deficit in the belief
# plus rounding of both supplied totals near one.
_COST_TOLERANCE = _MASS_TOLERANCE + 2 * math.ulp(1.0)


def _decimal(value: float) -> Decimal:
    """Start from the actual ratio of a float or rational input."""
    numerator, denominator = value.as_integer_ratio()
    return Decimal(numerator) / denominator


def _masses(values: Law, *, joint_slice: bool = False) -> _Masses:
    if not values or any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Expected nonempty, finite, nonnegative masses")
    total = math.fsum(values)
    if not (total <= 1 if joint_slice else math.isclose(total, 1, rel_tol=_MASS_TOLERANCE)):
        raise ValueError("Invalid total mass")
    return tuple(map(_decimal, values))


def _log_ratio(q: _Masses, reference: _Masses) -> Decimal:
    """Sum q log(q/reference), allowing a subnormalized reference for VFE."""
    if len(q) != len(reference):
        raise ValueError("Incompatible supports")
    score = Decimal(0)
    for x, y in zip(q, reference, strict=True):
        if not x:
            continue
        if not y:
            return Decimal("Infinity")
        score += x * (x / y).ln()
    return score


def variational(belief: Law, joint_at_observation: Law) -> float:
    """Observed-data VFE. Preserve the joint slice's evidence factor."""
    with localcontext(_WORK):
        q = _masses(belief)
        joint = _masses(joint_at_observation, joint_slice=True)
        return float(_log_ratio(q, joint))


def _risk_and_ambiguity(states: _Masses, channel: Channel, preference: Law) -> Decimal:
    preferred = _masses(preference)
    if len(channel) != len(states) or any(len(row) != len(preference) for row in channel):
        raise ValueError("Expected one outcome law per state in preference order")
    outcomes = [Decimal(0)] * len(preferred)
    ambiguity = Decimal(0)
    for s, row in zip(states, channel, strict=True):
        for i, p in enumerate(_masses(row)):
            if s and p:
                # A positive path contributes to support and entropy even
                # when its joint mass would round to zero in binary64.
                mass = s * p
                outcomes[i] += mass
                ambiguity -= mass * p.ln()
    return _log_ratio(tuple(outcomes), preferred) + ambiguity


def expected(prediction: Law, channel: Channel, preference: Law) -> float:
    """One-step EFE, minimized, using the predicted state law."""
    with localcontext(_WORK):
        return float(_risk_and_ambiguity(_masses(prediction), channel, preference))


def generalized(
    observed_vfe: float, candidate: Law, prediction: Law, channel: Channel, preference: Law
) -> float:
    """Conditional GFE for a single policy, with explicit future state complexity."""
    if math.isnan(observed_vfe) or observed_vfe < -_COST_TOLERANCE:
        raise ValueError("Expected a discrete observed-data cost in nats")
    with localcontext(_WORK):
        prior = _masses(prediction)
        states = _masses(candidate)
        future = _risk_and_ambiguity(states, channel, preference)
        observed = Decimal.from_float(float(observed_vfe))
        return float(observed + _log_ratio(states, prior) + future)


def report() -> dict:
    """Join by stable ID. Report only labels resolved by the reviewed parser pin."""
    export = json.loads((ROOT / "ontology.json").read_text(encoding="utf-8"))
    bridge = json.loads((ROOT / "GNN/act_inf_ontology_terms.json").read_text(encoding="utf-8"))
    pin = json.loads((ROOT / ".github/gnn-pin.json").read_text(encoding="utf-8"))
    declared = json.loads((ROOT / "GNN/declared-labels.json").read_text(encoding="utf-8"))
    source = declared["source"]
    if (source["repository"], source["release"], source["commit"]) != (
        pin["repository"], pin["tag"], pin["revision"]
    ):
        raise ValueError("GNN declarations and reader pin differ")
    reviewed = [entry["label"] for entry in declared["labels"]]
    if len({name.casefold() for name in reviewed}) != len(reviewed) or set(reviewed) != bridge["declared"].keys():
        raise ValueError("GNN bridge and reviewed labels differ")
    terms = {row["id"]: row for row in export["terms"]}
    observed = variational((0.5, 0.5), (0.25, 0.25))
    prediction = (0.5, 0.5)
    candidate = (0.75, 0.25)
    channel = ((1.0, 0.0), (0.0, 1.0))
    preference = (0.75, 0.25)
    rows = {}
    for short, term_id, spelling, value in (
        ("VFE", "term-variational-free-energy", "VariationalFreeEnergy", observed),
        (
            "EFE",
            "term-expected-free-energy",
            "ExpectedFreeEnergy",
            expected(prediction, channel, preference),
        ),
        (
            "GFE",
            "term-generalized-free-energy",
            "GeneralizedFreeEnergy",
            generalized(observed, candidate, prediction, channel, preference),
        ),
    ):
        term = terms[term_id]
        row = bridge["terms"][term["term"]]
        if term["status"] != "published" or row["status"] != "published" or row["id"] != term_id:
            raise ValueError(f"Expected a published ontology term for {short}")
        binding = bridge["declared"].get(spelling)
        if spelling in reviewed and (
            not isinstance(binding, dict)
            or binding.get("status") != "resolved"
            or binding.get("id") != term_id
            or binding.get("ontologyTerm") != term["term"]
        ):
            raise ValueError(f"Cannot confirm the pinned binding for {spelling}")
        rows[short] = {
            "term_id": term_id,
            "pinned_label": spelling if binding else None,
            "nats": value,
        }
    return {"gnn_revision": pin["revision"], "functionals": rows}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
