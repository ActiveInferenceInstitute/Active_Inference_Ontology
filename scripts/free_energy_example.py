"""One policy, one observation and one future step. See the integration guide."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Law = tuple[float, ...]
Channel = tuple[Law, ...]  # One outcome distribution per state.


def _check(values: Law, *, joint_slice: bool = False) -> None:
    if not values or any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Expected nonempty, finite, nonnegative masses")
    total = math.fsum(values)
    if not (total <= 1 if joint_slice else math.isclose(total, 1, rel_tol=1e-12)):
        raise ValueError("Invalid total mass")


def _log_ratio(q: Law, reference: Law) -> float:
    """Sum q log(q/reference), allowing a subnormalized reference for VFE."""
    if len(q) != len(reference):
        raise ValueError("Incompatible supports")
    if any(x and not y for x, y in zip(q, reference)):
        return math.inf
    return math.fsum(x * (math.log(x) - math.log(y)) for x, y in zip(q, reference) if x)


def variational(belief: Law, joint_at_observation: Law) -> float:
    """Observed-data VFE. Preserve the joint slice's evidence factor."""
    _check(belief)
    _check(joint_at_observation, joint_slice=True)
    return _log_ratio(belief, joint_at_observation)


def _risk_and_ambiguity(states: Law, channel: Channel, preference: Law) -> float:
    _check(states)
    _check(preference)
    if len(channel) != len(states) or any(len(row) != len(preference) for row in channel):
        raise ValueError("Expected one outcome law per state in preference order")
    for row in channel:
        _check(row)
    outcomes = tuple(math.fsum(s * p for s, p in zip(states, column)) for column in zip(*channel))
    ambiguity = -math.fsum(s * p * math.log(p) for s, row in zip(states, channel) for p in row if p)
    return _log_ratio(outcomes, preference) + ambiguity


def expected(prediction: Law, channel: Channel, preference: Law) -> float:
    """One-step EFE, minimized, using the predicted state law."""
    return _risk_and_ambiguity(prediction, channel, preference)


def generalized(
    observed_vfe: float, candidate: Law, prediction: Law, channel: Channel, preference: Law
) -> float:
    """Conditional GFE for a single policy, with explicit future state complexity."""
    if math.isnan(observed_vfe) or observed_vfe < -1e-12:
        raise ValueError("Expected a discrete observed-data cost in nats")
    _check(prediction)
    future = _risk_and_ambiguity(candidate, channel, preference)
    return observed_vfe + _log_ratio(candidate, prediction) + future


def report() -> dict:
    """Join by stable ID. Report only labels resolved by the reviewed parser pin."""
    export = json.loads((ROOT / "ontology.json").read_text(encoding="utf-8"))
    bridge = json.loads((ROOT / "GNN/act_inf_ontology_terms.json").read_text(encoding="utf-8"))
    pin = json.loads((ROOT / ".github/gnn-pin.json").read_text(encoding="utf-8"))
    declared = json.loads((ROOT / "GNN/declared-labels.json").read_text(encoding="utf-8"))
    if declared["source"]["commit"] != pin["revision"]:
        raise ValueError("GNN declarations and reader revision differ")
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
        if term["status"] != "published" or bridge["terms"][term["term"]]["id"] != term_id:
            raise ValueError(f"Expected a published ontology term for {short}")
        binding = bridge["declared"].get(spelling)
        if binding is not None and (binding["status"] != "resolved" or binding["id"] != term_id):
            raise ValueError(f"Cannot confirm the pinned binding for {spelling}")
        rows[short] = {
            "term_id": term_id,
            "pinned_label": spelling if binding else None,
            "nats": value,
        }
    return {"gnn_revision": pin["revision"], "functionals": rows}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
