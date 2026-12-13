"""Directed graph and lexical sensitivity measures for the ontology manuscript."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any


def mention_mixing(source: dict[str, Any]) -> dict[str, Any]:
    """Count directed mentions by the source and target terms' curation lists."""

    terms = source["terms"]
    list_by_id = {term["id"]: term["list"] for term in terms}
    lists = sorted(set(list_by_id.values()))
    counts = {origin: dict.fromkeys(lists, 0) for origin in lists}
    for term in terms:
        row = counts[term["list"]]
        for relation in term["relations"]:
            if relation["type"] == "mentions":
                row[list_by_id[relation["target"]]] += 1

    return {
        "lists": lists,
        "counts": counts,
        "outgoing": {origin: sum(counts[origin].values()) for origin in lists},
        "incoming": {
            target: sum(counts[origin][target] for origin in lists)
            for target in lists
        },
    }


def analysis_variables(
    source: dict[str, Any], declared_bridge: dict[str, Any], *,
    mixing: dict[str, Any] | None = None,
) -> dict[str, int | str]:
    """Summarize observed incidence and the two documented lexical comparisons."""

    terms = source["terms"]
    core_ids = {term["id"] for term in terms if term["list"] == "Core"}
    if mixing is None:
        mixing = mention_mixing(source)
    mention_count = sum(mixing["outgoing"].values())
    core_outgoing = mixing["outgoing"].get("Core", 0)
    within_list = sum(mixing["counts"][name][name] for name in mixing["lists"])
    # Every source has n-1 eligible target terms. For Core sources one of the
    # excluded terms is itself in Core, so subtract their outgoing edge count.
    eligible_per_source = len(terms) - 1
    core_opportunities = mention_count * len(core_ids) - core_outgoing
    core_expected = core_opportunities / eligible_per_source if eligible_per_source else 0
    patterns = [
        (
            term["id"],
            re.compile(r"(?=(?<!\w)(" + re.escape(term["term"].casefold()) + r")(?!\w))"),
        )
        for term in terms
    ]
    kept_edges = kept_core_targets = removed_edges = changed_terms = 0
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
        kept_core_targets += len(maximal_targets & core_ids)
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
    declared = declared_bridge["declared"]
    baseline = {label for label in declared if label_counts[casefold_key(label)] == 1}
    bridge = {label for label, row in declared.items() if row["status"] == "resolved"}
    return {
        "LONGEST_MENTION_EDGE_COUNT": kept_edges,
        "LONGEST_MENTION_CORE_TARGET_COUNT": kept_core_targets,
        "LONGEST_MENTION_REMOVED_COUNT": removed_edges,
        "LONGEST_MENTION_CHANGED_TERM_COUNT": changed_terms,
        "GNN_CASEFOLD_RESOLVED_COUNT": len(baseline),
        "GNN_SHARED_COUNT": len(baseline & bridge),
        "GNN_BRIDGE_ONLY_COUNT": len(bridge - baseline),
        "GNN_CASEFOLD_ONLY_COUNT": len(baseline - bridge),
        "GNN_NEITHER_COUNT": len(declared.keys() - (bridge | baseline)),
        "GNN_TARGET_COUNT": len({declared[label]["id"] for label in bridge}),
        "MENTION_CORE_SOURCE_COUNT": core_outgoing,
        "MENTION_CORE_TARGET_COUNT": mixing["incoming"].get("Core", 0),
        "MENTION_ENTAILED_TARGET_COUNT": mixing["incoming"].get("Entailed", 0),
        "MENTION_CROSS_LIST_COUNT": mention_count - within_list,
        "MENTION_CORE_TARGET_EXPECTED": f"{core_expected:.1f}",
    }
