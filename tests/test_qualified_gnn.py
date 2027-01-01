"""Contract and negative tests for direct matches, scoped roles and identity review."""

import copy
import unittest

from scripts import ontology, qualified_gnn
from scripts.reconcile_terms import compare


class Roles(unittest.TestCase):
    def setUp(self):
        paths = ontology.configured_paths(ontology.load_config())
        self.source, self.bridge, self.declared = (
            qualified_gnn._load(paths[key]) for key in ("source", "gnn_terms", "gnn_declared_labels")
        )
        self.rules = qualified_gnn._load(qualified_gnn.ROLES)

    def resolve(self):
        return qualified_gnn.resolve(self.source, self.bridge, self.declared, self.rules)

    def test_coverage_and_backward_compatibility(self):
        rows = qualified_gnn.build()["labels"]
        self.assertEqual(64, len(rows))
        self.assertEqual(len(rows), len({r["key"] for r in rows.values()}))
        self.assertEqual(47, sum(r["kind"] == "qualified" for r in rows.values()))
        for name, row in rows.items():
            self.assertEqual(self.bridge["declared"][name]["id"], row["releaseId"])
            self.assertEqual(name, row["key"].split(":")[-1])
        self.assertNotIn("Likelihood Matrix", rows)
        self.assertNotIn("LikelihoodMatrixModality3", rows)

    def test_indices(self):
        rows = self.resolve()
        indexed = {name for name, row in rows.items() if "axis" in row}
        self.assertEqual(19, len(indexed))
        for label in indexed:
            row = rows[label]
            self.assertTrue(label.endswith(row["axis"].title() + str(row["index"])))
        self.assertEqual("term-likelihood", rows["LikelihoodMatrixModality0"]["base"])
        self.assertEqual("term-prior", rows["PriorOverHiddenStatesFactor1"]["base"])

    def test_roles_are_not_aliases(self):
        rows = self.resolve()
        self.assertEqual("count", rows["NumberOfAgents"]["relation"])
        self.assertEqual("term-matrix", rows["ObservationMatrix"]["base"])
        self.assertEqual("term-likelihood", rows["RecognitionMatrix"]["base"])
        self.assertEqual("related", rows["PolicyVector"]["relation"])
        self.assertEqual("term-parameter", rows["GammaParameter"]["base"])
        self.assertIsNone(rows["PosteriorBelief"]["releaseId"])

    def test_missing_and_overlapping_roles(self):
        role = self.rules["roles"].pop("Habit")
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.resolve()
        self.rules["roles"].update(Habit=role, Action=role)
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.resolve()

    def test_bad_target_and_bad_digest(self):
        self.rules["roles"]["Habit"]["base"] = "term-no-such-record"
        with self.assertRaisesRegex(ValueError, "unknown or unpublished"):
            self.resolve()
        self.rules["vocabulary"] = "changed"
        with self.assertRaisesRegex(ValueError, "vocabulary changed"):
            self.resolve()

    def test_ambiguous_spelling(self):
        for term in self.source["terms"][:2]:
            term["aliases"].append("Habit")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.resolve()


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.source = {"terms": [{"term": "X", "id": "term-x", "definitions": {"primary": "One"}}]}
        self.work = {"rows": [{"row": "a", "label": "X", "primary": "One"}]}

    def test_direction_and_replay(self):
        old = compare(self.work, self.source)
        for changed_work, changed_source, direction in [
            (False, False, "unchanged"), (True, False, "working-proposal"),
            (False, True, "release-proposal"), (True, True, "conflict"),
        ]:
            w, s = copy.deepcopy(self.work), copy.deepcopy(self.source)
            if changed_work:
                w["rows"][0]["primary"] = "New proposal"
            if changed_source:
                s["terms"][0]["definitions"]["primary"] = "New revision"
            self.assertEqual(direction, compare(w, s, old)["rows"]["a"]["direction"])

    def test_preserve_duplicate_then_require_review_on_drift(self):
        self.work["rows"].append({"row": "b", "label": "x "})
        self.assertEqual("ambiguous", compare(self.work, self.source)["rows"]["a"]["match"])
        self.work["decisions"] = [{"preferred": "a", "companions": ["b"], "id": "term-x", "reason": "Cited"}]
        result = compare(self.work, self.source)
        self.assertEqual("preferred", result["rows"]["a"]["match"])
        self.assertEqual("companion", result["rows"]["b"]["match"])
        self.work["rows"].append({"row": "c", "label": "X"})
        with self.assertRaisesRegex(ValueError, "changed group"):
            compare(self.work, self.source, result)

    def test_blank_new_and_removed(self):
        result = compare(self.work, self.source)
        changed = {"rows": [{"row": "b", "label": " "}, {"row": "c", "label": "Y"}]}
        new = compare(changed, self.source, result)
        self.assertEqual(["a"], new["removedRows"])
        self.assertEqual(["term-x"], new["releaseOnly"])
        self.assertEqual("blank", new["rows"]["b"]["match"])
        self.assertEqual("working-only", new["rows"]["c"]["match"])

    def test_no_silent_overwrite_or_missing_text_match(self):
        self.work["rows"][0]["primary"] = None
        self.source["terms"][0]["definitions"]["primary"] = ""
        self.assertEqual("both-empty", compare(self.work, self.source)["rows"]["a"]["definition"])
        self.work["rows"] *= 2
        with self.assertRaisesRegex(ValueError, "repeated row"):
            compare(self.work, self.source)
