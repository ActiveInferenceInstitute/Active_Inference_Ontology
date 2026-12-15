#!/usr/bin/env python3
"""Build, validate, diff, and publish the Active Inference Ontology."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
import tomllib
from collections.abc import Iterable
from datetime import date
from importlib import metadata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "ontology.toml"
SOURCE_SCHEMA = "active-inference-ontology/source/v2"
EXPORT_SCHEMA = "active-inference-ontology/export/v2"
MANIFEST_SCHEMA = "active-inference-ontology/releases/v2"
DIFF_SCHEMA = "active-inference-ontology/diff/v2"
CSV_AUDIT_SCHEMA = "active-inference-ontology/csv-audit/v2"
GNN_TERMS_SCHEMA = "active-inference-ontology/gnn-terms/v1"
GNN_DECLARED_LABELS_SCHEMA = "active-inference-ontology/gnn-declared-labels/v1"
GNN_MATCH_RULE = (
    "casefold and remove every character outside [a-z0-9], then require exactly one "
    "ontology label (or alias) to normalize to the same key"
)
PINNED_JSONSCHEMA = "4.26.0"
SOURCE_COLUMNS = [
    "List",
    "Tag",
    "Term",
    "Proposed Definition 1",
    "Proposed Definition 2",
    "Correct Examples",
    "Incorrect Examples",
    "Connections",
]
ID_PATTERN = re.compile(r"^term-[a-z0-9]+(?:-[a-z0-9]+)*$")
RELEASE_PATTERN = re.compile(r"^v(0|[1-9][0-9]*)$")
HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
ARTIFACT_KINDS = {
    "source",
    "document",
    "package",
    "spreadsheet-export",
    "export",
    "site",
    "schema",
}
CURRENT_ARTIFACT_KINDS = {
    "source": "source",
    "export": "export",
    "csv_export": "spreadsheet-export",
    "site": "site",
    "source_schema": "schema",
    "export_schema": "schema",
    "manifest_schema": "schema",
}
VALIDATION_LISTS = (
    "allowed_lists",
    "allowed_tags",
    "required_tag_lists",
    "required_definition_lists",
    "statuses",
    "relation_types",
)


class OntologyError(Exception):
    """A user-correctable source, configuration, or artifact error."""


def normalize(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def normalize_label(value: str) -> str:
    """Normalize a vocabulary label for exact, case- and punctuation-insensitive matching."""

    return re.sub(r"[^a-z0-9]", "", value.casefold())


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def root_path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def display_path(path: Path) -> str:
    """Use a stable repository-relative path when possible."""

    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def safe_relative_path(value: Any, label: str) -> Path:
    """Resolve a manifest path while preventing traversal outside the repository."""

    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise OntologyError(f"{label} must be a non-empty relative path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise OntologyError(f"{label} must stay within the repository: {value!r}")
    resolved = resolve_path(ROOT / path)
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise OntologyError(f"{label} must stay within the repository: {value!r}") from exc
    return resolved


def resolve_path(path: Path) -> Path:
    try:
        return path.resolve()
    except (OSError, RuntimeError) as exc:
        raise OntologyError(f"cannot resolve path {path}: {exc}") from exc


def load_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            config = tomllib.load(handle)
    except FileNotFoundError as exc:
        raise OntologyError(f"missing configuration: {path}") from exc
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise OntologyError(f"invalid TOML configuration {path}: {exc}") from exc

    if type(config.get("schema_version")) is not int or config["schema_version"] != 2:
        raise OntologyError("ontology.toml must declare schema_version = 2")
    for section in ("paths", "release", "validation"):
        if not isinstance(config.get(section), dict):
            raise OntologyError(f"ontology.toml is missing [{section}]")
    for field in ("version", "label", "date"):
        value = config["release"].get(field)
        if not isinstance(value, str) or not value.strip():
            raise OntologyError(f"ontology.toml release.{field} must be a non-empty string")
    if not RELEASE_PATTERN.fullmatch(config["release"]["version"]):
        raise OntologyError("ontology.toml release.version must match v<integer>")
    if not is_iso_date(config["release"]["date"]):
        raise OntologyError("ontology.toml release.date must be YYYY-MM-DD")
    policy = config["validation"]
    for field in VALIDATION_LISTS:
        values = policy.get(field)
        if not isinstance(values, list) or not all(isinstance(value, str) and value.strip() for value in values):
            raise OntologyError(f"ontology.toml validation.{field} must be an array of non-empty strings")
        if len(set(values)) != len(values):
            raise OntologyError(f"ontology.toml validation.{field} contains duplicate entries")
    for field in ("required_tag_lists", "required_definition_lists"):
        if not set(policy[field]).issubset(policy["allowed_lists"]):
            raise OntologyError(f"ontology.toml validation.{field} must be a subset of allowed_lists")
    configured_paths(config)
    return config


def configured_paths(config: dict[str, Any]) -> dict[str, Path]:
    paths = {"gnn_terms_schema": "schemas/gnn-terms-v1.json", **config["paths"]}
    required = (
        *CURRENT_ARTIFACT_KINDS,
        "manifest",
        "gnn_terms",
        "gnn_declared_labels",
        "gnn_terms_schema",
    )
    missing = [key for key in required if not paths.get(key)]
    if missing:
        raise OntologyError("missing configured paths: " + ", ".join(missing))
    for key in required:
        if not isinstance(paths[key], str) or not paths[key].strip() or "\x00" in paths[key]:
            raise OntologyError(f"ontology.toml paths.{key} must be a non-empty path string")
    configured = {key: root_path(paths[key]) for key in required}
    seen: dict[Path, str] = {}
    for key, path in configured.items():
        resolved = resolve_path(path)
        if resolved in seen:
            raise OntologyError(f"ontology.toml paths.{key} and paths.{seen[resolved]} refer to the same file")
        seen[resolved] = key
    return configured


def is_iso_date(value: str) -> bool:
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def read_json(path: Path) -> dict[str, Any]:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise OntologyError(f"invalid JSON in {path}: duplicate object key {key!r}")
            result[key] = value
        return result

    def reject_constant(value: str) -> Any:
        raise OntologyError(f"invalid JSON in {path}: {value} is not a JSON value")

    try:
        with path.open(encoding="utf-8") as handle:
            value = json.load(handle, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except FileNotFoundError as exc:
        raise OntologyError(f"missing JSON file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise OntologyError(f"invalid JSON in {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise OntologyError(f"invalid UTF-8 in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise OntologyError(f"JSON root must be an object: {path}")
    return value


def write_atomic(path: Path, content: str, *, check: bool = False) -> bool:
    if check:
        return artifact_matches(path, content)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        temporary.replace(path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return True


def artifact_matches(path: Path, content: str) -> bool:
    try:
        return path.read_bytes() == content.encode("utf-8")
    except FileNotFoundError:
        return False


def read_csv(path: Path) -> list[dict[str, str]]:
    reader = None
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle, strict=True)
            fieldnames = reader.fieldnames or []
            if fieldnames != SOURCE_COLUMNS:
                raise OntologyError(
                    f"{path} must have exactly these columns: {', '.join(SOURCE_COLUMNS)}"
                )
            rows = []
            for line, row in enumerate(reader, start=2):
                if None in row:
                    raise OntologyError(f"{path}:{line}: extra unheaded columns")
                if any(row.get(key) is None for key in SOURCE_COLUMNS):
                    raise OntologyError(f"{path}:{line}: missing column value")
                rows.append({key: row.get(key, "") for key in SOURCE_COLUMNS})
            return rows
    except csv.Error as exc:
        line = reader.reader.line_num if reader is not None else 1
        raise OntologyError(f"{path}:{line}: malformed CSV: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise OntologyError(f"{path} is not valid UTF-8: {exc}") from exc
    except OSError as exc:
        raise OntologyError(f"cannot read CSV file {path}: {exc.strerror or exc}") from exc


def mention_relations(text: str, self_id: str, terms: list[dict[str, Any]]) -> list[dict[str, str]]:
    lower = text.casefold()
    found: set[str] = set()
    for term in terms:
        if term["id"] == self_id:
            continue
        label = term["term"]
        pattern = r"(?<![\w])" + re.escape(label.casefold()) + r"(?![\w])"
        if re.search(pattern, lower, flags=re.UNICODE):
            found.add(term["id"])
    return [
        {"target": target, "type": "mentions"}
        for target in sorted(found)
    ]


def source_from_csv(
    csv_path: Path,
    config: dict[str, Any],
    release_override: dict[str, str] | None = None,
) -> dict[str, Any]:
    rows = read_csv(csv_path)
    terms: list[dict[str, Any]] = []
    seen_labels: set[str] = set()
    seen_ids: set[str] = set()
    for line, row in enumerate(rows, start=2):
        label = normalize(row["Term"])
        if not label:
            raise OntologyError(f"{csv_path}:{line}: empty Term")
        key = label.casefold()
        term_id = "term-" + slugify(label)
        if not ID_PATTERN.fullmatch(term_id):
            raise OntologyError(f"{csv_path}:{line}: cannot generate a stable ID from Term {label!r}")
        if key in seen_labels:
            raise OntologyError(f"{csv_path}:{line}: duplicate term label {label!r}")
        if term_id in seen_ids:
            raise OntologyError(f"{csv_path}:{line}: duplicate generated id {term_id!r}")
        seen_labels.add(key)
        seen_ids.add(term_id)
        terms.append(
            {
                "id": term_id,
                "term": label,
                "aliases": [],
                "status": "published",
                "list": normalize(row["List"]),
                "tag": normalize(row["Tag"]) or None,
                "definitions": {
                    "primary": normalize(row["Proposed Definition 1"]) or None,
                    "secondary": normalize(row["Proposed Definition 2"]) or None,
                },
                "examples": {
                    "correct": normalize(row["Correct Examples"]) or None,
                    "incorrect": normalize(row["Incorrect Examples"]) or None,
                },
                "connectionsText": normalize(row["Connections"]) or None,
                "relations": [],
                "provenance": {
                    "sourceFile": csv_path.name,
                    "sourceRow": line,
                },
            }
        )

    for term in terms:
        if term["connectionsText"]:
            term["relations"] = mention_relations(
                term["connectionsText"], term["id"], terms
            )

    release = release_override or config["release"]
    return {
        "schema": SOURCE_SCHEMA,
        "release": {
            "version": str(release["version"]),
            "label": str(release["label"]),
            "date": str(release["date"]),
        },
        "terms": terms,
    }


def audit_csv(csv_path: Path) -> dict[str, Any]:
    """Return deterministic diagnostics without producing a source document."""

    report: dict[str, Any] = {
        "schema": CSV_AUDIT_SCHEMA,
        "path": display_path(csv_path),
        "valid": True,
        "rows": 0,
        "duplicateLabels": [],
        "generatedIdCollisions": [],
        "errors": [],
    }
    try:
        rows = read_csv(csv_path)
    except OntologyError as exc:
        report["valid"] = False
        report["errors"] = [str(exc)]
        return report

    labels: dict[str, list[dict[str, Any]]] = {}
    ids: dict[str, list[dict[str, Any]]] = {}
    for line, row in enumerate(rows, start=2):
        report["rows"] += 1
        label = normalize(row["Term"])
        if not label:
            report["errors"].append(f"{csv_path}:{line}: empty Term")
            continue
        label_record = {"row": line, "label": label}
        labels.setdefault(label.casefold(), []).append(label_record)
        generated_id = "term-" + slugify(label)
        if not ID_PATTERN.fullmatch(generated_id):
            report["errors"].append(f"{csv_path}:{line}: cannot generate a stable ID from Term {label!r}")
            continue
        ids.setdefault(generated_id, []).append(label_record)

    report["duplicateLabels"] = [
        {"normalized": key, "rows": value}
        for key, value in sorted(labels.items())
        if len(value) > 1
    ]
    report["generatedIdCollisions"] = [
        {"id": key, "rows": value}
        for key, value in sorted(ids.items())
        if len(value) > 1
    ]
    report["valid"] = not (
        report["errors"] or report["duplicateLabels"] or report["generatedIdCollisions"]
    )
    return report


def validate_source(
    source: Any, config: dict[str, Any], *, check_release: bool = True
) -> list[str]:
    errors: list[str] = []
    if not isinstance(source, dict):
        return ["source JSON root must be an object"]
    validation = config["validation"]
    if source.get("schema") != SOURCE_SCHEMA:
        errors.append(f"source schema must be {SOURCE_SCHEMA}")
    release = source.get("release")
    if not isinstance(release, dict):
        errors.append("source.release must be an object")
    else:
        for field in ("version", "label", "date"):
            if not isinstance(release.get(field), str) or not release[field].strip():
                errors.append(f"source.release.{field} must be a non-empty string")
        if isinstance(release.get("version"), str) and not RELEASE_PATTERN.fullmatch(release["version"]):
            errors.append("source.release.version must match v<integer>")
        if isinstance(release.get("date"), str) and not is_iso_date(release["date"]):
            errors.append("source.release.date must be YYYY-MM-DD")
        if check_release:
            for field in ("version", "label", "date"):
                if release.get(field) != config["release"][field]:
                    errors.append(f"source release {field} does not match ontology.toml")
    terms = source.get("terms")
    if not isinstance(terms, list) or not terms:
        return errors + ["source.terms must be a non-empty array"]

    ids: dict[str, int] = {}
    labels: dict[str, int] = {}
    aliases: dict[str, int] = {}
    allowed_lists = set(validation["allowed_lists"])
    allowed_tags = set(validation["allowed_tags"])
    allowed_statuses = set(validation["statuses"])
    allowed_relations = set(validation["relation_types"])
    required_tag_lists = set(validation["required_tag_lists"])
    required_definition_lists = set(validation["required_definition_lists"])
    for index, term in enumerate(terms, start=1):
        prefix = f"terms[{index}]"
        if not isinstance(term, dict):
            errors.append(f"{prefix} must be an object")
            continue
        term_id = term.get("id")
        if not isinstance(term_id, str) or not ID_PATTERN.fullmatch(term_id):
            errors.append(f"{prefix}.id is invalid")
        elif term_id in ids:
            errors.append(f"{prefix}.id duplicates terms[{ids[term_id]}]")
        else:
            ids[term_id] = index
        label = term.get("term")
        if not isinstance(label, str) or not normalize(label):
            errors.append(f"{prefix}.term must be a non-empty string")
            continue
        key = normalize(label).casefold()
        if key in labels:
            errors.append(f"{prefix}.term duplicates terms[{labels[key]}]")
        else:
            labels[key] = index
    for index, term in enumerate(terms, start=1):
        prefix = f"terms[{index}]"
        if not isinstance(term, dict):
            continue
        term_id = term.get("id")
        aliases_value = term.get("aliases")
        if not isinstance(aliases_value, list) or not all(
            isinstance(alias, str) and normalize(alias) for alias in aliases_value
        ):
            errors.append(f"{prefix}.aliases must be an array of non-empty strings")
        else:
            for alias in aliases_value:
                key = normalize(alias).casefold()
                if key in labels or key in aliases:
                    errors.append(f"{prefix}.aliases contains a duplicate label/alias")
                else:
                    aliases[key] = index
        status = term.get("status")
        if not isinstance(status, str) or status not in allowed_statuses:
            errors.append(f"{prefix}.status is not allowed: {status!r}")
        list_name = term.get("list")
        if not isinstance(list_name, str) or list_name not in allowed_lists:
            errors.append(f"{prefix}.list is not allowed: {list_name!r}")
        tag = term.get("tag")
        if "tag" not in term:
            errors.append(f"{prefix}.tag must be present (use null if unknown)")
        elif tag is not None and (not isinstance(tag, str) or tag not in allowed_tags):
            errors.append(f"{prefix}.tag is not allowed: {tag!r}")
        if isinstance(list_name, str) and list_name in required_tag_lists and not tag:
            errors.append(f"{prefix}.tag is required for list {list_name!r}")
        definitions = term.get("definitions")
        examples = term.get("examples")
        for section, values, fields in (
            ("definitions", definitions, ("primary", "secondary")),
            ("examples", examples, ("correct", "incorrect")),
        ):
            if not isinstance(values, dict):
                errors.append(f"{prefix}.{section} must be an object")
                continue
            for field in fields:
                value = values.get(field)
                location = f"{prefix}.{section}.{field}"
                if field not in values:
                    errors.append(f"{location} must be present (use null if unknown)")
                elif value is not None and not isinstance(value, str):
                    errors.append(f"{location} must be a string or null")
                elif (
                    field == fields[0] and isinstance(list_name, str)
                    and list_name in required_definition_lists and not normalize(value)
                ):
                    errors.append(f"{location} is required")
        connections = term.get("connectionsText")
        if "connectionsText" not in term:
            errors.append(f"{prefix}.connectionsText must be present (use null if unknown)")
        elif connections is not None and not isinstance(connections, str):
            errors.append(f"{prefix}.connectionsText must be a string or null")
        provenance = term.get("provenance")
        if not isinstance(provenance, dict):
            errors.append(f"{prefix}.provenance must be an object")
        else:
            filename = provenance.get("sourceFile")
            row = provenance.get("sourceRow")
            if not isinstance(filename, str) or not filename.strip():
                errors.append(f"{prefix}.provenance.sourceFile must be a non-empty string")
            if type(row) is not int or row < 2:
                errors.append(f"{prefix}.provenance.sourceRow must be an integer of at least 2")
        relations = term.get("relations")
        if not isinstance(relations, list):
            errors.append(f"{prefix}.relations must be an array")
            continue
        relation_keys: set[tuple[str, str]] = set()
        for rel_index, relation in enumerate(relations, start=1):
            rel_prefix = f"{prefix}.relations[{rel_index}]"
            if not isinstance(relation, dict):
                errors.append(f"{rel_prefix} must be an object")
                continue
            target = relation.get("target")
            relation_type = relation.get("type")
            if target == term_id:
                errors.append(f"{rel_prefix} cannot target its own term")
            if not isinstance(target, str) or not ID_PATTERN.fullmatch(target):
                errors.append(f"{rel_prefix}.target is invalid: {target!r}")
            elif target not in ids:
                errors.append(f"{rel_prefix}.target is unknown: {target!r}")
            if not isinstance(relation_type, str) or relation_type not in allowed_relations:
                errors.append(f"{rel_prefix}.type is not allowed: {relation_type!r}")
            relation_key = (str(target), str(relation_type))
            if relation_key in relation_keys:
                errors.append(f"{rel_prefix} duplicates a relation")
            relation_keys.add(relation_key)
    return errors


def validate_json_schemas(
    source: dict[str, Any],
    export: dict[str, Any] | None,
    manifest: dict[str, Any] | None,
    paths: dict[str, Path],
) -> list[str]:
    """Validate live documents against the repository's published schemas."""

    try:
        import jsonschema
    except ImportError:
        return [
            f"strict validation requires jsonschema=={PINNED_JSONSCHEMA}; "
            "install requirements-ci.txt"
        ]

    try:
        installed = metadata.version("jsonschema")
    except metadata.PackageNotFoundError:
        return [
            f"strict validation requires jsonschema=={PINNED_JSONSCHEMA}; "
            "install requirements-ci.txt"
        ]
    if installed != PINNED_JSONSCHEMA:
        return [
            f"strict validation requires jsonschema=={PINNED_JSONSCHEMA}; "
            f"found {installed}"
        ]

    errors: list[str] = []
    try:
        bridge = read_json(paths["gnn_terms"])
    except OntologyError as exc:
        bridge = None
        errors.append(str(exc))

    documents = [
        ("source", source, paths["source_schema"]),
        ("export", export, paths["export_schema"]),
        ("manifest", manifest, paths["manifest_schema"]),
        ("GNN terms", bridge, paths["gnn_terms_schema"]),
    ]
    valid_documents = set()
    for name, document, schema_path in documents:
        if document is None:
            continue
        try:
            schema = read_json(schema_path)
            validator = jsonschema.Draft202012Validator(
                schema, format_checker=jsonschema.FormatChecker()
            )
            validator.check_schema(schema)
            validation_errors = sorted(
                validator.iter_errors(document),
                key=lambda error: tuple(str(part) for part in error.absolute_path),
            )
            if not validation_errors:
                valid_documents.add(name)
            for error in validation_errors:
                location = "".join(
                    f"[{part}]" if isinstance(part, int) else f".{part}"
                    for part in error.absolute_path
                ).lstrip(".")
                errors.append(
                    f"{name} schema violation at {location or '<root>'}: {error.message}"
                )
        except OntologyError as exc:
            errors.append(str(exc))
        except Exception as exc:
            errors.append(f"invalid {name} schema {schema_path}: {exc}")
    if {"source", "export", "GNN terms"}.issubset(valid_documents):
        errors.extend(gnn_terms_contract_errors(bridge, source, export, paths))
    return errors


