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
        self.assertEqual(report["gnn_revision"], "fe5f9cc0d717e71e3855e0029843da4cc98ef3d4")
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
        self.assertLess(changed, observed + predictive)
        # Under a revealing sensor, the geometric mean minimizes the future term.
        roots = tuple(math.sqrt(x * y) for x, y in zip(FAIR, BIASED))
        normalizer = math.fsum(roots)
        optimum = tuple(x / normalizer for x in roots)
        best = example.generalized(observed, optimum, FAIR, REVEAL, BIASED)
        self.assertAlmostEqual(best, observed - 2 * math.log(normalizer))
        self.assertLess(best, changed)
        # An uninformative sensor leaves only the extra state divergence.
        blind = (FAIR, FAIR)
        shifted = example.generalized(observed, BIASED, FAIR, blind, BIASED)
        baseline = observed + example.expected(FAIR, blind, BIASED)
        self.assertGreater(shifted, baseline)
        self.assertAlmostEqual(shifted - baseline, example.variational(BIASED, FAIR))
        self.assertGreater(example.variational(BIASED, (0.25, 0.25)), observed)

    def test_ambiguity_and_support(self):
        # A square, asymmetric sensor exposes transposition mistakes.
        sensor = ((0.9, 0.2), (0.1, 0.8))
        with self.assertRaises(ValueError):
            example.expected(FAIR, sensor, BIASED)
        by_state = tuple(zip(*sensor))
        joint = (0.45, 0.1)
        self.assertAlmostEqual(example.variational((9 / 11, 2 / 11), joint), -math.log(0.55))
        risk = example.variational((0.55, 0.45), BIASED)
        entropy = -sum(p * math.log(p) for row in by_state for p in row) / 2
        self.assertAlmostEqual(example.expected(FAIR, by_state, BIASED), risk + entropy)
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
