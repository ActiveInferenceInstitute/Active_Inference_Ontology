"""Preview the declared GNN labels affected by a proposed alias, without updating the release."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path
from typing import Any

from scripts import ontology


def gnn_alias_preview(config: dict[str, Any], term_id: str, alias: str) -> dict[str, Any]:
    """Compare a candidate alias with a checked bridge without writing a new release."""
    paths = ontology.configured_paths(config)
    source = ontology.read_json(paths["source"])
    errors = ontology.validate_source(source, config)
    if errors:
        raise ontology.OntologyError("source validation failed:\n- " + "\n- ".join(errors))
    bridge = ontology.gnn_terms_document(source, config, paths)
    if not ontology.artifact_matches(paths["gnn_terms"], ontology.canonical_json(bridge)):
        raise ontology.OntologyError("generated GNN terms are stale")
    key = ontology.normalize_label(alias)
    if not key:
        raise ontology.OntologyError("alias has no letters or digits under the GNN rule")
    terms = source["terms"]
    if not any(term["id"] == term_id for term in terms):
        raise ontology.OntologyError(f"unknown term ID: {term_id}")
    occurrences = [
        {"id": term["id"], "name": name}
        for term in terms
        for name in (term["term"], *term["aliases"])
        if ontology.normalize_label(name) == key
    ]
    trial = [
        {**term, "aliases": [*term["aliases"], alias]} if term["id"] == term_id else term
        for term in terms
    ]
    proposed = {**source, "terms": trial}
    errors = ontology.validate_source(proposed, config)
    if errors:
        raise ontology.OntologyError("proposal fails source validation:\n- " + "\n- ".join(errors))
    before = bridge["declared"]
    # Use the release generator and its own artifact checks for both arms.
    # The proposed source and export live only in this temporary directory.
    with tempfile.TemporaryDirectory(prefix="gnn-alias-") as directory:
        scenario = dict(paths, source=Path(directory) / "source.json", export=Path(directory) / "export.json")
        scenario["source"].write_text(ontology.canonical_json(proposed), encoding="utf-8")
        export = ontology.build_export(proposed, config, scenario["source"])
        scenario["export"].write_text(ontology.canonical_json(export), encoding="utf-8")
        after = ontology.gnn_terms_document(proposed, config, scenario)["declared"]
    return {
        "hypothetical": True,
        "basis": {
            "sourceSha256": bridge["source"]["sha256"],
            "bridgeSha256": ontology.sha256(paths["gnn_terms"]),
            "declaredSha256": ontology.sha256(paths["gnn_declared_labels"]),
            "matchRule": bridge["matchRule"],
        },
        "proposal": {"id": term_id, "alias": alias, "normalized": key},
        "existingOccurrences": occurrences,
        "resolvedBefore": bridge["counts"]["resolvedDeclaredLabels"],
        "resolvedAfter": sum(row["status"] == "resolved" for row in after.values()),
        "changes": [
            {"label": label, "before": before[label], "after": after[label]}
            for label in sorted(before) if before[label] != after[label]
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term_id", help="stable ID of an existing term")
    parser.add_argument("alias", help="proposed additional spelling")
    parser.add_argument(
        "--protect-resolved",
        action="store_true",
        help="exit 1 if any resolved declaration loses its unique match or changes term ID",
    )
    args = parser.parse_args(argv)
    try:
        report = gnn_alias_preview(ontology.load_config(), args.term_id, args.alias)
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