def build_export(source: dict[str, Any], config: dict[str, Any], source_path: Path) -> dict[str, Any]:
    errors = validate_source(source, config)
    if errors:
        raise OntologyError("source validation failed:\n- " + "\n- ".join(errors))
    terms = source["terms"]
    edges = []
    for term in terms:
        for relation in term["relations"]:
            edges.append(
                {
                    "source": term["id"],
                    "target": relation["target"],
                    "relation": relation["type"],
                }
            )
    edges.sort(key=lambda edge: (edge["source"], edge["target"], edge["relation"]))
    tags = sorted({term["tag"] for term in terms if term["tag"]})
    return {
        "schema": EXPORT_SCHEMA,
        "schemaVersion": "2.0",
        "release": source["release"],
        "source": {
            "path": display_path(source_path),
            "schema": source["schema"],
            "sha256": sha256(source_path),
        },
        "counts": {"terms": len(terms), "tags": len(tags), "edges": len(edges)},
        "tags": tags,
        "terms": terms,
        "graph": {
            "nodes": [
                {
                    "id": term["id"],
                    "label": term["term"],
                    "tag": term["tag"],
                    "status": term["status"],
                }
                for term in terms
            ],
            "edges": edges,
        },
    }


def csv_text(source: dict[str, Any]) -> str:
    from io import StringIO

    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=SOURCE_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for term in source["terms"]:
        writer.writerow(
            {
                "List": term["list"],
                "Tag": term["tag"] or "",
                "Term": term["term"],
                "Proposed Definition 1": term["definitions"]["primary"] or "",
                "Proposed Definition 2": term["definitions"]["secondary"] or "",
                "Correct Examples": term["examples"]["correct"] or "",
                "Incorrect Examples": term["examples"]["incorrect"] or "",
                "Connections": term["connectionsText"] or "",
            }
        )
    return output.getvalue()


