"""Test feedback against every deterministic binary decision tree of depth three."""

import itertools
import unittest
from fractions import Fraction as Q

from scripts.experiment_design import Plan, cue_models, design, replay
from scripts.trace_equivalence import Model, compare, examples


def enumerate_trees(left, right, steps):
    """Indexed as a binary heap. Propagate each model separately without memoization."""

    def visits(model, actions, mass, i):
        if i >= len(actions):
            yield sum(mass)
            return
        for y in (0, 1):
            t = model.kernels[actions[i], str(y)]
            child = [sum(mass[j] * t[j][k] for j in range(len(mass))) for k in range(len(mass))]
            yield from visits(model, actions, child, 2 * i + 1 + y)

    for actions in itertools.product(sorted({a for a, _ in left.kernels}), repeat=2**steps - 1):
        a, b = (visits(m, actions, m.start, 0) for m in (left, right))
        score = sum(abs(x - y) for x, y in zip(a, b)) / 2
        fixed = all(len(set(actions[2**j - 1 : 2 ** (j + 1) - 1])) == 1 for j in range(steps))
        yield score, fixed


class ExperimentTests(unittest.TestCase):
    def test_exhaustive_binary_feedback(self):
        coin, fresh, memory = examples()
        sticky = Model((Q(1, 3), Q(2, 3)), memory.kernels)
        biased = Model((1,), {
            ("reset", "0"): ((Q(2, 3),),), ("reset", "1"): ((Q(1, 3),),),
            ("hold", "0"): ((Q(1, 4),),), ("hold", "1"): ((Q(3, 4),),),
        })
        for a, b in (
            cue_models(2, 3),
            (coin, fresh),
            (coin, memory),
            (fresh, sticky),
            (memory, sticky),
            (biased, sticky),
        ):
            results = list(enumerate_trees(a, b, 3))
            self.assertEqual(len(results), 128)
            out = design(a, b, 3)
            self.assertEqual(out.feedback, max(v for v, _ in results))
            # Level-constant trees occur in lexicographic control-word order.
            values = [v for v, constant in results if constant]
            words = list(itertools.product(sorted({action for action, _ in a.kernels}), repeat=3))
            self.assertEqual(out.fixed, max(values))
            self.assertEqual(out.controls, words[values.index(max(values))])
            self.assertEqual(out.feedback, replay(a, b, out.plan, 3))
            self.assertEqual(out.feedback, design(b, a, 3).feedback)

    def test_equal_histories_contribute_with_multiplicity(self):
        # Both actions tie. A and B give identical paired rows, C is possible
        # under both models and D is impossible under both.
        def sensor(law):
            return Model((1,), {
                (action, report): ((weight,),)
                for action in ("z", "a") for report, weight in zip("ABCD", law)
            })

        left = sensor((Q(1, 4), Q(1, 4), Q(1, 2), 0))
        right = sensor((0, 0, 1, 0))
        out = design(left, right, 4)
        # Only CCCC has mass under both laws, with overlap 1/16.
        self.assertEqual((out.fixed, out.feedback), (Q(15, 16), Q(15, 16)))
        self.assertEqual(out.controls, ("a",) * 4)
        self.assertEqual(out.plan.action, "a")
        self.assertEqual(tuple(y for y, _ in out.plan.children), tuple("ABCD"))
        self.assertEqual(replay(left, right, out.plan, 4), out.feedback)

    def test_feedback_bound_is_attainable(self):
        for size, depth in ((2, 1), (2, 2), (2, 3), (2, 4), (3, 2), (3, 3), (4, 2)):
            a, b = cue_models(size, depth)
            out = design(a, b, depth)
            self.assertEqual(out.feedback, 1)
            self.assertEqual(out.fixed, Q(1, size ** (depth - 1)))
            self.assertEqual(out.multiplier, size ** (depth - 1))
            self.assertEqual(replay(a, b, out.plan, depth), 1)
            self.assertEqual(design(a, b, depth - 1).feedback, 0)
            self.assertEqual(len(compare(a, b).witness), depth)

    def test_cue_decision_is_public(self):
        a, b = cue_models(3, 2)
        root = design(a, b, 2).plan
        for y, branch in root.children:
            self.assertEqual(branch.action, y)
        self.assertEqual(design(a, b, 0).controls, ())
        self.assertEqual(design(a, b, 0).feedback, 0)

    def test_bad_plans_and_inputs(self):
        a, b, _ = examples()
        for size, depth in [(1, 2), (2, 0), (True, 2), (2, 1.5)]:
            with self.assertRaises(ValueError):
                cue_models(size, depth)
        for n in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                design(a, b, n)
        for plan in [
            Plan(),
            Plan("hold", ()),
            Plan("bad", (("0", Plan()), ("1", Plan()))),
            Plan("hold", (("0", Plan()), ("0", Plan()))),
        ]:
            with self.assertRaises(ValueError):
                replay(a, b, plan, 1)
        with self.assertRaises(ValueError):
            design(a, cue_models(2, 1)[0], 2)
