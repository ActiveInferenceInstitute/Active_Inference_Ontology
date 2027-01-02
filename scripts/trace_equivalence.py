"""Exact controlled trace probabilities for two rational finite-state models.

Run this module from the repository root with python -m scripts.trace_equivalence.
See docs/integration/trace-equivalence.md for conventions and the proof.
"""

import json
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path
from types import MappingProxyType

Event = tuple[str, str]
Word = tuple[Event, ...]
Row = tuple[Q, ...]
Matrix = tuple[Row, ...]
ROOT = Path(__file__).resolve().parents[1]


def _law_row(row, size: int) -> Row:
    values = tuple(row)
    if len(values) != size or any(type(x) not in (int, Q) or x < 0 for x in values):
        raise ValueError("Expected one nonnegative rational per latent state")
    return tuple(map(Q, values))


@dataclass(frozen=True)
class Model:
    """kernels[a, y][i][j] = P(Y=y, X'=j | X=i, do(a))."""

    start: Row
    kernels: Mapping[Event, Matrix]

    def __post_init__(self):
        n = len(self.start)
        start = _law_row(self.start, n)
        if sum(start) != 1 or not self.kernels:
            raise ValueError("A normalized initial law and nonempty alphabet are required")
        matrices = {}
        for event, rows in self.kernels.items():
            if (
                not isinstance(event, tuple)
                or len(event) != 2
                or any(not isinstance(label, str) or not label.strip() for label in event)
            ):
                raise ValueError("Each symbol must pair an action with an outcome")
            matrix = tuple(_law_row(row, n) for row in rows)
            if len(matrix) != n:
                raise ValueError("Expected one kernel row per latent state")
            matrices[event] = matrix
        actions, outcomes = map(set, zip(*matrices))
        if len(matrices) != len(actions) * len(outcomes):
            raise ValueError("Supply every action/outcome pair, including zero matrices")
        for a in actions:
            for i in range(n):
                if sum(sum(matrices[a, y][i]) for y in outcomes) != 1:
                    raise ValueError(f"Joint kernel for action {a!r} is not normalized at row {i}")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "kernels", MappingProxyType(matrices))


@dataclass(frozen=True)
class Proof:
    """A reachable invariant basis or a word on which the two probabilities differ."""

    equivalent: bool
    words: tuple[Word, ...] = ()
    witness: Word | None = None
    masses: tuple[Q, Q] | None = None


def _advance(row: Row, matrix: Matrix) -> Row:
    """Apply a joint kernel, skipping exact zeros even on signed basis rows."""
    result = [Q()] * len(row)
    for mass, transitions in zip(row, matrix, strict=True):
        if mass:
            for j, weight in enumerate(transitions):
                if weight:
                    result[j] += mass * weight
    return tuple(result)


def _step(left: Model, right: Model, row: Row, symbol: Event) -> Row:
    n = len(left.start)
    return _advance(row[:n], left.kernels[symbol]) + _advance(row[n:], right.kernels[symbol])


def _residual(row: Row, basis: dict[int, Row]) -> Row:
    for k in sorted(basis):
        if row[k]:
            row = tuple(a - row[k] * b for a, b in zip(row, basis[k]))
    return row


def _add(row: Row, basis: dict[int, Row]) -> bool:
    reduced = _residual(row, basis)
    for i, x in enumerate(reduced):
        if x:
            basis[i] = tuple(z / x for z in reduced)
            return True
    return False


def compare(left: Model, right: Model) -> Proof:
    """Search breadth first. Extend only independent rows, preserving word order."""
    if left.kernels.keys() != right.kernels.keys():
        raise ValueError("The action and outcome alphabets must agree")
    n = len(left.start)
    symbols = sorted(left.kernels)
    queue = deque([((), left.start + right.start)])
    words = []
    basis = {}
    while queue:
        word, row = queue.popleft()
        masses = sum(row[:n]), sum(row[n:])
        if masses[0] != masses[1]:
            return Proof(False, witness=word, masses=masses)
        if _add(row, basis):
            words.append(word)
            for symbol in symbols:
                queue.append((word + (symbol,), _step(left, right, row, symbol)))
    return Proof(True, tuple(words))


def verify(left: Model, right: Model, proof: Proof) -> bool:
    """Replay evidence directly, without repeating the breadth-first search."""
    if left.kernels.keys() != right.kernels.keys():
        return False
    initial = left.start + right.start
    n = len(left.start)

    def replay(word):
        row = initial
        for event in word:
            row = _step(left, right, row, event)
        return row

    try:
        if proof.equivalent is False:
            if proof.words or not proof.witness or not proof.masses:
                return False
            row = replay(proof.witness)
            masses = sum(row[:n]), sum(row[n:])
            return masses[0] != masses[1] and masses == proof.masses
        if proof.equivalent is not True or proof.masses is not None or proof.witness is not None:
            return False
        basis = {}
        for word in proof.words:
            row = replay(word)
            if sum(row[:n]) != sum(row[n:]) or not _add(row, basis):
                return False
        return not any(_residual(initial, basis)) and all(
            not any(_residual(_step(left, right, row, event), basis))
            for row in basis.values()
            for event in left.kernels
        )
    except (KeyError, TypeError):
        return False


def examples() -> tuple[Model, Model, Model]:
    """A coin, a fresh revealed bit and a persistent bit with a reset control."""
    h = Q(1, 2)
    coin = Model((1,), {(a, y): ((h,),) for a in ("hold", "reset") for y in ("0", "1")})
    ops = {}
    for action in ("hold", "reset"):
        ops[action, "0"] = ((h, 0), (h, 0))
        ops[action, "1"] = ((0, h), (0, h))
    fresh = Model((h, h), ops)
    ops["hold", "0"] = ((1, 0), (0, 0))
    ops["hold", "1"] = ((0, 0), (0, 1))
    return coin, fresh, Model((h, h), ops)


def _bindings() -> tuple[str, dict[str, str]]:
    def read(path):
        return json.loads((ROOT / path).read_text(encoding="utf-8"))

    revision = read(".github/gnn-pin.json")["revision"]
    declared = read("GNN/declared-labels.json")
    if declared["source"]["commit"] != revision:
        raise ValueError("The declared labels and GNN reader revisions differ")
    labels = {item["label"] for item in declared["labels"]}
    bridge = read("GNN/act_inf_ontology_terms.json")
    terms = {row["id"]: row for row in read("ontology.json")["terms"]}
    bindings = {
        "HiddenState": "term-hidden-state",
        "Observation": "term-observation",
        "Prior": "term-prior",
        "LikelihoodMapping": "term-likelihood",
        "TransitionMatrix": "term-transition",
        "Policy": "term-policy",
        "Preference": "term-preference",
    }
    for label, identifier in bindings.items():
        binding = bridge["declared"][label]
        term = terms[identifier]
        if (
            label not in labels
            or binding["status"] != "resolved"
            or binding["id"] != identifier
            or term["status"] != "published"
            or bridge["terms"][term["term"]]["id"] != identifier
        ):
            raise ValueError(f"Unverified binding for {label}")
    return revision, bindings


def report() -> dict:
    revision, bindings = _bindings()
    data = {"gnn_revision": revision, "bindings": bindings}
    coin, fresh, memory = examples()
    for name, model in (("fresh", fresh), ("persistent", memory)):
        proof = compare(coin, model)
        if not verify(coin, model, proof):
            raise ValueError("Evidence failed replay")
        data[name] = {
            "equivalent": proof.equivalent,
            "words": proof.words,
            "witness": proof.witness,
            "masses": list(map(str, proof.masses or ())),
        }
    return data


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
