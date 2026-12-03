"""Source-derived sensitivity checks used by the ontology manuscript."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any


def analysis_variables(
    source: dict[str, Any], declared_bridge: dict[str, Any]
) -> dict[str, int]:
    """Compare one documented lexical rule at a time against the released projections."""

    terms = source["terms"]
    patterns = [
        (
            term["id"],
            re.compile(r"(?=(?<!\w)(" + re.escape(term["term"].casefold()) + r")(?!\w))"),
        )
        for term in terms
    ]
    kept_edges = removed_edges = changed_terms = 0
    for term in terms:
        text = (term["connectionsText"] or "").casefold()
        if not text:
            continue
        occurrences = [
            (identifier, *match.span(1))
            for identifier, pattern in patterns
            if identifier != term["id"]
            for match in pattern.finditer(text)
        ]
        all_targets = {identifier for identifier, _, _ in occurrences}
        maximal_targets = {
            identifier
            for identifier, start, end in occurrences
            if not any(
                left <= start and end <= right and (start, end) != (left, right)
                for _, left, right in occurrences
            )
        }
        kept_edges += len(maximal_targets)
        removed_edges += len(all_targets - maximal_targets)
        changed_terms += all_targets != maximal_targets

    # This comparison retains punctuation and non-ASCII characters. It still
    # uses the same canonical labels, aliases, and unique-occurrence criterion.
    def casefold_key(label: str) -> str:
        return " ".join(label.split()).casefold()

    label_counts = Counter(
        casefold_key(label)
        for term in terms
        for label in (term["term"], *term["aliases"])
    )
    casefold_resolved = sum(
        label_counts[casefold_key(label)] == 1 for label in declared_bridge["declared"]
    )
    return {
        "LONGEST_MENTION_EDGE_COUNT": kept_edges,
        "LONGEST_MENTION_REMOVED_COUNT": removed_edges,
        "LONGEST_MENTION_CHANGED_TERM_COUNT": changed_terms,
        "GNN_CASEFOLD_RESOLVED_COUNT": casefold_resolved,
    }
