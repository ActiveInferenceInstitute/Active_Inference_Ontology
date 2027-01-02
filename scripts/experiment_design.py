"""Exact finite-horizon model discrimination by fixed or feedback controls.

Run python3 -m scripts.experiment_design from the source root. See
docs/integration/adaptive-experiments.md for the bound and its assumptions.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import cache
from itertools import product

from scripts.trace_equivalence import Model, Row, _step


@dataclass(frozen=True)
class Plan:
    """An experimenter's choice and the next decision for each public report."""

    action: str | None = None
    children: tuple[tuple[str, Plan], ...] = ()


@dataclass(frozen=True)
class Design:
    """The two maximal total variations and a witness policy for each."""

    fixed: Q
    controls: tuple[str, ...]
    feedback: Q
    plan: Plan
    multiplier: int


def _alphabet(left: Model, right: Model, steps: int):
    if type(steps) is not int or steps < 0:
        raise ValueError("Expected a nonnegative integer horizon")
    if left.kernels.keys() != right.kernels.keys():
        raise ValueError("The action and observation alphabets must agree")
    actions, outcomes = zip(*left.kernels)
    return sorted(set(actions)), sorted(set(outcomes))


def _leaf(row: Row, n: int) -> Q:
    return abs(sum(row[:n]) - sum(row[n:])) / 2


def replay(left: Model, right: Model, plan: Plan, steps: int) -> Q:
    """Evaluate one total deterministic public-history plan, including zero branches."""
    actions, reports = _alphabet(left, right, steps)

    def visit(row, node, depth):
        if not isinstance(node, Plan):
            raise ValueError("Expected a plan node")
        if depth == 0:
            if node != Plan():
                raise ValueError("Expected a leaf at the stated horizon")
            return _leaf(row, len(left.start))
        if node.action not in actions or sorted(y for y, _ in node.children) != reports:
            raise ValueError("Each action needs exactly one continuation per report")
        return sum(
            visit(_step(left, right, row, (node.action, y)), child, depth - 1)
            for y, child in node.children
        )

    return visit(left.start + right.start, plan, steps)


def design(left: Model, right: Model, steps: int) -> Design:
    """Optimize the two experiments exactly. Intended for small finite horizons."""
    actions, reports = _alphabet(left, right, steps)
    initial = left.start + right.start
    n = len(left.start)

    @cache
    def successors(row: Row, action: str) -> tuple[Row, ...]:
        return tuple(_step(left, right, row, (action, y)) for y in reports)

    @cache
    def fixed(frontier: frozenset[tuple[Row, int]], depth: int) -> tuple[Q, tuple[str, ...]]:
        # One action must apply to *every* report history in this frontier.
        # Equal paired rows have equal futures, but their multiplicities matter.
        if depth == 0:
            return sum(count * _leaf(row, n) for row, count in frontier), ()

        def examine(action):
            counts = Counter()
            for row, count in frontier:
                for child in successors(row, action):
                    counts[child] += count
            value, suffix = fixed(frozenset(counts.items()), depth - 1)
            return value, (action, *suffix)

        return max(map(examine, actions), key=lambda x: x[0])

    @cache
    def adaptive(row: Row, depth: int) -> tuple[Q, Plan]:
        if depth == 0:
            return _leaf(row, n), Plan()

        def examine(a):
            branches = [adaptive(child, depth - 1) for child in successors(row, a)]
            children = tuple(zip(reports, (plan for _, plan in branches), strict=True))
            return sum(value for value, _ in branches), Plan(a, children)

        return max(map(examine, actions), key=lambda x: x[0])

    try:
        best, controls = fixed(frozenset({(initial, 1)}), steps)
        value, plan = adaptive(initial, steps)
        multiplier = min(len(actions), len(reports)) ** max(0, steps - 1)
        return Design(best, controls, value, plan, multiplier)
    finally:
        # Recursive functions can survive until cyclic garbage collection.
        fixed.cache_clear()
        adaptive.cache_clear()
        successors.cache_clear()


def cue_models(size: int, steps: int) -> tuple[Model, Model]:
    """Draw independent cues. Only a string of correct responses exposes the model."""
    if type(size) is not int or size < 2 or type(steps) is not int or steps < 1:
        raise ValueError("Supply at least two symbols and one time step")
    # State (time, pending cue). A single failed response is irreversible.
    # Even after a mistake the cue stream has exactly the same distribution.
    start = (0, None)
    end = (steps, None)
    labels = tuple(str(i) for i in range(size))
    states = [start] + [(t, y) for t in range(1, steps) for y in (*labels, None)] + [end]
    index = {state: i for i, state in enumerate(states)}

    def model(answer):
        kernels = {}
        for a, y in product(labels, repeat=2):
            matrix = [[0] * len(states) for _ in states]
            for i, (t, cue) in enumerate(states):
                correct = t == 0 or a == cue
                if t < steps - 1:
                    next_state = (t + 1, y if correct else None)
                    matrix[i][index[next_state]] = Q(1, size)
                else:
                    report = answer if correct and t < steps else "0"
                    matrix[i][index[end]] = int(y == report)
            kernels[a, y] = matrix
        return Model((1,) + (0,) * (len(states) - 1), kernels)

    return model("0"), model("1")


if __name__ == "__main__":
    rows = []
    for k, h in [(2, 1), (2, 2), (2, 3), (2, 4), (3, 2), (3, 3), (4, 2)]:
        first, second = cue_models(k, h)
        result = design(first, second, h)
        if result.feedback != replay(first, second, result.plan, h):
            raise ValueError("Feedback plan failed replay")
        rows.append(
            dict(
                choices=k,
                horizon=h,
                fixed=str(result.fixed),
                feedback=str(result.feedback),
                bound=result.multiplier,
            )
        )
    print(json.dumps(rows, indent=2))
