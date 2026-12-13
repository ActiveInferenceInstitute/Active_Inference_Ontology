"""Independent enumeration of binary policies and unequal-prior decision risk."""
import unittest
from fractions import Fraction as Q
from itertools import product

from scripts.control_budget import choose, response


class BudgetTests(unittest.TestCase):
    def test_all_depth_three_trees(self):
        histories = list(product("01", repeat=2))
        for weights in ((1, 1, 1, 1), (4, 3, 2, 1), (1, 3, 3, 0), (0, 0, 0, 1)):
            law = dict(zip(histories, (Q(w, sum(weights)) for w in weights)))
            for prior in (Q(0), Q(1, 10), Q(1, 2), Q(3, 5), Q(1)):
                opt = [Q(0)] * 4
                for acts in product("01", repeat=7):
                    words = set()
                    score = Q(0)
                    for i, cues in enumerate(histories):
                        word = (acts[0], acts[1 + i // 2], acts[3 + i])
                        words.add(word)
                        # Enumerate both terminal observations and choose the larger
                        # joint mass, without using the formula for optimal accuracy.
                        for bit in (0, 1):
                            score += law[cues] * max(
                                prior * (bit == 0),
                                (1 - prior) * (bit == int(word[1:] == cues)),
                            )
                    for j in range(len(words) - 1, 4):
                        opt[j] = max(opt[j], score)
                for m in range(1, 5):
                    plan = choose(law, m, prior)
                    self.assertEqual(plan.success, opt[m - 1])
                    realised = {
                        history: tuple(response(plan, history[:j]) for j in (1, 2))
                        for history in histories
                    }
                    self.assertEqual(set(realised.values()), set(plan.strings))
                    exposed = sum(law[h] for h in histories if h == realised[h])
                    self.assertEqual(exposed, plan.variation)
                    self.assertLessEqual(len(set(realised.values())), m)

    def test_bound_and_saturation(self):
        for size in range(2, 5):
            for steps in range(1, 5):
                n = size ** (steps - 1)
                law = dict.fromkeys(product(map(str, range(size)), repeat=steps - 1), Q(1, n))
                for m in (1, max(1, n - 1), n, n + 1):
                    for prior in (Q(1, 3), Q(1, 2), Q(4, 5)):
                        plan = choose(law, m, prior)
                        self.assertEqual(plan.variation, Q(min(n, m), n))
                        rare = min(prior, 1 - prior)
                        self.assertEqual(plan.success - (1 - rare), min(rare, m * rare / n))

    def test_zeros_ties_and_unseen_prefixes(self):
        law = {("b", "b"): Q(1, 2), ("a", "a"): Q(1, 2), ("b", "a"): 0}
        plan = choose(law, 2)
        self.assertEqual(plan, choose(dict(reversed(list(law.items()))), 2))
        self.assertEqual(choose(law, 1).strings, (("a", "a"),))
        self.assertEqual(response(plan, ("x",)), "a")
        self.assertEqual(response(plan, ("x", "b")), "a")
        self.assertEqual(response(plan, ("b", "x")), "b")
        with self.assertRaises(ValueError):
            response(plan, ())
        with self.assertRaises(ValueError):
            response(plan, ("a", "a", "a"))

    def test_reject_invalid_inputs(self):
        for law in ({}, {("x",): 0}, {(): 1, ("a",): 0}, {(): 1.0}, {(): True},
                    {("x",): -1, ("y",): 2}, {"a": 1}, {(1,): 1}, {("",): 1}):
            with self.assertRaises(ValueError):
                choose(law, 1)
        for budget in (False, 0, -1, 1.0):
            with self.assertRaises(ValueError):
                choose({(): 1}, budget)
        for prior in (False, -1, 2, 0.5):
            with self.assertRaises(ValueError):
                choose({(): 1}, 1, prior)
