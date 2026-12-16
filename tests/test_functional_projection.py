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


    def test_s1_fresh_draw_with_singleton_cells(self):
        # GNN reports index rows. The scorer takes normalized state rows.
        reports = ((Q(1, 2), Q(1, 6)), (Q(1, 3), Q(1, 3)), (Q(1, 6), Q(1, 2)))
        channel = tuple(zip(*reports))
        r = (Q(1, 4), Q(3, 4))
        b = r[::-1]
        q = (Q(1, 2), Q(1, 2))
        joint = tuple(prior * mass for prior, mass in zip(r, reports[0]))
        uniform = (Q(1, 3),) * 3
        # Exp(log(weight) + shift) normalizes exactly to weight/sum(weights).
        weights = (3, 2, 1)
        asymmetric = tuple(Q(weight, sum(weights)) for weight in weights)
        flip = tuple(row[::-1] for row in channel)
        inputs = dict(joint=joint, recognition=q, prediction=r, channel=channel,
                      candidate=r, preference=uniform, cells=(0, 1))

        # Independent expressions using the hand-calculated outcome masses.
        log = math.log
        f = log(4)
        fq = Q(3, 4) * log(6) + Q(1, 4) * log(2)
        h = log(2) / 2 + log(3) / 3 + log(6) / 6
        g = h + log(Q(3, 4)) / 4 + Q(5, 12) * log(Q(5, 4))
        k = log(3) / 2
        ga = h + log(Q(1, 2)) / 4 + Q(5, 12) * log(Q(5, 2))
        ja = h + Q(5, 12) * log(Q(5, 6)) + log(Q(3, 2)) / 4
        forward = (Q(1, 4), Q(1, 3), Q(5, 12))
        reverse = forward[::-1]
        for name, changes, vfe, efe, future, r_a, b_a in (
            ("predictive", {}, f, g, g, forward, forward),
            ("recognition only", {"recognition": b}, fq, g, g, forward, forward),
            ("candidate only", {"candidate": b}, f, g, g + k, forward, reverse),
            ("asymmetric predictive", {"preference": asymmetric}, f, ga, ga, forward, forward),
            ("asymmetric candidate", {"preference": asymmetric, "candidate": b},
             f, ga, ja + k, forward, reverse),
            ("relabeled", {"channel": flip, "preference": asymmetric[::-1], "candidate": b},
             f, ga, ja + k, reverse, forward),
            ("misaligned", {"channel": flip, "preference": asymmetric, "candidate": b},
             f, ja, ga + k, reverse, forward),
        ):
            with self.subTest(case=name):
                result = project(**{**inputs, **changes})
                for level in ("fine", "coarse"):
                    scored = result[level]
                    self.assertEqual(tuple(map(Q, scored["joint"])), (Q(1, 8), Q(1, 8)))
                    columns = tuple(zip(*scored["channel"]))
                    for key, masses in (("prediction", r_a), ("candidate", b_a)):
                        actual = tuple(
                            sum(Q(p) * Q(x) for p, x in zip(scored[key], column))
                            for column in columns
                        )
                        self.assertEqual(actual, masses)
                    for objective, score in (("VFE", vfe), ("EFE", efe), ("GFE", vfe + future)):
                        self.assertAlmostEqual(scored["nats"][objective], score, delta=1e-12)

        # A normalized transpose must fail the axis check, not the mass check.
        wrong_axes = tuple(tuple(mass / sum(row) for mass in row) for row in reports)
        bad_law = (Q(1, 2),) * 3
        sparse = ((1, 0, 0), (0, 1, 0))
        for changes, error in (
            ({"channel": wrong_axes}, "one row and one cell per state"),
            ({"channel": (bad_law, channel[1])}, "Invalid total mass"),
            ({"preference": bad_law}, "Invalid total mass"),
            ({"channel": sparse, "joint": (r[0], 0)}, "observed support"),
            ({"channel": sparse, "joint": (0, 0)}, "Invalid total mass"),
        ):
            with self.subTest(rejected=changes), self.assertRaisesRegex(ValueError, error):
                project(**{**inputs, **changes})
