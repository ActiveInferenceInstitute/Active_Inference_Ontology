"""Check the portable exchange schema against the producer and damaged copies."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from scripts import formal_exchange, formal_exchange_diff, ontology


def _decode_exchange(data: bytes):
    """Keep token-level errors visible before validating the object."""
    def unique(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("duplicate object key")
        return values

    def reject(token):
        raise ValueError(f"noninteger JSON token: {token}")

    return json.loads(
        data.decode("utf-8"), object_pairs_hook=unique, parse_float=reject, parse_constant=reject
    )


class FormalExchangeSchemaTests(unittest.TestCase):
    schema_path = "schemas/formal-exchange-v1.json"

    @classmethod
    def setUpClass(cls):
        schema = ontology.read_json(ontology.ROOT / cls.schema_path)
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema, format_checker=FormatChecker())
        data = subprocess.check_output(
            [sys.executable, "-B", "-m", "scripts.formal_exchange"], cwd=ontology.ROOT
        )
        cls.document = _decode_exchange(data)
        cls.term = ("terms", next(iter(cls.document["terms"])))
        cls.case = ("examples", next(iter(cls.document["examples"])))

    def compare(self, candidate):
        """Review two snapshots, including invalid byte streams, without altering either."""
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder) / "old.json", Path(folder) / "new.json"
            original = json.dumps(self.document).encode()
            updated = candidate if isinstance(candidate, bytes) else json.dumps(candidate).encode()
            old.write_bytes(original)
            new.write_bytes(updated)
            try:
                return formal_exchange_diff.compare_snapshots(old, new)
            finally:
                self.assertEqual(old.read_bytes(), original)
                self.assertEqual(new.read_bytes(), updated)

    def test_emitted_exchange(self):
        self.assertNotIn(self.schema_path, self.document["owners_sha256"])
        self.validator.validate(self.document)
        for invalid in (
            b'{"term":{"label": "A", "label": "A"}}',
            b'{"future_steps": 1.0}',
            b'{"future_steps": 1e0}',
            b'{"future_steps": NaN}',
            b'{"future_steps": Infinity}',
            b'{"future_steps": -Infinity}',
            '{"future_steps": 1}'.encode("utf-16"),
        ):
            with self.subTest(raw=invalid), self.assertRaises(ValueError):
                _decode_exchange(invalid)

        self.assertEqual(self.compare(self.document)["classification"], "identical")
        raw = json.dumps(self.document).encode()
        for invalid in (
            raw.replace(b'"future_steps": 1', b'"future_steps": 1, "future_steps": 1'),
            raw.replace(b'"future_steps": 1', b'"future_steps": 1.0'),
            raw.replace(b'"future_steps": 1', b'"future_steps": 1e0'),
            raw.replace(b'"future_steps": 1', b'"future_steps": NaN'),
            raw.replace(b'"published"', b'"draft"', 1),
            raw + b"\xff",
            b" " * (256 * 1024) + raw,
        ):
            with self.subTest(prefix=invalid[:40]), self.assertRaises(ValueError):
                self.compare(invalid)

        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder) / "old", Path(folder) / "new"
            old.write_bytes(raw)
            cmd = [
                sys.executable,
                "-B",
                "-O",
                "-m",
                "scripts.formal_exchange_diff",
                "--fail-on-semantic-change",
                str(old),
                str(new),
            ]
            for data, status in (
                (raw, 0),
                (raw.replace(b'"Action": "term-action"', b'"Action": null'), 1),
                (b'{"x":0,"x":1}', 2),
            ):
                with self.subTest(status=status):
                    new.write_bytes(data)
                    result = subprocess.run(cmd, capture_output=True, cwd=ontology.ROOT)
                    self.assertEqual(result.returncode, status, result.stderr)
                    if status == 2:
                        self.assertFalse(result.stdout)
                        self.assertIn(b"duplicate", result.stderr)
                    else:
                        expected = json.dumps(self.compare(data), sort_keys=True, indent=2) + "\n"
                        self.assertEqual(result.stdout.decode(), expected)

    def test_ordered_batch_reuses_only_validated_baseline_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            old, same, changed, source = (Path(folder) / name for name in ("old", "same", "changed", "source"))
            raw = json.dumps(self.document).encode()
            old.write_bytes(raw)
            same.write_bytes(raw)
            candidate = deepcopy(self.document)
            candidate["gnn"]["declared"]["Action"] = None
            candidate["terms"]["term-likelihood"]["aliases"].append("Another alias")
            changed.write_bytes(json.dumps(candidate).encode())
            candidate = deepcopy(self.document)
            candidate["gnn"]["revision"] = "1" * 40
            source.write_bytes(json.dumps(candidate).encode())
            paths = [same, changed, source, changed, old]
            expected = [formal_exchange_diff.compare_snapshots(old, path) for path in paths]
            with patch.object(formal_exchange_diff, "_validate", wraps=formal_exchange_diff._validate) as validate:
                reports = formal_exchange_diff.compare_candidates(old, paths)
            # Baseline once, both reads of the changed path and one source change.
            self.assertEqual(validate.call_count, 4)
            self.assertEqual(reports, expected)
            self.assertEqual(
                [report["classification"] for report in reports],
                ["identical", "semantic", "source-only", "semantic", "identical"],
            )
            reports[1]["terms"]["changed"]["term-likelihood"]["aliases"]["before"].append("local")
            self.assertEqual(reports[3], expected[3])
            same.write_bytes(changed.read_bytes())
            self.assertEqual(formal_exchange_diff.compare_candidates(old, [same]), [expected[1]])
            with self.assertRaisesRegex(ValueError, "at least one"):
                formal_exchange_diff.compare_candidates(old, [])
            old.write_bytes(b'{"x": 1, "x": 1}')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                formal_exchange_diff.compare_snapshots(old, old)

    def test_batch_cli_fails_as_a_unit(self):
        with tempfile.TemporaryDirectory() as folder:
            old, changed, last = (Path(folder) / name for name in ("old", "changed", "last"))
            raw = json.dumps(self.document).encode()
            old.write_bytes(raw)
            changed.write_bytes(raw.replace(b'"Action": "term-action"', b'"Action": null'))
            last.write_bytes(raw + b"\n")
            cmd = [
                sys.executable, "-B", "-m", "scripts.formal_exchange_diff",
                "--fail-on-semantic-change", str(old), str(changed), str(last),
            ]
            result = subprocess.run(cmd, cwd=ontology.ROOT, capture_output=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(result.stdout), [self.compare(p.read_bytes()) for p in (changed, last)])
            last.write_bytes(raw[:-1])
            result = subprocess.run(cmd, cwd=ontology.ROOT, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(str(last), result.stderr.decode())
            self.assertEqual(result.stdout, b"")

    def test_schema_leaves_the_selection_and_arithmetic_to_replay(self):
        data = deepcopy(self.document)
        data["owners_sha256"] = {"models/input.json": "a" * 64}
        data["terms"] = {"term-example": next(iter(data["terms"].values()))}
        data["gnn"]["declared"] = {"A": None, "AnotherLabel": "term-outside-selection", "lower-case": None}
        case = next(iter(data["examples"].values()))
        data["examples"] = {"another-model": case}
        case["inputs"]["preference"] = ["1/10", "9/10"]
        case["posterior_gain"]["mean_kl"] = {"ratio": "13/10", "denominator": 1_000_000}
        # A consumer may impose a length limit on an otherwise valid ratio.
        case["costs"]["fine"]["VFE"]["ratio"] = "1" * 7_401
        self.validator.validate(data)

        with self.assertRaisesRegex(ValueError, "7400"):
            self.compare(data)

    def reject(self, path, *values):
        """Replace one field at a time, using ... to remove a required field."""
        for value in values:
            with self.subTest(path=path, value=value):
                data = deepcopy(self.document)
                record = data
                for key in path[:-1]:
                    record = record[key]
                if value is ...:
                    del record[path[-1]]
                else:
                    record[path[-1]] = value
                self.assertFalse(self.validator.is_valid(data))

    def test_closed_records(self):
        gain = (*self.case, "posterior_gain")
        costs = (*self.case, "costs")
        for path, field in (
            ((), "schema"),
            (("release",), "label"),
            (("gnn",), "declared"),
            (("convention",), "lift"),
            (self.term, "aliases"),
            ((*self.term, "definitions"), "secondary"),
            (self.case, "inputs"),
            ((*self.case, "inputs"), "grouping"),
            (gain, "reports"),
            ((*gain, "reports", 0), "posterior"),
            (costs, "coarse_minus_fine"),
            ((*costs, "components"), "state_kl_loss"),
            ((*costs, "coarse"), "GFE"),
            ((*costs, "fine", "VFE"), "ratio"),
        ):
            self.reject((*path, field), ...)
            self.reject((*path, "unexpected"), True)

    def test_metadata_and_bindings(self):
        self.reject(("schema",), formal_exchange.SCHEMA + "0")
        self.reject(("release", "version"), "v01", "v1\n")
        self.reject(("release", "date"), "2025-02-29")

        # Python's default \S agrees with str.strip(). Check that the pattern
        # also works when the regex engine restricts shorthand classes to ASCII.
        nonblank = re.compile(self.validator.schema["$defs"]["text"]["pattern"], re.ASCII)
        for label in ("", " ", "\u001c", "\u0085", "\u2007\u2028\u3000", "\ufeff", "\u0085A\n"):
            with self.subTest(label=label):
                expected = bool(label.strip())
                self.assertEqual(bool(nonblank.search(label)), expected)
                data = deepcopy(self.document)
                data["release"]["label"] = label
                self.assertEqual(self.validator.is_valid(data), expected)

        digest = "a" * 64
        self.reject(("owners_sha256",), {}, {"../file": digest}, {"file": digest + "\n"})
        self.reject(("gnn", "revision"), "a" * 39, "a" * 40 + "\n")
        self.reject(("gnn", "vocabulary_sha256"), digest.upper(), digest[:-1])
        self.reject(("gnn", "declared"), {}, {"": None}, {" \n": None}, {"Label": "term-id\n"}, {"Label": False})
        term = self.document["terms"][self.term[-1]]
        self.reject(("terms",), {}, {"term-bad\n": term})
        self.reject((*self.term, "term"), " ")
        self.reject((*self.term, "status"), "draft")
        self.reject((*self.term, "aliases"), [" "], ["Same", "Same"])
        self.reject((*self.term, "definitions", "primary"), False)
        self.reject(("convention", "channel_axes"), ["report", "state"])
        self.reject(("convention", "policy_mass"), 1)
        self.reject(("convention", "future_steps"), True, 2)
        self.reject(("examples",), {})

        data = deepcopy(self.document)
        data["owners_sha256"] = {"models/input.json": "a" * 64}
        data["gnn"]["revision"] = "b" * 40
        data["release"]["label"] = "New release label"
        review = self.compare(data)
        self.assertEqual(review["classification"], "source-only")
        self.assertEqual(review["sources"]["owners_sha256"]["added"], data["owners_sha256"])
        self.assertIn("revision", review["sources"]["gnn"])
        self.assertIn("label", review["sources"]["release"])

        data["terms"]["term-new"] = data["terms"].pop("term-policy")
        data["terms"]["term-likelihood"]["definitions"]["secondary"] = "Updated definition"
        labels = data["gnn"]["declared"]
        del labels["ExpectedFreeEnergyPerPolicy"]
        labels["NewLabel"] = None
        labels["Action"] = None
        review = self.compare(data)
        self.assertEqual(review["classification"], "semantic")
        self.assertIn("revision", review["sources"]["gnn"])
        self.assertEqual(review["terms"]["added"], ["term-new"])
        self.assertEqual(review["terms"]["removed"], ["term-policy"])
        fields = review["terms"]["changed"]["term-likelihood"]
        self.assertEqual(set(fields["definitions"]), {"secondary"})
        self.assertEqual(
            review["gnn_declared"],
            {
                "added": {"NewLabel": None},
                "removed": {"ExpectedFreeEnergyPerPolicy": None},
                "changed": {"Action": {"before": "term-action", "after": None}},
            },
        )

        data["release"]["date"] = "2025-02-29"
        with self.assertRaisesRegex(ValueError, "release.date"):
            self.compare(data)

    def test_exact_inputs_and_posteriors(self):
        inputs = (*self.case, "inputs")
        self.reject((*inputs, "joint"), [], [0.5], ["2"], ["0/2"], ["01"], ["1/01"])
        self.reject((*inputs, "candidate", 0), "+1", "-1/2", "1.0", "1/0", "1/1", "1/2\n")
        self.reject((*inputs, "preference", 0), "0")
        self.reject((*inputs, "channel"), [], [[]], ["1"], [[True]])
        self.reject((*inputs, "grouping", 0, 0), None)
        reports = (*self.case, "posterior_gain", "reports")
        self.reject(reports, [])
        self.reject((*reports, 0), {"mass": "0", "posterior": ["1"]}, {"mass": "1", "posterior": None})
        self.reject((*reports, 0), {"mass": "1", "posterior": []}, {"mass": "1", "posterior": [1]})

        data = deepcopy(self.document)
        data["examples"]["another"] = data["examples"].pop("null-cell")
        case = data["examples"]["overlap-blind"]
        case["inputs"]["preference"] = ["1/3", "2/3"]
        case["posterior_gain"]["reports"][1]["posterior"] = ["1", "0"]
        self.assertEqual(
            self.compare(data)["examples"],
            {
                "added": ["another"],
                "removed": ["null-cell"],
                "changed": {"overlap-blind": {"inputs": ["preference"], "reports": [1]}},
            },
        )
        for key, invalid in (
            ("prediction", ["1/2", "1"]),
            ("grouping", [["1"]]),
            ("channel", [["1"], ["1"]]),
            ("recognition", ["1/2"]),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                broken = deepcopy(data)
                broken["examples"]["overlap-blind"]["inputs"][key] = invalid
                self.compare(broken)

    def test_exact_certificates(self):
        gain = (*self.case, "posterior_gain", "mean_kl")
        self.reject((*gain, "denominator"), True, 0, -1, 1.5, 1_000_001, "1")
        self.reject((*gain, "ratio"), 1, "0", "-2", "1.5", "1/0", "2/1", "01", "1\n", "1/2\n")
        self.reject((*self.case, "costs", "components", "observed_kl"), 0.0)
        self.reject((*self.case, "costs", "coarse_minus_fine", "EFE", "ratio"), "0")

        for x, y, a, b in product(range(1, 10), repeat=4):
            self.assertEqual(formal_exchange_diff._equal_powers(x, a, y, b), x**b == y**a)
        data = deepcopy(self.document)
        data["terms"]["term-likelihood"]["aliases"].reverse()
        case = data["examples"]["overlap-blind"]
        case["inputs"]["preference"][0] = "2/4"
        case["posterior_gain"]["reports"][0]["mass"] = "2/4"
        case["posterior_gain"]["mean_kl"] = {"ratio": "2/2", "denominator": 1_000_000}
        gfe = case["costs"]["coarse_minus_fine"]["GFE"]
        gfe.update(ratio="8", denominator=3)  # log(8)/3 = log(4)/2
        self.assertEqual(self.compare(data)["classification"], "encoding-only")

        gfe["ratio"] = f"{8 * 10**20 + 1}/{10**20}"
        case["posterior_gain"]["mean_kl"]["ratio"] = "2"
        case["costs"]["components"]["state_kl_loss"]["ratio"] = "9" * 7400
        review = self.compare(data)
        self.assertEqual(review["classification"], "semantic")
        scores = review["examples"]["changed"]["overlap-blind"]["scores"]
        self.assertEqual(
            set(scores),
            {
                "coarse_minus_fine.GFE",
                "posterior_gain.mean_kl",
                "components.state_kl_loss",
            },
        )
        self.assertEqual(scores["coarse_minus_fine.GFE"]["after"], gfe)
