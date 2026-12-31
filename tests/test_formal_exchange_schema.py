"""Check the portable exchange schema against the producer and damaged copies."""

import unittest
from copy import deepcopy

from jsonschema import Draft202012Validator, FormatChecker

from scripts import formal_exchange, ontology


class FormalExchangeSchemaTests(unittest.TestCase):
    schema_path = "schemas/formal-exchange-v1.json"

    @classmethod
    def setUpClass(cls):
        schema = ontology.read_json(ontology.ROOT / cls.schema_path)
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema, format_checker=FormatChecker())
        cls.document = formal_exchange.exchange()
        cls.term = ("terms", next(iter(cls.document["terms"])))
        cls.case = ("examples", next(iter(cls.document["examples"])))

    def test_emitted_exchange(self):
        self.assertNotIn(self.schema_path, self.document["owners_sha256"])
        self.validator.validate(self.document)

    def test_schema_leaves_the_selection_and_arithmetic_to_replay(self):
        data = deepcopy(self.document)
        data["owners_sha256"] = {"models/input.json": "a" * 64}
        data["terms"] = {"term-example": next(iter(data["terms"].values()))}
        data["gnn"]["declared"] = {"A": None, "AnotherLabel": "term-outside-selection", "lower-case": None}
        case = next(iter(data["examples"].values()))
        data["examples"] = {"another-model": case}
        case["inputs"]["preference"] = ["1/10", "9/10"]
        case["posterior_gain"]["mean_kl"] = {"ratio": "13/10", "denominator": 1_000_000}
        self.validator.validate(data)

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
        self.reject(("release", "label"), " ")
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

    def test_exact_certificates(self):
        gain = (*self.case, "posterior_gain", "mean_kl")
        self.reject((*gain, "denominator"), True, 0, -1, 1.5, 1_000_001, "1")
        self.reject((*gain, "ratio"), 1, "0", "-2", "1.5", "1/0", "2/1", "01", "1\n", "1/2\n")
        self.reject((*self.case, "costs", "components", "observed_kl"), 0.0)
        self.reject((*self.case, "costs", "coarse_minus_fine", "EFE", "ratio"), "0")
