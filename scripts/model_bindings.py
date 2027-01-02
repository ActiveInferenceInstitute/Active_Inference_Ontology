"""Bind flat GNN variables to reviewed labels, preserving roles and gaps."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from scripts import qualified_gnn

# Model symbols may be Greek. Keep vocabulary keys on the ASCII label grammar.
_VARIABLE = r"\w+"
_LABEL = r"[a-zA-Z_][a-zA-Z_0-9]*"
_DECLARATION = re.compile(rf"({_VARIABLE})\s*\[([^\[\]]+)\]")
_BINDING = re.compile(rf"({_VARIABLE})\s*=\s*({_LABEL})")
_SECTIONS = {"StateSpaceBlock": _DECLARATION, "ActInfOntologyAnnotation": _BINDING}


def _blocks(document):
    """Read the two required flat sections. Reject partial or duplicate parses."""
    result = {}
    section = None
    for line, raw in enumerate(document.decode("utf-8-sig").splitlines(), 1):
        stripped = raw.strip()
        if re.fullmatch(r"-{3,}", stripped):
            raise ValueError(f"expected one model without front matter on line {line}")
        if stripped.startswith(("```", "~~~")):
            raise ValueError(f"fenced blocks outside the flat profile on line {line}")
        if stripped.startswith("## "):
            section = stripped[3:].strip()
            if section in _SECTIONS:
                if section in result:
                    raise ValueError(f"duplicate {section}")
                result[section] = {}
            continue
        content = stripped.partition("#")[0].strip()
        if section not in _SECTIONS or not content:
            continue
        match = _SECTIONS[section].fullmatch(content)
        if not match or not match[1].isidentifier() or not match[2].strip():
            raise ValueError(f"invalid {section} on line {line}")
        symbol = match[1]
        if symbol in result[section]:
            raise ValueError(f"duplicate {symbol} in {section}")
        result[section][symbol] = match[2].strip()
    if result.keys() != _SECTIONS.keys() or not result["StateSpaceBlock"]:
        raise ValueError("expected declarations and one annotation section")
    return result["StateSpaceBlock"], result["ActInfOntologyAnnotation"]


def _model(document, labels):
    declarations, bindings = _blocks(document)
    extra = bindings.keys() - declarations.keys()
    if extra:
        raise ValueError(f"undeclared variable {sorted(extra)[0]}")
    rows = []
    for name, spec in declarations.items():
        label = bindings.get(name)
        record = labels.get(label)
        kind = record["kind"] if record else "missing" if label is None else "undeclared"
        rows.append({"variable": name, "spec": spec, "label": label, "kind": kind,
                     "resolution": record})
    return {"sha256": hashlib.sha256(document).hexdigest(), "variables": rows}


def bind(documents, *, vocabulary=None, require_declared=False):
    """Check the release bridge once, then bind a sequence of byte strings."""
    report = qualified_gnn.build()
    labels = report.pop("labels")
    if vocabulary is not None and hashlib.sha256(vocabulary).hexdigest() != report["vocabulary"]:
        raise ValueError("GNN vocabulary differs from reviewed bytes")
    models = [_model(document, labels) for document in documents]
    if not models:
        raise ValueError("no models to bind")
    if require_declared:
        for model in models:
            for row in model["variables"]:
                if row["resolution"] is None:
                    raise ValueError(f"{row['kind']} label for {row['variable']}")
    return {
        "schema": "active-inference-ontology/model-bindings/v1",
        "resolver": report,
        "vocabularyChecked": vocabulary is not None,
        "models": models,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path, nargs="+")
    parser.add_argument("--vocabulary", type=Path, help="Compare the parser vocabulary byte for byte.")
    parser.add_argument("--require-declared", action="store_true", help="Reject missing or unknown labels.")
    args = parser.parse_args()
    try:
        result = bind((path.read_bytes() for path in args.models),
                      vocabulary=args.vocabulary.read_bytes() if args.vocabulary else None,
                      require_declared=args.require_declared)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
