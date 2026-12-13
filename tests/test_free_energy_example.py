"""Cross-check the three distinct functionals against small analytic cases."""

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

from scripts import free_energy_example as example

ROOT = Path(__file__).resolve().parents[1]
FAIR = (0.5, 0.5)
BIASED = (0.75, 0.25)
REVEAL = ((1, 0), (0, 1))


class FunctionalTests(unittest.TestCase):
    def test_consumer_crosswalk(self):
        report = json.loads(
            subprocess.check_output(
                [sys.executable, str(ROOT / "scripts/free_energy_example.py")], text=True
            )
        )
        self.assertEqual(report["gnn_revision"], "574a43ed25670d52e1e6c0a8418ab25cb2f47041")
        expected = {
            "VFE": ("term-variational-free-energy", "VariationalFreeEnergy"),
            "EFE": ("term-expected-free-energy", "ExpectedFreeEnergy"),
            "GFE": ("term-generalized-free-energy", None),
        }
        rows = report["functionals"]
        self.assertEqual(set(rows), set(expected))
        for symbol, (term_id, label) in expected.items():
            self.assertEqual(rows[symbol]["term_id"], term_id)
            self.assertEqual(rows[symbol]["pinned_label"], label)
        bridge = json.loads((ROOT / "GNN/act_inf_ontology_terms.json").read_text(encoding="utf-8"))
        self.assertNotIn("GeneralizedFreeEnergy", bridge["declared"])
        self.assertIsNone(bridge["declared"]["ExpectedFreeEnergyPerPolicy"]["id"])
        coordinates = bridge["terms"]["Generalized coordinates"]["id"]
        self.assertEqual(coordinates, "term-generalized-coordinates")
        self.assertNotEqual(coordinates, rows["GFE"]["term_id"])
        self.assertAlmostEqual(rows["VFE"]["nats"], math.log(2))
        self.assertAlmostEqual(rows["EFE"]["nats"], math.log(4 / 3) / 2)
        self.assertAlmostEqual(rows["GFE"]["nats"], 0.75 * math.log(3))

    def test_distinct_future_laws(self):
        observed = example.variational(FAIR, (0.25, 0.25))
        predictive = example.expected(FAIR, REVEAL, BIASED)
        matched = example.generalized(observed, FAIR, FAIR, REVEAL, BIASED)
        changed = example.generalized(observed, BIASED, FAIR, REVEAL, BIASED)
        self.assertAlmostEqual(matched, observed + predictive)
        self.assertNotAlmostEqual(changed, observed + predictive)
        self.assertGreater(example.variational(BIASED, (0.25, 0.25)), observed)

    def test_ambiguity_and_support(self):
        noisy = example.expected(FAIR, (FAIR, FAIR), BIASED)
        self.assertAlmostEqual(noisy - example.expected(FAIR, REVEAL, BIASED), math.log(2))
        self.assertEqual(example.expected((1, 0), REVEAL, (1, 0)), 0)
        self.assertEqual(example.expected(FAIR, REVEAL, (1, 0)), math.inf)
        self.assertEqual(example.generalized(0, FAIR, (1, 0), REVEAL, FAIR), math.inf)
        with self.assertRaises(ValueError):
            example.expected(FAIR, REVEAL, (0.0, -1.0))
        with self.assertRaises(ValueError):
            example.expected(FAIR, (FAIR,), FAIR)
        with self.assertRaises(ValueError):
            example.generalized(math.nan, FAIR, FAIR, REVEAL, BIASED)
