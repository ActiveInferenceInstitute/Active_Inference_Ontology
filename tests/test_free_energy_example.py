"""Cross-check the three distinct functionals against small analytic cases."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
from decimal import Inexact, localcontext
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from scripts import free_energy_example as example

ROOT = Path(__file__).resolve().parents[1]
FAIR = (0.5, 0.5)
BIASED = (0.75, 0.25)
REVEAL = ((1, 0), (0, 1))


def _vfe_from_counts(counts, joint):
    """For q_i = n_i/N, combine the powers in exp(-N F) exactly."""
    total = sum(counts)
    product = math.prod(
        (Fraction(mass) * total / count) ** count
        for count, mass in zip(counts, joint, strict=True)
        if count
    )
    # Subtract one before converting to float, retaining a near tie.
    return -math.log1p(float(product - 1)) / total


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

    def test_crosswalk_checks_reviewed_labels(self):
        target = "GNN/act_inf_ontology_terms.json"
        with tempfile.TemporaryDirectory() as work, patch.object(example, "ROOT", Path(work)):
            for name in ("ontology.json", ".github/gnn-pin.json", "GNN/declared-labels.json"):
                path = Path(work) / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            for change in ("extra", "missing", "mismatch", "null"):
                data = json.loads((ROOT / target).read_bytes())
                labels = data["declared"]
                if change == "extra":
                    labels["GeneralizedFreeEnergy"] = {
                        "status": "resolved",
                        "id": "term-generalized-free-energy",
                        "ontologyTerm": "Generalized Free Energy",
                    }
                elif change == "missing":
                    del labels["VariationalFreeEnergy"]
                elif change == "mismatch":
                    labels["VariationalFreeEnergy"]["ontologyTerm"] = "Expected Free Energy"
                else:
                    labels["ExpectedFreeEnergy"] = None
                (Path(work) / target).write_text(json.dumps(data), encoding="utf-8")
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "labels|binding"):
                    example.report()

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

    def test_support_survives_underflow(self):
        u = math.ulp(0.0)
        channel = ((1.0, u), (1.0, 0.0))
        preference = (1.0, 0.0)
        for states in (FAIR, (u, 1.0)):
            with self.subTest(states=states):
                self.assertEqual(example.expected(states, channel, preference), math.inf)
                self.assertEqual(example.generalized(0, states, FAIR, channel, preference), math.inf)

        # A positive rational can be smaller than any positive binary64
        # value. Converting it first would destroy both support and the log.
        r = Fraction(1, 2**1076)
        self.assertEqual(float(r), 0)
        self.assertEqual(example.expected((r, 1 - r), ((1 - r, r), (1, 0)), preference), math.inf)
        self.assertAlmostEqual(example.variational((1,), (r,)), 1076 * math.log(2), places=12)

        # Only the candidate reaches future outcomes in GFE.
        inactive = (0.0, 1.0)
        self.assertEqual(example.expected(inactive, channel, preference), 0.0)
        self.assertAlmostEqual(
            example.generalized(0, inactive, FAIR, channel, preference),
            math.log(2),
            delta=math.ulp(math.log(2)),
        )
        self.assertEqual(example.variational(inactive, inactive), 0.0)
        self.assertEqual(example.variational((u, 1.0), inactive), math.inf)
        self.assertEqual(example.variational(FAIR, (0.0, 0.0)), math.inf)
        with self.assertRaises(ValueError):
            example.expected(inactive, ((0.0, 0.0), (1.0, 0.0)), preference)

    def test_subnormal_finite_costs(self):
        u = math.ulp(0.0)
        channel = ((1.0, u), (1.0, 0.0))
        # The rare outcome contributes (u/2) log(1/2) to risk and
        # -(u/2) log(u) to ambiguity. Only their sum is rounded here.
        cost = u * ((-math.log(2) - math.log(u)) / 2)
        self.assertEqual(example.expected(FAIR, channel, (1.0, u)), cost)
        self.assertEqual(example.generalized(0, FAIR, FAIR, channel, (1.0, u)), cost)

        # Each weighted log rounds separately to +/-u, but the sum is u log(2).
        bulk = math.nextafter(1.0, 0.0)
        self.assertEqual(example.variational((bulk, u, 2 * u), (bulk, 2 * u, u)), u)
        self.assertAlmostEqual(
            example.variational((1.0,), (u,)), -math.log(u), delta=math.ulp(math.log(u))
        )

    def test_quadratic_cost_at_a_near_tie(self):
        d = 2**-52
        shifted = (0.5 - d, 0.5 + d)
        cost = -0.5 * math.log1p(-4 * d * d)
        self.assertGreater(cost, 0)
        with localcontext() as context:
            context.prec = 6
            context.traps[Inexact] = True
            self.assertEqual(example.variational(FAIR, shifted), cost)
            self.assertEqual(example.expected(FAIR, REVEAL, shifted), cost)
            self.assertEqual(example.generalized(0, FAIR, shifted, REVEAL, FAIR), cost)

    def test_rounded_belief_keeps_its_mass(self):
        # This near-unit input passes validation. Its raw log sum is signed.
        q = math.nextafter(1.0, 0.0)
        cost = q * math.log1p(q - 1.0)
        self.assertAlmostEqual(example.variational((q,), (1.0,)), cost, delta=math.ulp(cost))

    def test_rounded_input_vfe_is_accepted_by_gfe(self):
        q = (0.187499999999, 0.8125)
        observed = example.variational(q, (0.1875, 0.8125))
        self.assertLess(observed, -1e-12)
        self.assertEqual(example.generalized(observed, FAIR, FAIR, REVEAL, FAIR), observed)
        with self.assertRaisesRegex(ValueError, "observed-data cost"):
            example.generalized(-1.01e-12, FAIR, FAIR, REVEAL, FAIR)

    def test_vfe_against_exact_products(self):
        d = math.ulp(0.5)
        for counts, joint in (
            ((1, 3), (0.25 + d, 0.75 - d)),
            ((1, 2, 1), (0.25 - d, 0.5 + 3 * d, 0.25 - 2 * d)),
            ((0, 1, 3), (d, 0.25 - d, 0.75)),
            ((1, 1), (0.5, math.nextafter(0.5, 0.0))),
            ((1,), (math.nextafter(1.0, 0.0),)),
            ((1, 3), (0.125, 0.375)),
        ):
            with self.subTest(counts=counts, joint=joint):
                belief = tuple(n / sum(counts) for n in counts)
                cost = _vfe_from_counts(counts, joint)
                self.assertGreater(cost, 0)
                self.assertAlmostEqual(
                    example.variational(belief, joint), cost, delta=2 * math.ulp(cost)
                )
