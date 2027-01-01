"""Compare local v1 formal exchanges against a baseline without running a producer."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

_LIMIT = 256 * 1024
_RATIO_LIMIT = 7400
_SCHEMA = Path(__file__).resolve().parents[1] / "schemas/formal-exchange-v1.json"
_VALIDATOR = Draft202012Validator(
    json.loads(_SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker()
)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def _reject_number(_):
    raise ValueError("only integer JSON number tokens are allowed")


def _rational(text, limit=_RATIO_LIMIT):
    """The schema has checked the digit grammar. Parse even long ratios exactly."""
    if len(text) > limit:
        raise ValueError(f"rational token exceeds {limit} characters")
    top, _, bottom = text.partition("/")
    # Decimal from a digit string is exact, independent of the active precision
    # and of Python's process-wide limit on decimal string to int conversions.
    return Fraction(int(Decimal(top)), int(Decimal(bottom or "1")))


def _law(row, width, *, joint=False, limit=16):
    if len(row) != width or width > 16:
        raise ValueError("inconsistent or oversized probability vector")
    values = tuple(_rational(token, limit) for token in row)
    total = sum(values)
    if total <= 0 or total > 1 or (not joint and total != 1):
        raise ValueError("invalid probability total")
    return values


def _case(case):
    """Validate shapes and supports, retaining the supplied results for review."""
    raw = case["inputs"]
    states = len(raw["prediction"])
    reports = len(raw["preference"])
    cells = len(raw["candidate"])
    inputs = {
        "joint": _law(raw["joint"], states, joint=True),
        "recognition": _law(raw["recognition"], states),
        "prediction": _law(raw["prediction"], states),
        "preference": _law(raw["preference"], reports),
        "candidate": _law(raw["candidate"], cells),
    }
    for key, width in (("channel", reports), ("grouping", cells)):
        if len(raw[key]) != states:
            raise ValueError(f"{key} needs one row per state")
        inputs[key] = tuple(_law(row, width) for row in raw[key])
    if any(q and not j for q, j in zip(inputs["recognition"], inputs["joint"], strict=True)):
        raise ValueError("recognition outside observed support")
    for i, weight in enumerate(inputs["candidate"]):
        if weight and not any(
            p and inputs["grouping"][s][i] for s, p in enumerate(inputs["prediction"])
        ):
            raise ValueError("candidate outside predicted support")

    gain = case["posterior_gain"]
    rows = gain["reports"]
    masses = _law([row["mass"] for row in rows], reports, limit=_RATIO_LIMIT)
    posteriors = tuple(
        (mass, _law(row["posterior"], states, limit=_RATIO_LIMIT) if mass else None)
        for mass, row in zip(masses, rows, strict=True)
    )
    scores = {
        f"{group}.{key}": score
        for group, block in case["costs"].items()
        for key, score in block.items()
    }
    scores["posterior_gain.mean_kl"] = gain["mean_kl"]
    for score in scores.values():
        if len(score["ratio"]) > _RATIO_LIMIT:
            raise ValueError(f"score ratio exceeds {_RATIO_LIMIT} characters")
    return inputs, posteriors, scores


def _validate(raw: bytes):
    if len(raw) > _LIMIT:
        raise ValueError("exchange exceeds 256 KiB")
    doc = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique,
        parse_float=_reject_number,
        parse_constant=_reject_number,
    )
    # JSON escapes may introduce unpaired surrogates even after strict UTF-8 decoding.
    json.dumps(doc, ensure_ascii=False).encode("utf-8")
    error = next(_VALIDATOR.iter_errors(doc), None)
    if error:
        raise ValueError(f"invalid v1 exchange at {error.json_path}: {error.validator}")
    for term in doc["terms"].values():
        term["aliases"].sort()
    for name, case in doc["examples"].items():
        try:
            doc["examples"][name] = _case(case)
        except ValueError as exc:
            raise ValueError(f"invalid example {name!r}: {exc}") from exc
    return doc


@dataclass(frozen=True, slots=True)
class _Snapshot:
    raw: bytes
    sha256: str
    document: dict


def _read(path: Path, baseline: _Snapshot | None = None) -> _Snapshot:
    """Always read this file. Only exact bytes can reuse a validated document."""
    try:
        if not path.is_file():
            raise ValueError("expected a regular file")
        with path.open("rb") as stream:
            raw = stream.read(_LIMIT + 1)
        if baseline is not None and raw == baseline.raw:
            return baseline
        return _Snapshot(raw, hashlib.sha256(raw).hexdigest(), _validate(raw))
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _equal_powers(x: int, a: int, y: int, b: int) -> bool:
    """Test x**b == y**a for positive integers without large cross powers."""
    while b:
        if a < b:
            x, a, y, b = y, b, x, a
        q, r = divmod(a, b)
        # Equality requires y**q to divide x, since a = q*b + r.
        # Stop before constructing a divisor larger than the input bit budget.
        if q * (y.bit_length() - 1) >= x.bit_length():
            return False
        quotient, remainder = divmod(x, y**q)
        if remainder:
            return False
        x, a, y, b = y, b, quotient, r
    return y == 1


def _same_score(left, right):
    """Compare log(ratio)/denominator using reduced rational numerators and denominators."""
    x, y = _rational(left["ratio"]), _rational(right["ratio"])
    a, b = left["denominator"], right["denominator"]
    return _equal_powers(x.numerator, a, y.numerator, b) and _equal_powers(
        x.denominator, a, y.denominator, b
    )


def _pair(before, after):
    # Repeated changes can refer to the same baseline alias list or score.
    # Keep the returned reports independent if one consumer edits its copy.
    return {"before": deepcopy(before), "after": after}


def _fields(before, after):
    return {key: _pair(value, after[key]) for key, value in before.items() if value != after[key]}


def _term(before, after):
    changes = _fields(before, after)
    if "definitions" in changes:
        changes["definitions"] = _fields(before["definitions"], after["definitions"])
    return changes


def _example(before, after):
    inputs, reports, scores = before
    new_inputs, new_reports, new_scores = after
    changes = {}
    if inputs != new_inputs:
        changes["inputs"] = sorted(key for key in inputs if inputs[key] != new_inputs[key])
    if reports != new_reports:
        changes["reports"] = [
            i
            for i in range(max(len(reports), len(new_reports)))
            if reports[i : i + 1] != new_reports[i : i + 1]
        ]
    changed = {
        key: _pair(score, new_scores[key])
        for key, score in scores.items()
        if score != new_scores[key] and not _same_score(score, new_scores[key])
    }
    if changed:
        changes["scores"] = changed
    return changes


def _delta(before, after, compare=None):
    added = sorted(after.keys() - before.keys())
    removed = sorted(before.keys() - after.keys())
    if compare is None:
        # Scalar bindings retain their values, including unresolved labels.
        compare = _pair
        added = {key: after[key] for key in added}
        removed = {key: before[key] for key in removed}
    changed = {
        key: change
        for key in sorted(before.keys() & after.keys())
        if before[key] != after[key] and (change := compare(before[key], after[key]))
    }
    return {"added": added, "removed": removed, "changed": changed}


def _compare(before: _Snapshot, after: _Snapshot) -> dict:
    old, new = before.document, after.document
    terms = _delta(old["terms"], new["terms"], _term)
    examples = _delta(old["examples"], new["examples"], _example)
    labels = _delta(old["gnn"]["declared"], new["gnn"]["declared"])
    owners = _delta(old["owners_sha256"], new["owners_sha256"])
    release = _fields(old["release"], new["release"])
    gnn = {
        key: _pair(old["gnn"][key], new["gnn"][key])
        for key in ("revision", "vocabulary_sha256")
        if old["gnn"][key] != new["gnn"][key]
    }
    if any(any(section.values()) for section in (terms, examples, labels)):
        kind = "semantic"
    elif release or gnn or any(owners.values()):
        kind = "source-only"
    elif before.raw != after.raw:
        kind = "encoding-only"
    else:
        kind = "identical"
    return {
        "classification": kind,
        "sha256": _pair(before.sha256, after.sha256),
        "terms": terms,
        "gnn_declared": labels,
        "examples": examples,
        "sources": {"owners_sha256": owners, "release": release, "gnn": gnn},
    }


def compare_candidates(before: Path, candidates: Sequence[Path]) -> list[dict]:
    """Review files in order against one baseline captured for this call.

    Read each candidate separately, including repeated paths. A failed read or
    validation aborts the batch. No file or validation cache survives the call.
    """
    if not candidates:
        raise ValueError("at least one candidate is required")
    baseline = _read(before)
    return [_compare(baseline, _read(path, baseline)) for path in candidates]


def compare_snapshots(before: Path, after: Path) -> dict:
    """Return a deterministic value-level review. No source checkout is needed."""
    return compare_candidates(before, [after])[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument(
        "after", type=Path, nargs="+", help="candidate file(s), reviewed in argument order"
    )
    parser.add_argument(
        "--fail-on-semantic-change", action="store_true", help="exit 1 for payload changes"
    )
    args = parser.parse_args(argv)
    try:
        reports = compare_candidates(args.before, args.after)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    result = reports[0] if len(reports) == 1 else reports
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(
        args.fail_on_semantic_change and any(r["classification"] == "semantic" for r in reports)
    )


if __name__ == "__main__":
    raise SystemExit(main())