def load_gnn_declared_labels(path: Path) -> dict[str, Any]:
    """Load the reviewed GNN vocabulary input and verify its recorded provenance."""

    document = read_json(path)
    if document.get("schema") != GNN_DECLARED_LABELS_SCHEMA:
        raise OntologyError(
            f"{display_path(path)} must declare schema {GNN_DECLARED_LABELS_SCHEMA}"
        )
    source = document.get("source")
    if not isinstance(source, dict):
        raise OntologyError(f"{display_path(path)} is missing the source provenance object")
    for field in ("repository", "commit", "path", "sha256"):
        if not isinstance(source.get(field), str) or not source[field].strip():
            raise OntologyError(f"{display_path(path)} source.{field} is required")
    if not HASH_PATTERN.fullmatch(source["sha256"]):
        raise OntologyError(f"{display_path(path)} source.sha256 must be a SHA-256 digest")
    labels = document.get("labels")
    if not isinstance(labels, list) or not labels:
        raise OntologyError(f"{display_path(path)} labels must be a non-empty array")
    seen: set[str] = set()
    for index, entry in enumerate(labels, start=1):
        if not isinstance(entry, dict):
            raise OntologyError(f"{display_path(path)} labels[{index}] must be an object")
        label = entry.get("label")
        if not isinstance(label, str) or not label.strip():
            raise OntologyError(f"{display_path(path)} labels[{index}].label is required")
        key = label.casefold()
        if key in seen:
            raise OntologyError(
                f"{display_path(path)} labels[{index}].label is duplicated: {label!r}"
            )
        seen.add(key)
        uri = entry.get("declaredUri")
        if uri is not None and (not isinstance(uri, str) or not uri.strip()):
            raise OntologyError(
                f"{display_path(path)} labels[{index}].declaredUri must be a string or null"
            )
    return document


