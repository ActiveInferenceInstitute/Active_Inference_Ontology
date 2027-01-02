"""Occurrence-level binding for the flat GNN profile."""

import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.model_bindings import bind

ROOT = Path(__file__).resolve().parents[1]
MODEL = b"""## StateSpaceBlock
A[2,2,type=float] # First modality
B[2,2,type=float]
P[2]
q[2]
## ActInfOntologyAnnotation
B=LikelihoodMatrixModality0
A=LikelihoodMatrixModality0
P=LocalConcept
## Footer
q=Action
"""


class ModelBindingsTests(unittest.TestCase):
    def test_occurrences(self):
        result = bind([MODEL])
        self.assertFalse(result["vocabularyChecked"])
        first = result["models"][0]
        self.assertEqual(first["sha256"], hashlib.sha256(MODEL).hexdigest())
        a, b, p, q = first["variables"]
        self.assertEqual([a["variable"], b["variable"]], ["A", "B"])
        self.assertEqual(a["resolution"], b["resolution"])
        self.assertEqual(a["spec"], "2,2,type=float")
        role = a["resolution"]
        self.assertEqual((role["axis"], role["index"], role["kind"]), ("modality", 0, "qualified"))
        self.assertIsNone(role["releaseId"])
        self.assertEqual((p["kind"], p["label"], p["resolution"]), ("undeclared", "LocalConcept", None))
        self.assertEqual((q["kind"], q["label"], q["resolution"]), ("missing", None, None))

    def test_strict(self):
        with self.assertRaisesRegex(ValueError, "undeclared label"):
            bind([MODEL], require_declared=True)
        known = MODEL.replace(b"LocalConcept", b"Preference")
        with self.assertRaisesRegex(ValueError, "missing label"):
            bind([known], require_declared=True)
        bind([known.replace(b"## Footer", b"")], require_declared=True)

    def test_annotations_cannot_cross_model_boundaries(self):
        for separator in (b"---", b"  ----  "):
            data = b"## StateSpaceBlock\nA[2]\n## Footer\n" + separator
            data += b"\n## GNNSection\nActInfPOMDP\n## ActInfOntologyAnnotation\nA=Action"
            with self.assertRaisesRegex(ValueError, "one model"):
                bind([data], require_declared=True)

    def test_policy_symbols_keep_exact_names_and_model_roles(self):
        finite = """## StateSpaceBlock
π[2,type=float] # policy weights
pi[2]
F[π,type=float]
## ActInfOntologyAnnotation
F=VariationalFreeEnergy
π=PolicyVector
pi=Action
""".encode()
        continuous = b"## StateSpaceBlock\nF[1,1]\n## ActInfOntologyAnnotation\nF=StateTransitionMatrix"
        first, second = bind([finite, continuous], require_declared=True)["models"]
        self.assertEqual(first["sha256"], hashlib.sha256(finite).hexdigest())
        policy, action, energy = first["variables"]
        self.assertEqual((policy["variable"], action["variable"]), ("π", "pi"))
        self.assertEqual((policy["kind"], policy["resolution"]["base"]), ("qualified", "term-policy"))
        self.assertIsNone(policy["resolution"]["releaseId"])
        self.assertEqual(action["label"], "Action")
        self.assertEqual(energy["spec"], "π,type=float")
        self.assertEqual(energy["resolution"]["releaseId"], "term-variational-free-energy")
        self.assertEqual(second["variables"][0]["resolution"]["base"], "term-transition")

        for bad in (finite + "π=PolicyVector".encode(), finite + "Π=Action".encode(),
                    finite.replace(b"PolicyVector", "π".encode()),
                    finite.replace("π".encode(), "1π".encode())):
            with self.subTest(document=bad), self.assertRaises(ValueError):
                bind([bad])

    def test_shape_errors(self):
        for extra in [b"A=Observation", b"X=Observation", b"## StateSpaceBlock",
                      b"## ActInfOntologyAnnotation", b"unreadable", b"~~~"]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                bind([MODEL.replace(b"## Footer", extra)])
        for doc in (b"", MODEL.replace(b"P[2]", b"A[2]"), MODEL.replace(b"P[2]", b"P[ ]")):
            with self.assertRaises(ValueError):
                bind([doc])
        with self.assertRaises(ValueError):
            bind([])

    def test_reject_different_vocabulary(self):
        with self.assertRaisesRegex(ValueError, "reviewed bytes"):
            bind([MODEL], vocabulary=b"{}")

    def test_cli_two_models(self):
        paths = [ROOT / "GNN" / f"reflect-{n}.gnn.md" for n in (2, 4)]
        output = subprocess.check_output(
            [sys.executable, "-m", "scripts.model_bindings", "--require-declared", *paths],
            cwd=ROOT,
        )
        models = json.loads(output)["models"]
        self.assertEqual([x["sha256"] for x in models], [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])
        for model in models:
            self.assertEqual(len(model["variables"]), 7)
            for row in model["variables"]:
                self.assertEqual(row["kind"], "direct")
                self.assertIsNotNone(row["resolution"]["releaseId"])
