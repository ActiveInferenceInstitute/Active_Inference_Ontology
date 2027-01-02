"""Compare a GEO_INFER annotation receipt with the local Ontology for one flat GNN model."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from scripts import model_bindings, qualified_gnn

REPOSITORY = "ActiveInferenceInstitute/Active_Inference_Ontology"
BRIDGE_SCHEMA = "active-inference-ontology/gnn-terms/v1"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _parse(data):
    def reject_constant(value):
        raise ValueError(f"non-finite JSON constant {value}")

    return json.loads(data, object_pairs_hook=qualified_gnn._unique, parse_constant=reject_constant)


def _check_receipt(receipt, bridge_data, model_data):
    _require(
        receipt["schema"] == "geo-infer-companion-links/v1", "expected a GEO companion receipt"
    )
    _require(receipt["numerical_interchange_checked"] is False, "expected an annotation receipt")
    for name in ("geo", "gnn"):
        source = receipt["source"][name]
        _require(source["clean"] is True, f"unclean {name} source")
        for key in ("revision", "tree"):
            _require(re.fullmatch("[a-f0-9]{40}", source[key]), f"invalid {name} {key}")
    _require(
        hashlib.sha256(model_data).hexdigest() == receipt["model_sha256"], "model digest mismatch"
    )
    pin = receipt["ontology"]
    _require(
        pin["repository"] == REPOSITORY and pin["path"] == "GNN/act_inf_ontology_terms.json",
        "unexpected ontology repository or path",
    )
    _require(re.fullmatch("[a-f0-9]{40}", pin["commit"]), "invalid ontology commit")
    _require(
        hashlib.sha256(bridge_data).hexdigest() == pin["sha256"], "pinned bridge digest mismatch"
    )
    bridge = _parse(bridge_data)
    _require(bridge["schema"] == BRIDGE_SCHEMA, "unsupported bridge schema")
    _require(
        isinstance(pin["release"], str)
        and pin["release"]
        and pin["release"] == bridge["release"]["version"],
        "bridge release mismatch",
    )
    for key in ("source", "export"):
        digest = pin[key + "Sha256"]
        _require(
            re.fullmatch("[a-f0-9]{64}", digest) and digest == bridge[key]["sha256"],
            f"bridge {key} digest mismatch",
        )
    return bridge


def _pinned_binding(bridge, label):
    declared = bridge["declared"][label]
    status, term, identifier = declared["status"], declared["ontologyTerm"], declared["id"]
    if status == "resolved":
        _require(isinstance(term, str) and term.strip(), f"{label}: invalid canonical term")
        entry = bridge["terms"][term]
        _require(
            isinstance(identifier, str)
            and identifier.startswith("term-")
            and entry["id"] == identifier
            and entry["status"] == "published",
            f"{label}: expected a published canonical term",
        )
    else:
        _require(
            status == "unresolved" and term is None and identifier is None,
            f"{label}: expected a null unresolved binding",
        )
    return {"id": identifier, "status": status, "term": term}


def _compare(receipt, bridge_data, model_data):
    bridge = _check_receipt(receipt, bridge_data, model_data)
    bound = model_bindings.bind([model_data], require_declared=True)
    variables = bound["models"][0]["variables"]
    annotations = receipt["annotations"]
    _require(
        isinstance(annotations, dict) and set(annotations) == {v["variable"] for v in variables},
        "receipt variables differ from the model",
    )
    counts = dict.fromkeys(("resolved", "unresolved", "not_declared", "bridge_unavailable"), 0)
    rows = {}
    for item in variables:
        variable, label = item["variable"], item["label"]
        _require(
            isinstance(annotations[variable], dict) and "term" in annotations[variable],
            f"{variable}: regenerate the GEO receipt with canonical term names",
        )
        pinned = _pinned_binding(bridge, label)
        _require(
            annotations[variable] == {"label": label, **pinned},
            f"{variable}: annotation differs from model or pinned bridge",
        )
        counts[pinned["status"]] += 1
        resolution = item["resolution"]
        direct = resolution["kind"] == "direct"
        local = {
            "id": resolution["releaseId"],
            "status": "resolved" if direct else "unresolved",
            "term": resolution["role"] if direct else None,
        }
        rows[variable] = {
            "label": label,
            "pinned": pinned,
            "local": local,
            "role": None if direct else resolution,
        }
    _require(
        receipt["counts"] == counts and all(type(n) is int for n in receipt["counts"].values()),
        "receipt identifier counts disagree with the model",
    )
    return {
        "schema": "active-inference-ontology/geo-annotation-comparison/v1",
        "reportedSource": {key: receipt["source"][key] for key in ("geo", "gnn")},
        "modelSha256": receipt["model_sha256"],
        "pinned": receipt["ontology"],
        "local": bound["resolver"],
        "annotations": rows,
        "changed": sorted(key for key, row in rows.items() if row["pinned"] != row["local"]),
    }


def compare(receipt_bytes, bridge_bytes, model_bytes):
    """Verify supplied bytes and compare direct bindings. Git identities are reported by GEO."""
    try:
        report = _compare(_parse(receipt_bytes), bridge_bytes, model_bytes)
    except (KeyError, TypeError) as exc:
        raise ValueError(f"missing or malformed annotation input: {exc}") from exc
    report["receiptSha256"] = hashlib.sha256(receipt_bytes).hexdigest()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "receipt", type=Path, help="GEO ontology.json including canonical term names"
    )
    parser.add_argument(
        "pinned_bridge", type=Path, help="Exact bridge bytes from the paired GNN checkout"
    )
    parser.add_argument("model", type=Path, help="Annotated .gnn.md file used by GEO")
    args = parser.parse_args()
    try:
        report = compare(
            args.receipt.read_bytes(), args.pinned_bridge.read_bytes(), args.model.read_bytes()
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