def gnn_term_record(term: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": term["id"],
        "status": term["status"],
        "tag": term["tag"],
        "description": term["definitions"]["primary"],
    }


def gnn_declared_resolutions(
    terms: list[dict[str, Any]], declared_input: dict[str, Any]
) -> dict[str, Any]:
    normalized: dict[str, list[dict[str, Any]]] = {}
    for term in terms:
        for name in [term["term"], *term["aliases"]]:
            normalized.setdefault(normalize_label(name), []).append(term)

    declared = {}
    for entry in declared_input["labels"]:
        label = entry["label"]
        matches = normalized.get(normalize_label(label), [])
        if len(matches) == 1:
            match = matches[0]
            declared[label] = {
                "status": "resolved",
                "match": "normalized-label",
                "id": match["id"],
                "ontologyTerm": match["term"],
            }
        else:
            declared[label] = {"status": "unresolved", "match": None, "id": None, "ontologyTerm": None}
    return declared


def gnn_terms_contract_errors(
    bridge: dict[str, Any], source: dict[str, Any], export: dict[str, Any], paths: dict[str, Path]
) -> list[str]:
    """Check bridge identities and counts after shape validation."""
    errors = []
    if bridge["release"] != source["release"] or bridge["release"] != export["release"]:
        errors.append("GNN terms release does not match source and export")
    expected_source = {
        "path": display_path(paths["source"]),
        "schema": source["schema"],
        "sha256": sha256(paths["source"]),
    }
    if bridge["source"] != expected_source or bridge["source"] != export["source"]:
        errors.append("GNN terms source provenance does not match the source file and export")
    expected_export = {
        "path": display_path(paths["export"]),
        "schema": export["schema"],
        "schemaVersion": export["schemaVersion"],
        "sha256": sha256(paths["export"]),
    }
    if bridge["export"] != expected_export:
        errors.append("GNN terms export provenance does not match the export file")
    if bridge["matchRule"] != GNN_MATCH_RULE:
        errors.append("GNN terms matchRule does not match the documented rule")

    terms = bridge["terms"]
    declared = bridge["declared"]
    exported = {term["term"]: term for term in export["terms"]}
    exported_ids = {term["id"] for term in export["terms"]}
    if len(exported_ids) != len(export["terms"]):
        errors.append("GNN terms export contains duplicate term IDs")
    for container, labels in (("terms", terms), ("declared", declared), ("export", exported)):
        if len({label.casefold() for label in labels}) != len(labels):
            errors.append(f"GNN terms {container} contains casefold-colliding labels")
    if terms.keys() != exported.keys():
        errors.append("GNN terms canonical labels do not match the export")
    for label, record in terms.items():
        if record["id"] not in exported_ids:
            errors.append(f"GNN terms canonical label {label!r} has a dangling term ID: {record['id']!r}")
        elif label not in exported or record != gnn_term_record(exported[label]):
            errors.append(f"GNN terms canonical label {label!r} does not match the exported record")

    resolved = sum(record["status"] == "resolved" for record in declared.values())
    counts = bridge["counts"]
    if counts["terms"] != len(terms) or counts["terms"] != export["counts"]["terms"] or (
        counts["terms"] != len(export["terms"])
    ):
        errors.append("GNN terms counts.terms does not match the bridge and export term totals")
    for field, expected in (
        ("declaredLabels", len(declared)),
        ("resolvedDeclaredLabels", resolved),
        ("unresolvedDeclaredLabels", len(declared) - resolved),
    ):
        if counts[field] != expected:
            errors.append(f"GNN terms counts.{field} does not match the declared entries")

    try:
        reviewed = load_gnn_declared_labels(paths["gnn_declared_labels"])
    except OntologyError as exc:
        return [*errors, str(exc)]

    expected_declared = gnn_declared_resolutions(export["terms"], reviewed)
    if declared.keys() != expected_declared.keys():
        errors.append("GNN terms declared labels do not match the reviewed vocabulary")
    for label, record in declared.items():
        if record["status"] == "resolved" and record["id"] not in exported_ids:
            errors.append(f"GNN terms declared label {label!r} has a dangling term ID: {record['id']!r}")
        elif record != expected_declared.get(label):
            errors.append(f"GNN terms declared label {label!r} does not match export label resolution")
    return errors


