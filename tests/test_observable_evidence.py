"""Semantic checks of the report-only experiment."""

import json
import unittest
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.observable_evidence import REPORTS, expected, queue, records, report, reveal, trace


class DelayedEvidenceTests(unittest.TestCase):
    def test_shortest_word_and_roles(self):
        data = report()
        self.assertFalse(data["external_study_checked"])
        self.assertEqual(len(data["roles"]), 6)
        for event in queue(0).kernels:
            self.assertEqual(trace(queue(0), [event]), trace(queue(1), [event]))
        self.assertEqual(len(data["witness"]), 2)
        self.assertNotEqual(*data["masses"])
        for h, mass in enumerate(data["masses"]):
            self.assertEqual(trace(queue(h), data["witness"]), mass)
        self.assertEqual(
            [trace(queue(h), (("replace", "blank"), ("hold", "one"))) for h in range(2)],
            [Q(3, 80), Q(3, 32)],
        )

    def test_hidden_persistence(self):
        for h in (0, 1):
            model = queue(h)
            self.assertEqual(reveal(model, ("one", "zero"), "hold"), 0)
            for word in product(REPORTS, repeat=3):
                independent = Q(1)
                for y in word:
                    independent *= reveal(model, (y,), "replace")
                self.assertEqual(reveal(model, word, "replace"), independent)

    def test_erasing_the_mask_merges_opposite_decisions(self):
        word = ("zero", "zero", "zero", "one")
        x = (word, (True, True, True))
        y = (word, (False, False, True))
        p, q = (records(queue(i)) for i in (0, 1))
        for laws in (p, q):
            for w, m in laws["hidden"].items():
                self.assertEqual(m, sum(v for (s, _), v in laws["marked"].items() if s == w))
        c = Q(expected()["four"]["marked"]["cutoff"])
        plus = p["marked"][x] - c * q["marked"][x]
        minus = c * q["marked"][y] - p["marked"][y]
        self.assertEqual(min(plus, minus), Q(3, 2560000))
        diff = Q(482359, 2560000) - Q(89621, 480000)
        self.assertGreater(diff, min(plus, minus))

    def test_external_report_rejects_drift(self):
        data = expected()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "study.json"
            path.write_text(json.dumps(data))
            self.assertTrue(report(path)["external_study_checked"])
            for keys in (
                ("blocks", "63", "power"),
                ("four", "hidden", "cutoff"),
                ("B", 0, 0),
                ("reports", 0),
            ):
                mutated = json.loads(json.dumps(data))
                item = mutated
                for key in keys[:-1]:
                    item = item[key]
                item[keys[-1]] = "0"
                path.write_text(json.dumps(mutated))
                with self.assertRaises(ValueError):
                    report(path)
            path.write_text('{"reports":[],"reports":[]}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                report(path)
