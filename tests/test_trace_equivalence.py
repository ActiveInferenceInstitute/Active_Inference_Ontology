"""A small exhaustive oracle independent of the row-span exploration."""

import itertools
import unittest
from dataclasses import replace
from fractions import Fraction as Q

from scripts.trace_equivalence import Model, _advance, compare, examples, report, verify


def explicit(model, word):
    """Sum over hidden paths. For these tiny models the full expansion is cheap."""
    total = Q(0)
    for states in itertools.product(range(len(model.start)), repeat=len(word) + 1):
        mass = model.start[states[0]]
        for (a, y), i, j in zip(word, states, states[1:]):
            mass *= model.kernels[a, y][i][j]
        total += mass
    return total


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.coin, self.fresh, self.memory = examples()

    def test_hidden_dimensions_can_differ(self):
        proof = compare(self.coin, self.fresh)
        self.assertTrue(proof.equivalent)
        self.assertEqual(len(proof.words), 2)
        self.assertTrue(verify(self.coin, self.fresh, proof))
        self.assertFalse(verify(self.coin, self.fresh, replace(proof, words=((),))))
        self.assertFalse(verify(self.coin, self.memory, proof))
        self.assertFalse(verify(self.coin, self.fresh, replace(proof, words=())))

    def test_delayed_witness(self):
        bad = compare(self.coin, self.memory)
        self.assertFalse(bad.equivalent)
        self.assertTrue(verify(self.coin, self.memory, bad))
        self.assertEqual(len(bad.witness), 2)
        self.assertEqual(bad.masses, (Q(1, 4), Q(1, 2)))
        self.assertFalse(verify(self.coin, self.memory, replace(bad, masses=(Q(0), Q(0)))))
        for event in self.coin.kernels:
            self.assertEqual(explicit(self.coin, (event,)), explicit(self.memory, (event,)))

    def test_no_tolerance_and_no_support_shortcut(self):
        tiny = Q(1, 10**90)

        def biased(p):
            return Model((1,), {("a", "0"): ((p,),), ("a", "1"): ((1 - p,),)})

        proof = compare(biased(tiny), biased(0))
        self.assertEqual(proof.masses, (tiny, 0))
        self.assertEqual(proof.witness, (("a", "0"),))
        self.assertTrue(verify(biased(tiny), biased(0), proof))

    def test_transition_keeps_signed_basis_entries(self):
        # The verifier evolves reduced rows as well as probability laws.
        tiny = Q(1, 10**90)
        row = (tiny, Q(0), -tiny)
        matrix = ((Q(1, 2), 0, Q(1, 2)), (1, 0, 0), (Q(1, 2), Q(1, 2), 0))
        got = _advance(row, matrix)
        self.assertEqual(got, (0, -tiny / 2, tiny / 2))
        self.assertTrue(all(isinstance(value, Q) for value in got))

    def test_late_disagreement_requires_correct_dimension(self):
        # Deterministic countdown reaches a nonzero symbol exactly at step n.
        for n in (2, 3, 6):
            first = tuple(tuple(int(i < n - 1 and j == i + 1) for j in range(n)) for i in range(n))
            last = tuple(tuple(int(i == j == n - 1) for j in range(n)) for i in range(n))
            chain = Model((1,) + (0,) * (n - 1), {("a", "0"): first, ("a", "1"): last})
            zero = Model((1,), {("a", "0"): ((1,),), ("a", "1"): ((0,),)})
            proof = compare(chain, zero)
            self.assertEqual(len(proof.witness), n)
            self.assertTrue(verify(chain, zero, proof))

    def test_oracle_and_relabeling(self):
        # Check every word up to the dimension bound, with a second action.
        models = [self.coin, self.fresh, self.memory]
        for p in (0, Q(1, 3), Q(1, 2), 1):
            m = dict(self.memory.kernels)
            m["hold", "0"] = ((p, 0), (0, 1 - p))
            m["hold", "1"] = ((1 - p, 0), (0, p))
            models.append(Model((Q(1, 3), Q(2, 3)), m))
        for left, right in itertools.combinations_with_replacement(models, 2):
            proof = compare(left, right)
            self.assertTrue(verify(left, right, proof))
            found = None
            for k in range(1, len(left.start) + len(right.start)):
                for w in itertools.product(sorted(left.kernels), repeat=k):
                    if explicit(left, w) != explicit(right, w):
                        found = w
                        break
                if found:
                    break
            self.assertEqual(found, proof.witness)
            self.assertEqual(proof.equivalent, found is None)
        swap = Model(
            self.memory.start[::-1],
            {k: tuple(r[::-1] for r in m[::-1]) for k, m in self.memory.kernels.items()},
        )
        self.assertTrue(compare(self.memory, swap).equivalent)

    def test_refuse_bad_dimensions_types_and_interfaces(self):
        for cell in (True, 0.5, float("nan"), -1, 2, "1"):
            with self.assertRaises(ValueError):
                Model((1,), {("a", "0"): ((cell,),)})
        for start, ops in [
            ((), {}),
            ((1,), {}),
            ((0,), {("a", "0"): ((1,),)}),
            ((1,), {("a", "0"): ((1, 0),)}),
            ((1,), {("a", ""): ((1,),)}),
            ((1,), {("a", "0"): ((1,),), ("b", "1"): ((1,),)}),
        ]:
            with self.assertRaises(ValueError):
                Model(start, ops)
        with self.assertRaises(ValueError):
            compare(self.coin, Model((1,), {("not-the-same", "0"): ((1,),)}))
        with self.assertRaises(TypeError):
            self.coin.kernels["hold", "0"] = ((0,),)

    def test_example_uses_pinned_vocabulary(self):
        data = report()
        self.assertEqual(len(data["bindings"]), 7)
        self.assertEqual(data["bindings"]["Observation"], "term-observation")
        self.assertTrue(data["fresh"]["equivalent"])
        self.assertFalse(data["persistent"]["equivalent"])
        self.assertEqual(data["persistent"]["masses"], ["1/4", "1/2"])

    def test_equal_trace_laws_can_have_different_expected_free_energy(self):
        from math import log

        from scripts.free_energy_example import expected, variational

        def score(model):
            # Reconstruct P(X',Y) from the same kernels used in the proof.
            joint = [
                tuple(
                    sum(p * row[j] for p, row in zip(model.start, model.kernels["hold", y]))
                    for y in ("0", "1")
                )
                for j in range(len(model.start))
            ]
            prediction = tuple(map(sum, joint))
            channel = tuple(tuple(x / p for x in row) for p, row in zip(prediction, joint))
            observed = tuple(row[0] for row in joint)
            posterior = tuple(x / sum(observed) for x in observed)
            return (variational(posterior, observed), expected(prediction, channel, (0.5, 0.5)))

        self.assertTrue(compare(self.coin, self.fresh).equivalent)
        for model, goal in [(self.coin, log(2)), (self.fresh, 0)]:
            vfe, efe = score(model)
            self.assertAlmostEqual(vfe, log(2))
            self.assertAlmostEqual(efe, goal)

    def test_common_feedback_rule_preserves_trace_agreement(self):
        # Reset just after a one. Every outcome path determines its controls.
        for bits in itertools.product("01", repeat=4):
            word = tuple(zip(("reset" if y == "1" else "hold" for y in ("0",) + bits[:-1]), bits))
            self.assertEqual(explicit(self.coin, word), explicit(self.fresh, word))
        proof = compare(self.coin, self.memory)
        self.assertFalse(verify(self.coin, self.memory, replace(proof, witness=(("bad", "0"),))))
        self.assertFalse(
            verify(self.coin, self.memory, replace(proof, witness=(("reset", "0"),) * 2))
        )
