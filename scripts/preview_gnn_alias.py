"""Preview how proposed aliases affect declared GNN labels, without updating the release."""

from __future__ import annotations

import argparse
import hashlib
import sys
from typing import Any

from scripts import ontology


def gnn_alias_preview(config: dict[str, Any], term_id: str, alias: str) -> dict[str, Any]:
    """Compare a candidate alias with a checked bridge without writing a new release."""
    return _preview(config, [(term_id, alias)])


def _preview(config: dict[str, Any], additions: list[tuple[str, str]]) -> dict[str, Any]:
    paths = ontology.configured_paths(config)
    source = ontology.read_json(paths["source"])
    bridge = ontology.gnn_terms_document(source, config, paths)
    bridge_text = ontology.canonical_json(bridge)
    if not ontology.artifact_matches(paths["gnn_terms"], bridge_text):
        raise ontology.OntologyError("generated GNN terms are stale")

    terms = source["terms"]
    term_ids = {term["id"] for term in terms}
    aliases_by_term: dict[str, list[str]] = {}
    occurrences_by_key: dict[str, list[dict[str, str]]] = {}
    proposals = []
    for term_id, alias in additions:
        key = ontology.normalize_label(alias)
        if not key:
            raise ontology.OntologyError("alias has no letters or digits under the GNN rule")
        if term_id not in term_ids:
            raise ontology.OntologyError(f"unknown term ID: {term_id}")
        aliases_by_term.setdefault(term_id, []).append(alias)
        proposals.append({
            "id": term_id,
            "alias": alias,
            "normalized": key,
            "existingOccurrences": occurrences_by_key.setdefault(key, []),
        })

    trial = []
    for term in terms:
        term_id = term["id"]
        for name in (term["term"], *term["aliases"]):
            key = ontology.normalize_label(name)
            if key in occurrences_by_key:
                occurrences_by_key[key].append({"id": term_id, "name": name})
        if term_id in aliases_by_term:
            term = {**term, "aliases": [*term["aliases"], *aliases_by_term[term_id]]}
        trial.append(term)

    errors = ontology.validate_source({**source, "terms": trial}, config)
    if errors:
        raise ontology.OntologyError("proposal fails source validation:\n- " + "\n- ".join(errors))
    before = bridge["declared"]
    # Reuse the generator's resolver with the already checked declaration labels.
    after = ontology.gnn_declared_resolutions(trial, {"labels": [{"label": label} for label in before]})
    report: dict[str, Any] = {
        "hypothetical": True,
        "basis": {
            "sourceSha256": bridge["source"]["sha256"],
            "bridgeSha256": hashlib.sha256(bridge_text.encode("utf-8")).hexdigest(),
            "declaredSha256": ontology.sha256(paths["gnn_declared_labels"]),
            "matchRule": bridge["matchRule"],
        },
        "resolvedBefore": bridge["counts"]["resolvedDeclaredLabels"],
        "resolvedAfter": sum(row["status"] == "resolved" for row in after.values()),
        "changes": [
            {"label": label, "before": before[label], "after": after[label]}
            for label in sorted(before) if before[label] != after[label]
        ],
    }
    if len(proposals) == 1:
        proposal = proposals[0]
        report["existingOccurrences"] = proposal.pop("existingOccurrences")
        report["proposal"] = proposal
    else:
        report["proposals"] = proposals
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pair", nargs="*", metavar="TERM_ID ALIAS",
        help="existing term ID and proposed spelling; use -- before extra pairs or aliases starting with '-'",
    )
    parser.add_argument(
        "--also", action="append", nargs=2, metavar=("TERM_ID", "ALIAS"), default=[],
        help="include another proposed spelling in the same preview (repeatable)",
    )
    parser.add_argument(
        "--protect-resolved",
        action="store_true",
        help="exit 1 if any resolved declaration loses its unique match or changes term ID",
    )
    argv = sys.argv[1:] if argv is None else argv
    try:
        separator = argv.index("--")
    except ValueError:
        separator = len(argv)
    # Parse options only before --; the rest are literal positional values.
    args = parser.parse_intermixed_args(argv if separator == len(argv) else argv[:separator])
    pair = args.pair
    if len(pair) > 2:
        parser.error("use -- before extra TERM_ID ALIAS pairs")
    if separator < len(argv):
        pair.extend(argv[separator + 1:])
    if not pair or len(pair) % 2:
        parser.error("expected complete TERM_ID ALIAS pairs")

    additions = [(pair[0], pair[1])]
    additions.extend((term_id, alias) for term_id, alias in args.also)
    additions.extend((pair[i], pair[i + 1]) for i in range(2, len(pair), 2))
    try:
        report = _preview(ontology.load_config(), additions)
    except (ontology.OntologyError, OSError) as exc:
        parser.error(str(exc))
    print(ontology.canonical_json(report), end="")
    if args.protect_resolved and any(
        change["before"]["status"] == "resolved"
        and (change["after"]["status"] != "resolved" or change["after"]["id"] != change["before"]["id"])
        for change in report["changes"]
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
