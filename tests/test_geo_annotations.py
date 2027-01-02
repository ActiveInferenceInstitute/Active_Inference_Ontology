"""Contract tests for comparing a GEO receipt against its pinned bridge."""

import hashlib
import json
import unittest

from scripts import ontology
from scripts.compare_geo_annotations import compare


class GeoAnnotations(unittest.TestCase):
    def setUp(self):
        path = ontology.configured_paths(ontology.load_config())["gnn_terms"]
        self.local_digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.bridge = json.loads(path.read_bytes())
        self.bridge["declared"]["LikelihoodMatrix"].update(
            status="unresolved", id=None, ontologyTerm=None, match=None
        )
        self.bridge["counts"]["resolvedDeclaredLabels"] -= 1
        self.bridge["counts"]["unresolvedDeclaredLabels"] += 1
        self.bridge_bytes = json.dumps(self.bridge).encode()
        self.model = (
            "## StateSpaceBlock\nA[2,2,type=float]\nB[2,2,type=float]\n"
            "π[2,type=float]\n\n## ActInfOntologyAnnotation\n"
            "A=LikelihoodMatrix\nB=TransitionMatrix\nπ=PolicyVector\n"
        ).encode()
        self.receipt = {
            "schema": "geo-infer-companion-links/v1",
            "source": {
                "geo": {"revision": "1" * 40, "tree": "2" * 40, "clean": True},
                "gnn": {"revision": "3" * 40, "tree": "4" * 40, "clean": True},
            },
            "ontology": {
                "repository": "ActiveInferenceInstitute/Active_Inference_Ontology",
                "commit": "5" * 40,
                "path": "GNN/act_inf_ontology_terms.json",
                "release": self.bridge["release"]["version"],
                "sha256": hashlib.sha256(self.bridge_bytes).hexdigest(),
                "sourceSha256": self.bridge["source"]["sha256"],
                "exportSha256": self.bridge["export"]["sha256"],
            },
            "model_sha256": hashlib.sha256(self.model).hexdigest(),
            "numerical_interchange_checked": False,
            "annotations": {
                key: self.annotation(label)
                for key, label in {
                    "A": "LikelihoodMatrix",
                    "B": "TransitionMatrix",
                    "π": "PolicyVector",
                }.items()
            },
            "counts": {
                "resolved": 1,
                "unresolved": 2,
                "not_declared": 0,
                "bridge_unavailable": 0,
            },
        }

    def annotation(self, label):
        row = self.bridge["declared"][label]
        return {
            "label": label,
            "status": row["status"],
            "id": row["id"],
            "term": row["ontologyTerm"],
        }

    def receipt_bytes(self):
        return json.dumps(self.receipt, ensure_ascii=False).encode()

    def test_exact_historical_binding_and_local_changes(self):
        result = compare(self.receipt_bytes(), self.bridge_bytes, self.model)
        self.assertEqual(self.receipt["ontology"], result["pinned"])
        self.assertEqual(self.local_digest, result["local"]["bridge"])
        self.assertEqual(["A"], result["changed"])
        rows = result["annotations"]
        self.assertEqual(set(self.receipt["annotations"]), set(rows))
        self.assertEqual(
            {"id": None, "status": "unresolved", "term": None},
            rows["A"]["pinned"],
        )
        self.assertEqual("LikelihoodMatrix", rows["A"]["label"])
        self.assertEqual(
            {"id": "term-likelihood", "status": "resolved", "term": "Likelihood"},
            rows["A"]["local"],
        )
        self.assertIsNone(rows["A"]["role"])
        self.assertEqual(rows["B"]["pinned"], rows["B"]["local"])
        self.assertEqual(rows["π"]["pinned"], rows["π"]["local"])
        self.assertEqual("term-policy", rows["π"]["role"]["base"])
        self.assertIsNone(rows["π"]["role"]["releaseId"])

        path = ontology.configured_paths(ontology.load_config())["gnn_terms"]
        local_bytes = path.read_bytes()
        self.bridge = json.loads(local_bytes)
        self.receipt["annotations"]["A"] = self.annotation("LikelihoodMatrix")
        self.receipt["counts"].update(resolved=2, unresolved=1)
        self.receipt["ontology"]["sha256"] = self.local_digest
        result = compare(self.receipt_bytes(), local_bytes, self.model)
        self.assertEqual([], result["changed"])

    def test_exact_bytes_and_duplicate_keys(self):
        receipt_bytes = self.receipt_bytes()
        with self.assertRaises(ValueError):
            compare(receipt_bytes, self.bridge_bytes + b"\n", self.model)
        with self.assertRaises(ValueError):
            compare(
                b'{"schema": "duplicate", ' + receipt_bytes[1:],
                self.bridge_bytes,
                self.model,
            )

        duplicate_bridge = b'{"terms": {}, ' + self.bridge_bytes[1:]
        self.receipt["ontology"]["sha256"] = hashlib.sha256(duplicate_bridge).hexdigest()
        with self.assertRaises(ValueError):
            compare(self.receipt_bytes(), duplicate_bridge, self.model)

    def test_receipt_rejects_valid_substitution_and_forged_nulls(self):
        row = self.receipt["annotations"]["B"]
        original = row.copy()
        for change in (
            {"id": "term-action", "term": "Action"},
            {"id": None, "term": None},
            {"id": None, "term": None, "status": "unresolved"},
        ):
            with self.subTest(change=change):
                row.update(change)
                with self.assertRaises(ValueError):
                    compare(self.receipt_bytes(), self.bridge_bytes, self.model)
                row.update(original)

        row.pop("term")
        with self.assertRaises(ValueError):
            compare(self.receipt_bytes(), self.bridge_bytes, self.model)
        row.update(original)

        self.receipt["annotations"]["π"]["term"] = "Policy"
        with self.assertRaises(ValueError):
            compare(self.receipt_bytes(), self.bridge_bytes, self.model)

    def test_matching_digest_cannot_excuse_an_invalid_canonical_entry(self):
        binding = self.bridge["declared"]["TransitionMatrix"]
        term = self.bridge["terms"][binding["ontologyTerm"]]
        original = term.copy()
        for change in ({"id": "term-action"}, {"status": "draft"}):
            with self.subTest(change=change):
                term.update(change)
                raw = json.dumps(self.bridge).encode()
                self.receipt["ontology"]["sha256"] = hashlib.sha256(raw).hexdigest()
                with self.assertRaisesRegex(ValueError, "published canonical term"):
                    compare(self.receipt_bytes(), raw, self.model)
                term.update(original)

    def test_missing_identity_and_invalid_counts(self):
        digest = self.receipt.pop("model_sha256")
        with self.assertRaises(ValueError):
            compare(self.receipt_bytes(), self.bridge_bytes, self.model)
        self.receipt["model_sha256"] = digest

        for field in ("release", "sourceSha256", "exportSha256"):
            with self.subTest(field=field):
                original = self.receipt["ontology"][field]
                self.receipt["ontology"][field] = "0" * 64
                with self.assertRaises(ValueError):
                    compare(self.receipt_bytes(), self.bridge_bytes, self.model)
                self.receipt["ontology"][field] = original

        counts = self.receipt["counts"]
        for malformed in (
            {**counts, "resolved": True},
            {**counts, "not_declared": False},
            {**counts, "resolved": 2},
            {**counts, "unknown": 0},
            {key: value for key, value in counts.items() if key != "bridge_unavailable"},
        ):
            with self.subTest(counts=malformed):
                self.receipt["counts"] = malformed
                with self.assertRaises(ValueError):
                    compare(self.receipt_bytes(), self.bridge_bytes, self.model)

    def test_model_requires_exact_bytes_and_annotation_mapping(self):
        with self.assertRaises(ValueError):
            compare(self.receipt_bytes(), self.bridge_bytes, self.model + b"\n")

        for model in (
            self.model.replace(b"B[", b"X[").replace(b"B=TransitionMatrix", b"X=TransitionMatrix"),
            self.model.replace(b"B=TransitionMatrix", b"B=Action"),
        ):
            with self.subTest(model=model):
                self.receipt["model_sha256"] = hashlib.sha256(model).hexdigest()
                with self.assertRaises(ValueError):
                    compare(self.receipt_bytes(), self.bridge_bytes, model)
