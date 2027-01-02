"""Independent checks of the aggregation, sensor integral and checker bounds."""

import unittest
from fractions import Fraction as Q
from itertools import product
from math import comb, factorial

from scripts.experiment_design import design, replay
from scripts.trace_approximation import bound, grid, midpoint
from scripts.trace_equivalence import Model, compare, examples


class ApproximationTests(unittest.TestCase):
    def test_sharp_last_step_and_unreachable_error(self):
        certain = Model((1,), {("a", "0"): ((1,),), ("a", "1"): ((0,),)})
        error = Model((1,), {("a", "0"): ((Q(3, 4),),), ("a", "1"): ((Q(1, 4),),)})
        for h in range(5):
            b = bound(error, certain, (0,), h)
            self.assertEqual(b.initial, 0)
            self.assertEqual(b.local, Q(1, 4))
            self.assertEqual(b.uniform, 1 - Q(3, 4) ** h)
            self.assertEqual(b.refined, design(error, certain, h).feedback)
            self.assertEqual(b.uniform, b.refined)
        off = Model((1, 0), {("a", "0"): ((1, 0), (0, 0)), ("a", "1"): ((0, 0), (0, 1))})
        self.assertEqual(bound(off, certain, (0, 0), 3).uniform, 1)
        self.assertEqual(bound(off, certain, (0, 0), 3).refined, 0)

    def test_match_protects_mass_with_better_continuation(self):
        # Fine state 1 always reports zero. Only half of its mass can pair
        # with coarse state 0. A first-in-first-out pairing would lose it.
        two = {("a", "0"): ((0, 0), (0, 1)), ("a", "1"): ((1, 0), (0, 0))}
        fine = Model((Q(1, 2), Q(1, 2)), two)
        coarse = Model(fine.start, {("a", "0"): ((1, 0), (0, 1)), ("a", "1"): ((0, 0), (0, 0))})
        for h in range(4):
            b = bound(fine, coarse, (0, 0), h)
            self.assertEqual(b.initial, Q(1, 2))
            self.assertEqual(b.refined, Q(1, 2) if h else 0)
            self.assertEqual(b.refined, design(fine, coarse, h).feedback)

    def test_arbitrary_joint_kernels_and_feedback(self):
        # Each row specifies a law on (report, next state), with independently
        # selected actions. Include unreachable states and many zero entries.
        from random import Random

        rng = Random(853)

        def draw(n):
            weights = [rng.randrange(4) for _ in range(n)]
            weights[rng.randrange(n)] += 1
            return tuple(Q(v, sum(weights)) for v in weights)

        def make(n):
            kernels = {}
            for a in "xy":
                laws = [draw(2 * n) for _ in range(n)]
                for k, y in enumerate("01"):
                    kernels[a, y] = [row[k * n : (k + 1) * n] for row in laws]
            return Model(draw(n), kernels)

        for _ in range(20):
            p, q = make(3), make(2)
            b = bound(p, q, (0, 1, 0), 3)
            d = design(p, q, 3)
            self.assertEqual(replay(p, q, d.plan, 3), d.feedback)
            self.assertLessEqual(d.feedback, b.refined)
            self.assertLessEqual(b.refined, b.uniform)
            self.assertLessEqual(b.uniform, 1)

    def test_exact_lumping_and_non_equivalence(self):
        coin, fresh, persistent = examples()
        self.assertEqual(bound(fresh, coin, (0, 0), 17).uniform, 0)
        self.assertEqual(bound(persistent, coin, (0, 0), 2).refined, Q(3, 4))
        fine, coarse = grid(4), grid(2)
        self.assertEqual(design(fine, coarse, 1).feedback, 0)
        self.assertEqual(design(fine, coarse, 2).feedback, Q(1, 32))
        self.assertEqual(len(compare(fine, coarse).witness), 2)
        self.assertEqual(bound(fine, coarse, (0, 0, 1, 1), 2).local, Q(1, 8))

    def test_count_reduction_against_word_probabilities(self):
        for n, h in product((1, 2, 3, 4, 7), range(6)):
            gap = Q()
            for word in product((0, 1), repeat=h):
                k = sum(word)
                true = Q(factorial(k) * factorial(h - k), factorial(h + 1))
                approx = (
                    sum(
                        Q(2 * i + 1, 2 * n) ** k * Q(2 * n - 2 * i - 1, 2 * n) ** (h - k)
                        for i in range(n)
                    )
                    / n
                )
                gap += abs(true - approx) / 2
            m = midpoint(n, h)
            self.assertEqual(gap, m.exact)
            self.assertLessEqual(gap, min(m.coupling, m.curvature))
            if h == 2:
                self.assertEqual(m.exact, Q(1, 6 * n * n))
                self.assertEqual(m.curvature, m.exact)

    def test_all_count_classes_at_longer_horizons(self):
        # Independent rational sum over every class, including the unpaired
        # middle count when the horizon is even.
        for n, h in product((1, 4, 7), (16, 17, 35)):
            centres = [Q(2 * i + 1, 2 * n) for i in range(n)]
            gap = Q()
            for k in range(h + 1):
                mass = sum(p**k * (1 - p) ** (h - k) for p in centres) / n
                gap += abs(Q(1, h + 1) - comb(h, k) * mass)
            self.assertEqual(midpoint(n, h).exact, gap / 2)

    def test_invalid_contracts(self):
        for invalid in (False, -1, 1.5, Q(3, 2)):
            with self.assertRaises(ValueError):
                midpoint(1, invalid)
            with self.assertRaises(ValueError):
                grid(invalid)
        with self.assertRaises(ValueError):
            midpoint(0, 1)
        p, q = grid(2), grid(1)
        for mapping in ((0,), (0, 1), (False, 0), (-1, 0), (Q(0), 0)):
            with self.assertRaises(ValueError):
                bound(p, q, mapping, 2)
        with self.assertRaises(ValueError):
            bound(p, examples()[0], (0, 0), 1)
