"""Compare a working vocabulary with the validated release. Emit proposals, never edit inputs."""

import argparse
import hashlib
import json
import unicodedata
from collections import defaultdict
from pathlib import Path

from scripts import ontology
from scripts.qualified_gnn import _load, build


def clean(text):
    if text is None:
        return ""
    if not isinstance(text, str):
        raise ValueError("expected text")
    return " ".join(unicodedata.normalize("NFKC", text).split())


def label(text):
    return clean(text).casefold()


def fingerprint(name, definition):
    return hashlib.sha256(json.dumps([name, definition or ""], ensure_ascii=False).encode()).hexdigest()


def compare(work, release, previous=None):
    """All group decisions are explicit. New ambiguities and mismatched pins fail closed."""
    source = {t["id"]: t for t in release["terms"]}
    if len(source) != len(release["terms"]):
        raise ValueError("duplicate release ID")
    by_label = defaultdict(list)
    for key, term in source.items():
        by_label[label(term["term"])].append(key)
    by_row, grouped = {}, defaultdict(list)
    for row in work["rows"]:
        rid = row["row"]
        if not isinstance(rid, str) or not rid.strip() or rid in by_row:
            raise ValueError(f"invalid or repeated row ID {rid}")
        by_row[rid] = row
        grouped[label(row["label"])].append(rid)
    bindings = {}
    for decision in work.get("decisions", []):
        target = decision["id"]
        ids = [decision["preferred"], *decision["companions"]]
        if target not in source or not decision.get("reason", "").strip():
            raise ValueError("unknown target or missing rationale")
        name = label(source[target]["term"])
        if not name or by_label[name] != [target] or set(ids) != set(grouped[name]):
            raise ValueError(f"review changed group for {target}")
        for i, rid in enumerate(ids):
            if rid in bindings:
                raise ValueError(f"overlapping decision for {rid}")
            bindings[rid] = (target, "companion" if i else "preferred")
    previous = previous or {"rows": {}}
    rows, matched = {}, set()
    for rid, record in sorted(by_row.items()):
        spelling = record["label"]
        key = label(spelling)
        candidates = by_label[key] if key else []
        if rid in bindings:
            target, match = bindings[rid]
        elif not key:
            target, match = None, "blank"
        elif not candidates:
            target, match = None, "working-only"
        elif len(grouped[key]) != 1 or len(candidates) != 1:
            target, match = None, "ambiguous"
        else:
            target = candidates[0]
            match = "exact" if spelling == source[target]["term"] else "normalized"
        current = fingerprint(spelling, record.get("primary"))
        term = source.get(target)
        check, upstream = "unmatched", None
        if term:
            matched.add(target)
            primary = term["definitions"]["primary"]
            upstream = fingerprint(term["term"], primary)
            a, b = clean(record.get("primary")), clean(primary)
            if a and b:
                check = "same" if a == b else "different"
            else:
                check = "working-only" if a else "release-only" if b else "both-empty"
        before = previous["rows"].get(rid)
        direction = "new"
        if before:
            if (before["id"], before["match"]) != (target, match):
                direction = "review-identity"
            else:
                left = current != before["working"]
                right = upstream != before["release"]
                direction = ("conflict" if right else "working-proposal") if left else (
                    "release-proposal" if right else "unchanged"
                )
        rows[rid] = dict(id=target, match=match, definition=check, working=current,
                         release=upstream, direction=direction)
    return {
        "rows": rows,
        "releaseOnly": sorted(set(source) - matched),
        "removedRows": sorted(set(previous["rows"]) - set(rows)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("working", type=Path)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    gnn = build()
    source = ontology.configured_paths(ontology.load_config())["source"]
    result = compare(_load(args.working), _load(source), _load(args.previous) if args.previous else None)
    result["bridge"] = gnn["bridge"]
    result["source"] = hashlib.sha256(source.read_bytes()).hexdigest()
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
