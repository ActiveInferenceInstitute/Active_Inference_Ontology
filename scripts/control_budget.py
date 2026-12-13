"""Optimal causal responses to shared exogenous cues with a control-word budget.

The root action is immaterial and fixed. Each subsequent action tries to match
the previous cue. Only a perfect sequence reveals which machine was selected.
See docs/integration/control-budget.md for the assumptions and general bound.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction as Q

Word = tuple[str, ...]


@dataclass(frozen=True)
class Design:
    """Possible response strings in deterministic preference order, excluding the root."""

    strings: tuple[Word, ...]
    variation: Q
    success: Q


def _probability(value: Q | int) -> Q:
    if type(value) not in (int, Q) or value < 0 or value > 1:
        raise ValueError("Expected an exact probability")
    return Q(value)


def _word(word: Word) -> bool:
    return isinstance(word, tuple) and all(isinstance(s, str) and s for s in word)


def choose(law: Mapping[Word, Q | int], budget: int, prior: Q | int = Q(1, 2)) -> Design:
    """Retain up to budget response strings for a finite exact joint cue law."""
    if type(budget) is not int or budget < 1:
        raise ValueError("Expected a positive integer control-word budget")
    if not isinstance(law, Mapping) or not law or not all(map(_word, law)):
        raise ValueError("Supply cue tuples of nonempty strings")
    if len({len(word) for word in law}) != 1:
        raise ValueError("Cue strings must have a common horizon")
    masses = {key: _probability(value) for key, value in law.items()}
    if sum(masses.values()) != 1:
        raise ValueError("Cue probabilities must sum to one")
    p = _probability(prior)
    ordered = sorted((w for w in masses if masses[w]), key=lambda w: (-masses[w], w))
    retained = tuple(ordered[:budget])
    mass = sum((masses[w] for w in retained), Q(0))
    return Design(retained, mass, max(p, 1 - p) + min(p, 1 - p) * mass)


def response(plan: Design, history: Word) -> str:
    """Read a nonempty public prefix and select just the next causal response."""
    if not _word(history) or not 1 <= len(history) <= len(plan.strings[0]):
        raise ValueError("Expected a cue prefix within the chosen horizon")
    choices = plan.strings
    for i, cue in enumerate(history):
        matching = tuple(w for w in choices if w[i] == cue)
        if not matching:
            # Freeze the entire suffix at the first unavoidable mistake. Subsequent
            # reports cannot introduce an extra control word outside the budget.
            return choices[0][len(history) - 1]
        choices = matching
    return history[-1]


if __name__ == "__main__":
    law = {tuple(k): Q(n, 10) for k, n in zip(("00", "01", "10", "11"), (4, 3, 2, 1))}
    rows = []
    for m in range(1, 5):
        best = choose(law, m, Q(4, 5))
        responses = {
            "".join(k): "".join(response(best, k[:j]) for j in (1, 2)) for k in law
        }
        rows.append(dict(budget=m, responses=responses, separation=str(best.variation),
                         accuracy=str(best.success)))
    print(json.dumps(rows, indent=2))
