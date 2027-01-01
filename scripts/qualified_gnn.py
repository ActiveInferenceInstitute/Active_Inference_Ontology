"""Read the exact GNN vocabulary and add scoped roles without changing release semantics."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from scripts import ontology

ROLES = Path(__file__).resolve().parents[1] / "GNN" / "qualified-roles.json"
RELATIONS = {"count", "increment", "initialization", "related", "representation", "specialization", "update"}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key}")
        result[key] = value
    return result


def _load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=_unique)


def resolve(source, bridge, declared, rules):
    """Validate the entire mapping before looking up even one label."""
    if rules["schema"] != "active-inference-ontology/qualified-roles/v1":
        raise ValueError("unknown qualified roles schema")
    if rules["vocabulary"] != declared["source"]["sha256"]:
        raise ValueError("the vocabulary changed: review all roles")
    terms = {t["id"]: t for t in source["terms"]}
    if len(terms) != len(source["terms"]):
        raise ValueError("duplicate term ID")
    direct = ontology.gnn_declared_resolutions(source["terms"], declared)
    if direct != bridge["declared"] or len(direct) != len(declared["labels"]):
        raise ValueError("declared labels or source changed")
    missing = {key for key, value in direct.items() if value["status"] == "unresolved"}
    if set(rules["roles"]) != missing:
        raise ValueError(f"review role coverage: {sorted(missing ^ set(rules['roles']))}")
    spellings = {ontology.normalize_label(x) for t in source["terms"] for x in [t["term"], *t["aliases"]]}
    records = {}
    for label, original in sorted(direct.items()):
        role = rules["roles"].get(label)
        if label in missing:
            if ontology.normalize_label(label) in spellings:
                raise ValueError(f"ambiguous direct match for {label}")
            if not isinstance(role, dict) or set(role) != {"base", "role", "relation"}:
                raise ValueError(f"malformed role for {label}")
            if role["relation"] not in RELATIONS or not role["role"].strip():
                raise ValueError(f"invalid role for {label}")
            target = role["base"]
        else:
            target = original["id"]
        if target not in terms or terms[target]["status"] != "published":
            raise ValueError(f"unknown or unpublished base {target}")
        record = {
            "label": label, "releaseId": original["id"], "base": target,
            "kind": "qualified" if role else "direct",
            "key": "gnn:" + declared["source"]["release"] + ":" + label,
            "relation": role["relation"] if role else "direct",
            "role": role["role"] if role else terms[target]["term"],
        }
        axis = re.search(r"(Factor|Modality)([0-9]+)$", label)
        if axis:
            record["axis"] = axis.group(1).lower()
            record["index"] = int(axis.group(2))
        records[label] = record
    return records


def build():
    config = ontology.load_config()
    paths = ontology.configured_paths(config)
    source = _load(paths["source"])
    declared = _load(paths["gnn_declared_labels"])
    bridge = ontology.gnn_terms_document(source, config, paths)
    if not ontology.artifact_matches(paths["gnn_terms"], ontology.canonical_json(bridge)):
        raise ValueError("stale bridge")
    if hashlib.sha256(paths["export"].read_bytes()).hexdigest() != bridge["export"]["sha256"]:
        raise ValueError("stale export")
    rows = resolve(source, bridge, declared, _load(ROLES))
    return {
        "schema": "active-inference-ontology/qualified-annotations/v1",
        "vocabulary": declared["source"]["sha256"],
        "revision": declared["source"]["commit"],
        "bridge": hashlib.sha256(paths["gnn_terms"].read_bytes()).hexdigest(),
        "roles": hashlib.sha256(ROLES.read_bytes()).hexdigest(),
        "labels": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", nargs="?", help="Exact declared spelling. Omit to emit the entire index.")
    parser.add_argument("--check", action="store_true", help="Validate all inputs and print coverage only.")
    args = parser.parse_args()
    report = build()
    rows = report["labels"]
    if args.label is not None and args.label not in rows:
        parser.error(f"not declared: {args.label}")
    if args.check:
        direct = sum(r["kind"] == "direct" for r in rows.values())
        print(f"{len(rows)} declared = {direct} direct + {len(rows)-direct} qualified")
    else:
        print(json.dumps(report if args.label is None else rows[args.label], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