def gnn_terms_document(
    source: dict[str, Any], config: dict[str, Any], paths: dict[str, Path]
) -> dict[str, Any]:
    """Build the deterministic GNN vocabulary bridge from the canonical source.

    The document is a projection of the release: every canonical label maps to its
    stable ID, and the labels declared by GNN's bundled vocabulary are resolved by
    normalized label equality only. Unmatched labels stay explicit and unresolved;
    no identifier is invented, and GNN's non-resolving `obo:` placeholder URIs are
    never used as mapping targets.
    """

    expected_export = canonical_json(build_export(source, config, paths["source"]))
    if not artifact_matches(paths["export"], expected_export):
        raise OntologyError(f"generated export is stale: {paths['export']}")

    declared_input = load_gnn_declared_labels(paths["gnn_declared_labels"])
    terms = source["terms"]
    vocabulary = {
        term["term"]: gnn_term_record(term)
        for term in sorted(terms, key=lambda term: term["term"].casefold())
    }
    declared = gnn_declared_resolutions(terms, declared_input)
    resolved = sum(entry["status"] == "resolved" for entry in declared.values())
    return {
        "schema": GNN_TERMS_SCHEMA,
        "generator": "scripts/ontology.py gnn-terms",
        "release": source["release"],
        "source": {
            "path": display_path(paths["source"]),
            "schema": source["schema"],
            "sha256": sha256(paths["source"]),
        },
        "export": {
            "path": display_path(paths["export"]),
            "schema": EXPORT_SCHEMA,
            "schemaVersion": "2.0",
            "sha256": hashlib.sha256(expected_export.encode("utf-8")).hexdigest(),
        },
        "matchRule": GNN_MATCH_RULE,
        "counts": {
            "terms": len(terms),
            "declaredLabels": len(declared_input["labels"]),
            "resolvedDeclaredLabels": resolved,
            "unresolvedDeclaredLabels": len(declared_input["labels"]) - resolved,
        },
        "notes": [
            "The audited GNN vocabulary declares `obo:ACTO_*` and `obo:TEMP_*` uri values. "
            "Those prefixes do not resolve (no ACTO ontology exists in the OBO Foundry, "
            "Bioregistry, or OLS) and are never used as mapping targets; this document maps "
            "labels to stable `term-*` IDs only.",
            "`declared` entries with status `unresolved` have no counterpart in the current "
            "ontology release; they require ontology curation or GNN-side model migration "
            "and are never guessed.",
        ],
        "terms": vocabulary,
        "declared": declared,
    }


def gnn_terms_text(
    source: dict[str, Any], config: dict[str, Any], paths: dict[str, Path]
) -> str:
    """Render the GNN vocabulary bridge as canonical deterministic JSON."""

    return canonical_json(gnn_terms_document(source, config, paths))


