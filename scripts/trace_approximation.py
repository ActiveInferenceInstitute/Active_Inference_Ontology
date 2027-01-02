"""Certified public-record errors for a finite partition and a continuous sensor.

Run python3 -m scripts.trace_approximation from the source root. The derivation
and clock convention are in docs/integration/trace-approximation.md.
"""

import json
from dataclasses import asdict, dataclass
from fractions import Fraction as Q
from math import comb

from scripts.experiment_design import _alphabet, design, replay
from scripts.trace_equivalence import Model, Row, compare, verify


@dataclass(frozen=True)
class Bound:
    """Start and worst row defects, followed by two bounds on record TV."""

    initial: Q
    local: Q
    uniform: Q
    refined: Q


def bound(fine: Model, coarse: Model, cells: tuple[int, ...], steps: int) -> Bound:
    """Bound the TV of observations under any common public-history controller.

    cells[i] names the coarse state paired with fine state i. Initial mass or
    transitions to unpaired coarse states can reduce the retained overlap.
    The certificate uses backward sweeps over the kernels, never report trees.
    """
    actions, reports = _alphabet(fine, coarse, steps)
    cells = tuple(cells)
    if len(cells) != len(fine.start) or any(
        type(j) is not int or not 0 <= j < len(coarse.start) for j in cells
    ):
        raise ValueError("Supply a valid coarse index for every fine state")
    indices = range(len(cells))

    def overlap(p: Row, q: Row, survival: Row, order: list[int]) -> Q:
        # Each fine successor can use mass from only one coarse successor.
        # Keep matched mass where it has the greatest continuation guarantee.
        available = list(q)
        value = Q()
        for j in order:
            cell = cells[j]
            if not p[j] or not available[cell]:
                continue
            paired = min(p[j], available[cell])
            available[cell] -= paired
            value += paired * survival[j]
        return value

    def sweep(survival: Row, *, last: bool = False) -> Row:
        order = sorted(indices, key=survival.__getitem__, reverse=True)

        def retain(i: int, action: str) -> Q:
            mass = Q()
            for y in reports:
                p = fine.kernels[action, y][i]
                q = coarse.kernels[action, y][cells[i]]
                # At the end only the report must match.
                mass += min(sum(p), sum(q)) if last else overlap(p, q, survival, order)
            return mass

        return tuple(min(retain(i, a) for a in actions) for i in indices)

    ones = (Q(1),) * len(cells)
    start = overlap(fine.start, coarse.start, ones, list(indices))
    retained = min(sweep(ones))
    if steps == 0:
        return Bound(1 - start, 1 - retained, Q(), Q())
    survival = sweep(ones, last=True)
    for _ in range(steps - 1):
        survival = sweep(survival)
    order = sorted(indices, key=survival.__getitem__, reverse=True)
    refined = 1 - overlap(fine.start, coarse.start, survival, order)
    return Bound(1 - start, 1 - retained, 1 - start * retained**steps, refined)


def _midpoint_numerators(size: int) -> range:
    """All grid points have the common denominator 2 * size."""
    if type(size) is not int or size < 1:
        raise ValueError("Expected a positive integer number of cells")
    return range(1, 2 * size, 2)


def grid(size: int) -> Model:
    """A uniform grid of Bernoulli sensors, with identity and reflection actions."""
    centres = tuple(Q(p, 2 * size) for p in _midpoint_numerators(size))
    kernels = {}
    for a in ("hold", "reflect"):
        for y in ("0", "1"):
            rows = []
            for i in range(size):
                j = i if a == "hold" else size - 1 - i
                row = [Q()] * size
                row[j] = centres[j] if y == "1" else 1 - centres[j]
                rows.append(row)
            kernels[a, y] = rows
    return Model((Q(1, size),) * size, kernels)


@dataclass(frozen=True)
class Approximation:
    """Exact distance to the continuous sensor and two independent upper bounds."""

    exact: Q
    coupling: Q
    curvature: Q


def _midpoint_tv(size: int, steps: int) -> Q:
    """Sum integer count-law differences before a single exact reduction."""
    numerators = _midpoint_numerators(size)
    scale = size * (2 * size) ** steps
    gap = 0
    # Reflecting the grid exchanges k and steps-k. Count the middle class once.
    for k in range(steps // 2 + 1):
        mass = sum(p**k * (2 * size - p) ** (steps - k) for p in numerators)
        difference = abs(scale - (steps + 1) * comb(steps, k) * mass)
        gap += difference if 2 * k == steps else 2 * difference
    return Q(gap, 2 * (steps + 1) * scale)


def midpoint(size: int, steps: int) -> Approximation:
    """Exact trace TV by count classes, valid also for adaptive reflections."""
    if type(steps) is not int or steps < 0:
        raise ValueError("Expected a nonnegative integer horizon")
    exact = _midpoint_tv(size, steps)
    radius = Q(1, 2 * size)
    mismatch = 1 - (1 - (1 - radius) ** (steps + 1)) / (radius * (steps + 1))
    return Approximation(exact, mismatch, Q(steps * (steps - 1), 12 * size**2))


def report() -> dict:
    """Replay the shortest separating trace and a finite-horizon feedback policy."""
    fine, coarse = grid(4), grid(2)
    proof = compare(fine, coarse)
    if not verify(fine, coarse, proof) or proof.equivalent:
        raise ValueError("Expected a verified separating word")
    records = []
    for h in range(5):
        d = design(fine, coarse, h)
        b = bound(fine, coarse, (0, 0, 1, 1), h)
        if not (replay(fine, coarse, d.plan, h) == d.feedback <= b.refined <= b.uniform):
            raise ValueError("Invalid record distance certificate")
        records.append(dict(horizon=h, fixed=d.fixed, feedback=d.feedback, **asdict(b)))
    return {
        "fine_cells": 4,
        "coarse_cells": 2,
        "witness": proof.witness,
        "masses": proof.masses,
        "finite": records,
        "continuous": [
            dict(cells=n, horizon=h, **asdict(midpoint(n, h)))
            for n in (2, 4, 8, 16)
            for h in (1, 2, 4, 8)
        ],
    }


if __name__ == "__main__":
    print(json.dumps(report(), default=str, indent=2))
