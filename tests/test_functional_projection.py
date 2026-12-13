"""The sign of the GFE change depends on the observed recognition law."""

import json
import math
import unittest
from fractions import Fraction as Q

from scripts.functional_projection import project, report


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.inputs = dict(
            joint=(Q(1, 8), Q(3, 8), Q(1, 4)),
            recognition=(Q(1, 2), Q(1, 4), Q(1, 4)),
            prediction=(Q(1, 6), Q(1, 3), Q(1, 2)),
            channel=((1, 0), (0, 1), (Q(1, 3), Q(2, 3))),
            candidate=(Q(1, 4), Q(3, 4)),
            preference=(Q(1, 4), Q(3, 4)),
            cells=(0, 0, 1),
        )

    def test_latent_information_and_observed_residual_have_opposite_signs(self):
        r = project(**self.inputs)
        ambiguity = -Q(1, 3) * math.log(1 / 3) - Q(2, 3) * math.log(2 / 3)
        residual = 0.5 * math.log(8 / 3) + 0.25 * math.log(4 / 9)
        self.assertAlmostEqual(r["coarse_minus_fine"]["VFE"], -residual)
        self.assertAlmostEqual(r["coarse_minus_fine"]["EFE"], 0.5 * ambiguity)
        self.assertAlmostEqual(r["coarse_minus_fine"]["GFE"], 0.25 * ambiguity - residual)
        self.assertEqual(r["fine"]["candidate"], ["1/12", "1/6", "3/4"])
        self.assertEqual(r["coarse"]["channel"], [["1/3", "2/3"], ["1/3", "2/3"]])

    def test_terminal_support_and_zero_weights(self):
        self.inputs.update(joint=(0, Q(1, 2), 0), recognition=(0, 1, 0), candidate=(0, 1))
        r = project(**self.inputs)
        self.assertEqual(r["coarse_minus_fine"]["VFE"], 0)
        self.assertAlmostEqual(r["coarse_minus_fine"]["GFE"], 0)
        self.assertTrue(math.isfinite(r["fine"]["nats"]["GFE"]))

    def test_permuting_cell_indices_preserves_scores(self):
        p = project(**self.inputs)
        self.inputs.update(cells=(1, 1, 0), candidate=self.inputs["candidate"][::-1])
        r = project(**self.inputs)
        for level in ("fine", "coarse"):
            self.assertEqual(p[level]["nats"], r[level]["nats"])

    def test_bad_support_and_shape(self):
        for key, value in (
            ("recognition", (1, 0)),
            ("joint", (1, 0, 0)),
            ("joint", (1, 1, 1)),
            ("prediction", (0, Q(1, 2), Q(1, 2))),
            ("prediction", (0.5, 0.25, 0.25)),
            ("candidate", (False, 1)),
            ("channel", ((1,), (0, 1), (0, 1))),
            ("preference", (0, 1)),
            ("cells", (0, 0, 0)),
            ("cells", (1, -1, 0)),
            ("cells", (1, True, 0)),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                project(**{**self.inputs, key: value})

    def test_checkable_contract_and_both_directions(self):
        data = report()
        self.assertEqual(data["objectives"]["GFE"]["term_id"], "term-generalized-free-energy")
        self.assertIsNone(data["objectives"]["GFE"]["pinned_label"])
        self.assertEqual(data["objectives"]["EFE"]["pinned_label"], "ExpectedFreeEnergy")
        self.assertEqual(data["objectives"]["VFE"]["pinned_label"], "VariationalFreeEnergy")
        self.assertGreater(data["posterior"]["coarse_minus_fine"]["GFE"], 0)
        self.assertLess(data["uniform"]["coarse_minus_fine"]["GFE"], 0)
        self.assertAlmostEqual(data["posterior"]["fine"]["nats"]["VFE"], math.log(2))
        self.assertEqual(data, json.loads(json.dumps(data, allow_nan=False)))