def site_text(export: dict[str, Any]) -> str:
    template = Path(__file__).with_name("ontology_site.html").read_text(encoding="utf-8")
    marker = "@@ONTOLOGY_DATA@@"
    if template.count(marker) != 1:
        raise OntologyError(f"ontology_site.html must contain exactly one {marker} marker")
    payload = json.dumps(export, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    # Keep HTML parser control sequences out of the embedded JSON script.
    return template.replace(marker, payload.replace("<", r"\u003c"))


def validate_manifest(
    manifest_path: Path, config: dict[str, Any], *, verify_hashes: bool = True,
    verify_current_hashes: bool = True,
) -> list[str]:
    try:
        manifest = read_json(manifest_path)
    except OntologyError as exc:
        return [str(exc)]
    return validate_manifest_document(
        manifest, config, verify_hashes=verify_hashes, verify_current_hashes=verify_current_hashes
    )


def validate_manifest_document(
    manifest: dict[str, Any], config: dict[str, Any], *, verify_hashes: bool = True,
    verify_current_hashes: bool = True,
) -> list[str]:
    errors: list[str] = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        errors.append(f"release manifest schema must be {MANIFEST_SCHEMA}")
    description = manifest.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append("release manifest description must be a non-empty string")
    current = manifest.get("currentRelease")
    if not isinstance(current, str) or not RELEASE_PATTERN.fullmatch(current):
        errors.append("release manifest currentRelease must match v<integer>")
    releases = manifest.get("releases")
    if not isinstance(releases, list) or not releases:
        return errors + ["release manifest releases must be a non-empty array"]
    versions: list[tuple[int, str]] = []
    seen_versions: set[str] = set()
    matches = [
        release for release in releases
        if isinstance(release, dict) and release.get("version") == current
    ]
    if len(matches) != 1:
        errors.append("currentRelease must identify exactly one release")
    current_statuses = 0
    current_artifacts: dict[Path, str] = {}
    for index, release in enumerate(releases, start=1):
        if not isinstance(release, dict):
            errors.append(f"releases[{index}] must be an object")
            continue
        version = release.get("version")
        prefix = f"release {version if version is not None else '<unknown>'}"
        if not isinstance(version, str) or not RELEASE_PATTERN.fullmatch(version):
            errors.append(f"{prefix}: version must match v<integer>")
        else:
            versions.append((len(version), version))
            if version in seen_versions:
                errors.append(f"{prefix}: duplicate release version")
            seen_versions.add(version)
        for field in ("label", "notes"):
            if not isinstance(release.get(field), str) or not normalize(release[field]):
                errors.append(f"{prefix}: {field} is required")
        release_date = release.get("date")
        if release_date is not None:
            if not isinstance(release_date, str) or not is_iso_date(release_date):
                errors.append(f"{prefix}: date must be YYYY-MM-DD or null")
        status = release.get("status")
        if not isinstance(status, str) or status not in {"current", "archived"}:
            errors.append(f"{prefix}: status must be current or archived")
        elif status == "current":
            current_statuses += 1
        if "sourceSchema" not in release or "exportSchema" not in release:
            errors.append(f"{prefix}: sourceSchema and exportSchema are required")
        elif status == "current":
            if release.get("sourceSchema") != SOURCE_SCHEMA:
                errors.append(f"{prefix}: sourceSchema does not match v2")
            if release.get("exportSchema") != EXPORT_SCHEMA:
                errors.append(f"{prefix}: exportSchema does not match v2")
        elif release.get("sourceSchema") is not None or release.get("exportSchema") is not None:
            errors.append(f"{prefix}: archived schema identifiers must be null")
        summary = release.get("validationSummary")
        if not isinstance(summary, dict):
            errors.append(f"{prefix}: validationSummary must be an object")
        else:
            summary_status = summary.get("status")
            if not isinstance(summary_status, str) or summary_status not in {"passed", "not-evaluated"}:
                errors.append(f"{prefix}: validationSummary.status is invalid")
            for field in ("termCount", "tagCount", "relationCount"):
                value = summary.get(field)
                if status == "current" and (type(value) is not int or value < 0):
                    errors.append(f"{prefix}: validationSummary.{field} must be a non-negative integer")
                elif status == "archived" and value is not None:
                    errors.append(f"{prefix}: archived validationSummary.{field} must be null")
            if status == "current" and summary_status != "passed":
                errors.append(f"{prefix}: current validationSummary.status must be passed")
            if status == "archived" and summary_status != "not-evaluated":
                errors.append(f"{prefix}: archived validationSummary.status must be not-evaluated")
        try:
            base = safe_relative_path(release.get("path"), f"{prefix}.path")
        except OntologyError as exc:
            errors.append(str(exc))
            base = None
        if base is not None and not base.is_dir():
            errors.append(f"{prefix}: path does not exist as a directory: {release.get('path')}")
        artifacts = release.get("artifacts")
        if not isinstance(artifacts, list):
            errors.append(f"{prefix}: artifacts must be an array")
            continue
        if not artifacts:
            errors.append(f"{prefix}: artifacts must not be empty")
        artifact_paths: set[Path] = set()
        for artifact in artifacts:
            if not isinstance(artifact, dict):
                errors.append(f"{prefix}: artifact must be an object")
                continue
            relative = artifact.get("path")
            kind = artifact.get("kind")
            if not isinstance(kind, str) or kind not in ARTIFACT_KINDS:
                errors.append(f"{prefix}: invalid artifact kind for {relative!r}")
            if not isinstance(relative, str) or not relative.strip() or "\x00" in relative:
                errors.append(f"{prefix}: artifact path is missing or invalid")
                continue
            relative_path = Path(relative)
            if relative_path.is_absolute() or ".." in relative_path.parts:
                errors.append(f"{prefix}: artifact path escapes release directory: {relative}")
                continue
            try:
                artifact_path = resolve_path(base / relative) if base is not None else None
            except OntologyError as exc:
                errors.append(str(exc))
                continue
            if artifact_path is not None and base is not None:
                try:
                    artifact_path.relative_to(base)
                except ValueError:
                    errors.append(f"{prefix}: artifact path escapes release directory: {relative}")
                    continue
            if artifact_path is None or not artifact_path.is_file():
                errors.append(f"{prefix}: missing artifact {relative}")
                continue
            if artifact_path in artifact_paths:
                errors.append(f"{prefix}: duplicate artifact path {relative}")
            artifact_paths.add(artifact_path)
            if version == current and isinstance(kind, str):
                current_artifacts[artifact_path] = kind
            expected = artifact.get("sha256")
            if not isinstance(expected, str) or not HASH_PATTERN.fullmatch(expected):
                errors.append(f"{prefix}: invalid hash for {relative}")
            elif (
                verify_hashes
                and (verify_current_hashes or version != current)
                and sha256(artifact_path) != expected
            ):
                errors.append(f"{prefix}: hash mismatch for {relative}")
    if versions and versions != sorted(versions):
        errors.append("release entries must be ordered numerically by version")
    if current_statuses != 1:
        errors.append("exactly one release must have status=current")
    if matches:
        current_entry = matches[0]
        if current_entry.get("status") != "current":
            errors.append("current release must have status=current")
        for field in ("version", "label", "date"):
            if current_entry.get(field) != config["release"][field]:
                errors.append(f"current release {field} does not match ontology.toml")
        paths = configured_paths(config)
        for key, kind in CURRENT_ARTIFACT_KINDS.items():
            path = paths[key]
            actual_kind = current_artifacts.get(resolve_path(path))
            if actual_kind is None:
                errors.append(f"current release is missing configured artifact {display_path(path)}")
            elif actual_kind != kind:
                errors.append(f"current release artifact {display_path(path)} must have kind {kind}")
    return errors


def quality_report(source: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    errors = validate_source(source, config)
    if errors:
        raise OntologyError("cannot report invalid source:\n- " + "\n- ".join(errors))
    terms_value = source.get("terms", [])
    terms = [term for term in terms_value if isinstance(term, dict)] if isinstance(terms_value, list) else []
    missing = {
        "tag": sum(term.get("tag") is None for term in terms),
        "primaryDefinition": sum(not normalize(term["definitions"]["primary"]) for term in terms),
        "correctExample": sum(not normalize(term["examples"]["correct"]) for term in terms),
        "incorrectExample": sum(not normalize(term["examples"]["incorrect"]) for term in terms),
        "connectionsText": sum(not normalize(term["connectionsText"]) for term in terms),
    }
    relation_count = sum(len(term.get("relations", [])) for term in terms)
    return {
        "termCount": len(terms),
        "tagCount": len({term.get("tag") for term in terms if term.get("tag")}),
        "relationCount": relation_count,
        "statuses": {
            status: sum(term.get("status") == status for term in terms)
            for status in config["validation"]["statuses"]
        },
        "missing": missing,
        "lists": {
            name: sum(term.get("list") == name for term in terms)
            for name in config["validation"]["allowed_lists"]
        },
    }


def schema_metadata_errors(paths: dict[str, Path]) -> list[str]:
    errors: list[str] = []
    for schema_key, schema_id in (
        ("source_schema", SOURCE_SCHEMA),
        ("export_schema", EXPORT_SCHEMA),
        ("manifest_schema", MANIFEST_SCHEMA),
        ("gnn_terms_schema", GNN_TERMS_SCHEMA),
    ):
        schema_path = paths[schema_key]
        try:
            schema = read_json(schema_path)
            if not schema.get("$id") or schema.get("title") is None:
                errors.append(f"schema metadata is incomplete: {schema_path}")
            properties = schema.get("properties")
            marker = properties.get("schema") if isinstance(properties, dict) else None
            if not isinstance(marker, dict) or marker.get("const") != schema_id:
                errors.append(f"schema identifier mismatch: {schema_path}")
        except OntologyError as exc:
            errors.append(str(exc))
    return errors


def generated_artifact_errors(
    source: dict[str, Any], config: dict[str, Any], paths: dict[str, Path]
) -> list[str]:
    expected_export = build_export(source, config, paths["source"])
    export_is_current = artifact_matches(paths["export"], canonical_json(expected_export))
    errors = [] if export_is_current else [f"generated export is stale: {paths['export']}"]
    errors.extend(
        f"generated {name} is stale: {paths[key]}"
        for key, name, content in (
            ("csv_export", "CSV", csv_text(source)),
            ("site", "site", site_text(expected_export)),
        )
        if not artifact_matches(paths[key], content)
    )
    if export_is_current:
        try:
            expected_gnn = gnn_terms_text(source, config, paths)
        except OntologyError as exc:
            errors.append(str(exc))
        else:
            if not artifact_matches(paths["gnn_terms"], expected_gnn):
                errors.append(f"generated GNN terms are stale: {paths['gnn_terms']}")
    return errors


def load_and_validate(
    config: dict[str, Any], *, strict: bool = False
) -> tuple[dict[str, Any], dict[str, Path], list[str]]:
    paths = configured_paths(config)
    source = read_json(paths["source"])
    source_errors = validate_source(source, config)
    source_is_valid = not source_errors
    source_errors.extend(schema_metadata_errors(paths))
    if source_is_valid:
        source_errors.extend(generated_artifact_errors(source, config, paths))
    manifest = None
    try:
        manifest = read_json(paths["manifest"])
        source_errors.extend(validate_manifest_document(manifest, config))
        releases = manifest.get("releases")
        if not isinstance(releases, list):
            raise OntologyError("release manifest releases must be an array")
        current_release = next(
            release for release in releases
            if isinstance(release, dict) and release.get("version") == manifest.get("currentRelease")
        )
        summary = current_release.get("validationSummary")
        if not isinstance(summary, dict):
            raise OntologyError("current release validationSummary must be an object")
        if not source_is_valid:
            raise OntologyError("source is invalid")
        expected_counts = quality_report(source, config)
        for field, expected in (
            ("termCount", expected_counts["termCount"]),
            ("tagCount", expected_counts["tagCount"]),
            ("relationCount", expected_counts["relationCount"]),
        ):
            for location, actual in (
                (f"current release {field}", current_release.get(field)),
                (
                    f"current release validationSummary.{field}",
                    summary.get(field),
                ),
            ):
                if type(actual) is not int or actual != expected:
                    source_errors.append(
                        f"{location} does not match source: {actual!r} != {expected!r}"
                    )
    except (OntologyError, KeyError, StopIteration) as exc:
        source_errors.append(f"cannot verify current release counts: {exc}")
    if strict:
        export = None
        try:
            export = read_json(paths["export"])
        except OntologyError as exc:
            source_errors.append(str(exc))
        source_errors.extend(validate_json_schemas(source, export, manifest, paths))
    return source, paths, source_errors


def migrate_command(args: argparse.Namespace, config: dict[str, Any]) -> int:
    csv_path = root_path(args.csv)
    output = root_path(args.output)
    release = {
        "version": args.version or config["release"]["version"],
        "label": args.label or config["release"]["label"],
        "date": args.date or config["release"]["date"],
    }
    source = source_from_csv(csv_path, config, release_override=release)
    errors = validate_source(source, config, check_release=False)
    if errors:
        raise OntologyError("migration validation failed:\n- " + "\n- ".join(errors))
    write_atomic(output, canonical_json(source), check=False)
    print(f"Wrote {display_path(output)}: {len(source['terms'])} terms")
    return 0


def build_command(config: dict[str, Any], *, check: bool = False) -> int:
    paths = configured_paths(config)
    source = read_json(paths["source"])
    errors = validate_source(source, config)
    if errors:
        raise OntologyError("source validation failed:\n- " + "\n- ".join(errors))
    export = canonical_json(build_export(source, config, paths["source"]))
    if not write_atomic(paths["export"], export, check=check):
        raise OntologyError(f"generated export is stale: {paths['export']}")
    print(f"{'Checked' if check else 'Wrote'} {display_path(paths['export'])}")
    return 0


def export_csv_command(config: dict[str, Any], *, check: bool = False) -> int:
    paths = configured_paths(config)
    source = read_json(paths["source"])
    errors = validate_source(source, config)
    if errors:
        raise OntologyError("source validation failed:\n- " + "\n- ".join(errors))
    if not write_atomic(paths["csv_export"], csv_text(source), check=check):
        raise OntologyError(f"generated CSV is stale: {paths['csv_export']}")
    print(f"{'Checked' if check else 'Wrote'} {display_path(paths['csv_export'])}")
    return 0


def site_command(config: dict[str, Any], *, check: bool = False) -> int:
    paths = configured_paths(config)
    source = read_json(paths["source"])
    errors = validate_source(source, config)
    if errors:
        raise OntologyError("source validation failed:\n- " + "\n- ".join(errors))
    export = build_export(source, config, paths["source"])
    if not write_atomic(paths["site"], site_text(export), check=check):
        raise OntologyError(f"generated site is stale: {paths['site']}")
    print(f"{'Checked' if check else 'Wrote'} {display_path(paths['site'])}")
    return 0


def gnn_terms_command(config: dict[str, Any], *, check: bool = False) -> int:
    paths = configured_paths(config)
    source = read_json(paths["source"])
    errors = validate_source(source, config)
    if errors:
        raise OntologyError("source validation failed:\n- " + "\n- ".join(errors))
    if not write_atomic(paths["gnn_terms"], gnn_terms_text(source, config, paths), check=check):
        raise OntologyError(f"generated GNN terms are stale: {paths['gnn_terms']}")
    print(f"{'Checked' if check else 'Wrote'} {display_path(paths['gnn_terms'])}")
    return 0


def validate_command(config: dict[str, Any], *, strict: bool = False) -> int:
    source, _, errors = load_and_validate(config, strict=strict)
    if errors:
        print("Ontology validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    report = quality_report(source, config)
    print(
        f"Ontology validation passed: {report['termCount']} terms, "
        f"{report['relationCount']} relations, {report['tagCount']} tags."
    )
    return 0


def schema_check_command(config: dict[str, Any]) -> int:
    paths = configured_paths(config)
    source = read_json(paths["source"])
    export = read_json(paths["export"])
    manifest = read_json(paths["manifest"])
    errors = validate_json_schemas(source, export, manifest, paths)
    if errors:
        print("JSON Schema validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("JSON Schema validation passed: source, export, release manifest, and GNN vocabulary bridge.")
    return 0


def audit_csv_command(csv_path: Path) -> int:
    report = audit_csv(csv_path)
    print(canonical_json(report), end="")
    return 0 if report["valid"] else 1


def report_command(config: dict[str, Any]) -> int:
    source, _, errors = load_and_validate(config)
    try:
        report = quality_report(source, config)
    except OntologyError:
        report = {}
    report["schema"] = SOURCE_SCHEMA
    report["release"] = source.get("release")
    report["errors"] = errors
    print(canonical_json(report), end="")
    return 1 if errors else 0


def comparable_term(term: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in term.items() if key != "provenance"}


def diff_command(old_path: Path, new_path: Path, config: dict[str, Any]) -> int:
    old = read_json(old_path)
    new = read_json(new_path)
    for label, source in (("old", old), ("new", new)):
        errors = validate_source(source, config, check_release=False)
        if errors:
            raise OntologyError(f"{label} source validation failed:\n- " + "\n- ".join(errors))
    old_terms = {term["id"]: term for term in old["terms"]}
    new_terms = {term["id"]: term for term in new["terms"]}
    added = sorted(set(new_terms) - set(old_terms))
    removed = sorted(set(old_terms) - set(new_terms))
    renamed = []
    case_only_renames = []
    alias_changes = []
    status_changes = []
    list_changes = []
    tag_changes = []
    relation_changes = []
    metadata_changes = []
    changed = []
    for term_id in sorted(set(old_terms) & set(new_terms)):
        before = old_terms[term_id]
        after = new_terms[term_id]
        if before["term"] != after["term"]:
            renamed.append({"id": term_id, "oldTerm": before["term"], "newTerm": after["term"]})
            if before["term"].casefold() == after["term"].casefold():
                case_only_renames.append(
                    {"id": term_id, "oldTerm": before["term"], "newTerm": after["term"]}
                )
        if before["aliases"] != after["aliases"]:
            alias_changes.append(
                {"id": term_id, "oldAliases": before["aliases"], "newAliases": after["aliases"]}
            )
        if before["status"] != after["status"]:
            status_changes.append(
                {"id": term_id, "oldStatus": before["status"], "newStatus": after["status"]}
            )
        if before["list"] != after["list"]:
            list_changes.append(
                {"id": term_id, "oldList": before["list"], "newList": after["list"]}
            )
        if before["tag"] != after["tag"]:
            tag_changes.append(
                {"id": term_id, "oldTag": before["tag"], "newTag": after["tag"]}
            )
        if before["relations"] != after["relations"]:
            relation_changes.append(
                {"id": term_id, "oldRelations": before["relations"], "newRelations": after["relations"]}
            )
        fields = sorted(
            key for key in comparable_term(before)
            if comparable_term(before).get(key) != comparable_term(after).get(key)
        )
        if fields:
            changed.append({"id": term_id, "fields": fields})
            metadata_fields = [
                field for field in fields if field not in {"term", "aliases", "status", "list", "tag", "relations"}
            ]
            if metadata_fields:
                metadata_changes.append({"id": term_id, "fields": metadata_fields})
    result = {
        "schema": DIFF_SCHEMA,
        "oldRelease": old["release"],
        "newRelease": new["release"],
        "addedIds": added,
        "removedIds": removed,
        "renamed": renamed,
        "caseOnlyRenames": case_only_renames,
        "aliasChanges": alias_changes,
        "statusChanges": status_changes,
        "listChanges": list_changes,
        "tagChanges": tag_changes,
        "relationChanges": relation_changes,
        "metadataChanges": metadata_changes,
        "changed": changed,
    }
    print(canonical_json(result), end="")
    return 0


def sync_manifest(config: dict[str, Any]) -> int:
    paths = configured_paths(config)
    manifest = read_json(paths["manifest"])
    # Current artifacts may have just been regenerated. Archived evidence may not.
    errors = validate_manifest_document(manifest, config, verify_current_hashes=False)
    source = read_json(paths["source"])
    source_errors = validate_source(source, config)
    errors.extend(source_errors)
    errors.extend(schema_metadata_errors(paths))
    if not source_errors:
        errors.extend(generated_artifact_errors(source, config, paths))
    if errors:
        raise OntologyError("manifest synchronization rejected:\n- " + "\n- ".join(errors))
    current = next(
        release for release in manifest["releases"]
        if release["version"] == manifest["currentRelease"]
    )
    base = safe_relative_path(current["path"], "current release path")
    for artifact in current["artifacts"]:
        artifact["sha256"] = sha256(base / artifact["path"])
    report = quality_report(source, config)
    current.update({field: report[field] for field in ("termCount", "tagCount", "relationCount")})
    current["sourceSchema"] = SOURCE_SCHEMA
    current["exportSchema"] = EXPORT_SCHEMA
    current["validationSummary"] = {
        "status": "passed",
        **{field: report[field] for field in ("termCount", "tagCount", "relationCount")},
    }
    write_atomic(paths["manifest"], canonical_json(manifest))
    print(f"Updated {display_path(paths['manifest'])}")
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="configuration file (default: ontology.toml)")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for command, description in (
        ("build", "generate the machine-readable JSON export"),
        ("export-csv", "generate the spreadsheet export"),
        ("site", "generate the standalone HTML browser"),
        ("gnn-terms", "generate the GNN vocabulary bridge"),
    ):
        sub.add_parser(command, help=description, description=description.capitalize() + ".").add_argument(
            "--check", action="store_true", help="check for byte-for-byte freshness without writing"
        )
    validate = sub.add_parser("validate", help="check source, generated artifacts, and release integrity")
    validate.add_argument("--strict", action="store_true", help="also check the published JSON Schemas")
    sub.add_parser("report", help="report quality metrics and integrity errors as JSON")
    sub.add_parser("schema-check", help="check JSON Schemas and the GNN vocabulary bridge contract")
    migrate = sub.add_parser("migrate-csv", help="convert a historical CSV to a structured source")
    migrate.add_argument("csv", type=Path)
    migrate.add_argument("--output", type=Path, required=True)
    migrate.add_argument("--version")
    migrate.add_argument("--label")
    migrate.add_argument("--date")
    audit = sub.add_parser("audit-csv", help="diagnose a historical CSV without writing source")
    audit.add_argument("csv", type=Path)
    diff = sub.add_parser("diff", help="compare two structured sources by stable term ID")
    diff.add_argument("old_source", type=Path)
    diff.add_argument("new_source", type=Path)
    sub.add_parser("sync-manifest", help="verify artifacts and update current release digests")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    parser = make_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        config = load_config(args.config)
        if args.command == "build":
            return build_command(config, check=args.check)
        if args.command == "validate":
            return validate_command(config, strict=args.strict)
        if args.command == "schema-check":
            return schema_check_command(config)
        if args.command == "report":
            return report_command(config)
        if args.command == "export-csv":
            return export_csv_command(config, check=args.check)
        if args.command == "site":
            return site_command(config, check=args.check)
        if args.command == "gnn-terms":
            return gnn_terms_command(config, check=args.check)
        if args.command == "migrate-csv":
            return migrate_command(args, config)
        if args.command == "audit-csv":
            return audit_csv_command(root_path(args.csv))
        if args.command == "diff":
            return diff_command(root_path(args.old_source), root_path(args.new_source), config)
        if args.command == "sync-manifest":
            return sync_manifest(config)
        parser.error(f"unknown command: {args.command}")
    except (OntologyError, OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
