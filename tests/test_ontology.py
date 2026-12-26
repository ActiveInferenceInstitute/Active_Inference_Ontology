from __future__ import annotations

import contextlib
import csv
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import preview_gnn_alias

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ontology_cli", ROOT / "scripts" / "ontology.py")
assert SPEC and SPEC.loader
ontology = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ontology)

# Repository content only: VCS state (a Git fsmonitor socket is not copyable),
# local virtual environments, and interpreter caches are reproduced by neither a
# checkout nor a consumer, and copying them makes fixtures host-dependent.
NON_CONTENT = (
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".ruff_cache",
    ".mypy_cache",
    ".pytest_cache",
    "node_modules",
    "Local",
)


def copy_repository(destination: Path) -> None:
    """Copy the repository tree without VCS state, environments, or caches."""

    shutil.copytree(ROOT, destination, ignore=shutil.ignore_patterns(*NON_CONTENT))


class OntologyPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ontology.load_config()
        cls.paths = ontology.configured_paths(cls.config)
        cls.source = ontology.read_json(cls.paths["source"])
        cls.export = ontology.read_json(cls.paths["export"])

    def test_current_migration_preserves_release_shape(self) -> None:
        self.assertEqual(len(self.source["terms"]), 429)
        self.assertEqual(len(self.export["terms"]), 429)
        self.assertEqual(self.export["counts"], {"terms": 429, "tags": 8, "edges": 238})
        self.assertEqual(sum(len(term["relations"]) for term in self.source["terms"]), 238)
        self.assertEqual(ontology.validate_source(self.source, self.config), [])

    def test_generated_artifacts_are_current(self) -> None:
        source, _, errors = ontology.load_and_validate(self.config)
        self.assertEqual(len(source["terms"]), 429)
        self.assertEqual(errors, [])
        self.assertTrue(ontology.write_atomic(self.paths["export"], ontology.canonical_json(self.export), check=True))
        self.assertTrue(ontology.write_atomic(self.paths["csv_export"], ontology.csv_text(self.source), check=True))
        self.assertTrue(ontology.write_atomic(self.paths["site"], ontology.site_text(self.export), check=True))
        self.assertTrue(
            ontology.write_atomic(
                self.paths["gnn_terms"],
                ontology.gnn_terms_text(self.source, self.config, self.paths),
                check=True,
            )
        )

    def test_json_schema_contracts_validate_live_documents(self) -> None:
        manifest = ontology.read_json(self.paths["manifest"])
        self.assertEqual(
            ontology.validate_json_schemas(self.source, self.export, manifest, self.paths), []
        )

        old_paths = {key: value for key, value in self.config["paths"].items() if key != "gnn_terms_schema"}
        paths = ontology.configured_paths(dict(self.config, paths=old_paths))
        self.assertEqual(paths["gnn_terms_schema"], self.paths["gnn_terms_schema"])

    def test_json_schema_rejects_invalid_export_and_bridge(self) -> None:
        export = json.loads(json.dumps(self.export))
        export["unexpected"] = True
        manifest = ontology.read_json(self.paths["manifest"])
        errors = ontology.validate_json_schemas(self.source, export, manifest, self.paths)
        self.assertTrue(any("export schema violation" in error for error in errors))
        self.check_gnn_schema_shape()
        self.check_gnn_schema_semantics()

    def gnn_schema_errors(self, edit) -> list[str]:
        bridge = ontology.read_json(self.paths["gnn_terms"])
        edit(bridge)
        manifest = ontology.read_json(self.paths["manifest"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bridge.json"
            path.write_text(ontology.canonical_json(bridge), encoding="utf-8")
            paths = dict(self.paths, gnn_terms=path)
            return ontology.validate_json_schemas(self.source, self.export, manifest, paths)

    def check_gnn_schema_shape(self) -> None:
        edits = (
            (lambda b: b["declared"]["Action"].update(id=None), "declared.Action.id"),
            (lambda b: b["declared"]["BetaParameter"].update(id="term-action"),
             "declared.BetaParameter.id"),
            (lambda b: b["source"].update(sha256="not-a-digest"), "source.sha256"),
            (lambda b: b["release"].update(date="2023-02-31"), "release.date"),
            (lambda b: b["terms"]["Action"].update(extra=True), "terms.Action"),
        )
        for edit, field in edits:
            with self.subTest(field=field):
                errors = self.gnn_schema_errors(edit)
                self.assertTrue(any(f"GNN terms schema violation at {field}" in e for e in errors), errors)

    def check_gnn_schema_semantics(self) -> None:
        edits = (
            (lambda b: b["declared"]["Action"].update(id="term-missing"), "dangling term ID"),
            (lambda b: b["terms"]["Action"].update(id="term-missing"), "dangling term ID"),
            (lambda b: b["declared"]["Action"].update(id="term-likelihood"), "export label resolution"),
            (lambda b: b["terms"]["Action"].update(description="Mutated"), "exported record"),
            (lambda b: b["counts"].update(terms=430), "counts.terms"),
            (lambda b: b["counts"].update(resolvedDeclaredLabels=0), "counts.resolvedDeclaredLabels"),
            (lambda b: b["release"].update(label="Changed"), "release does not match"),
            (lambda b: b["export"].update(sha256="0" * 64), "export provenance"),
            (lambda b: b["source"].update(sha256="0" * 64), "source provenance"),
            (lambda b: b["declared"].update(action=b["declared"]["Action"]),
             "declared contains casefold-colliding labels"),
            (lambda b: b["terms"].update(action=b["terms"]["Action"]),
             "terms contains casefold-colliding labels"),
            (lambda b: b["declared"].pop("Action"), "reviewed vocabulary"),
        )
        for edit, reason in edits:
            with self.subTest(reason=reason):
                errors = self.gnn_schema_errors(edit)
                self.assertTrue(any(reason in e for e in errors), errors)

    def test_stable_id_survives_label_rename(self) -> None:
        source = json.loads(json.dumps(self.source))
        term = source["terms"][0]
        term["term"] = "Renamed publication label"
        self.assertEqual(ontology.validate_source(source, self.config), [])

    def test_core_completeness_and_allowed_historical_gaps(self) -> None:
        core = [term for term in self.source["terms"] if term["list"] == "Core"]
        self.assertEqual(len(core), 64)
        self.assertTrue(all(term["tag"] for term in core))
        self.assertTrue(all(term["definitions"]["primary"] for term in core))
        self.assertTrue(all(term["examples"]["correct"] for term in core))
        report = ontology.quality_report(self.source, self.config)
        self.assertEqual(report["missing"]["tag"], 355)
        self.assertEqual(report["missing"]["primaryDefinition"], 325)

    def test_duplicate_ids_labels_aliases_and_relations_fail(self) -> None:
        source = json.loads(json.dumps(self.source))
        source["terms"][0]["id"] = source["terms"][1]["id"]
        source["terms"][1]["aliases"] = [source["terms"][0]["term"]]
        source["terms"][2]["relations"] = [{"target": "term-does-not-exist", "type": "mentions"}]
        errors = ontology.validate_source(source, self.config)
        self.assertTrue(any("id duplicates" in error for error in errors))
        self.assertTrue(any("duplicate label/alias" in error for error in errors))
        self.assertTrue(any("target is unknown" in error for error in errors))

    def test_colliding_generated_ids_are_rejected_during_import(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "collision.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=ontology.SOURCE_COLUMNS)
                writer.writeheader()
                for label in ("A+B", "A B"):
                    writer.writerow(
                        {
                            "List": "Core",
                            "Tag": "Action",
                            "Term": label,
                            "Proposed Definition 1": "definition",
                            "Proposed Definition 2": "",
                            "Correct Examples": "example",
                            "Incorrect Examples": "",
                            "Connections": "",
                        }
                    )
            with self.assertRaises(ontology.OntologyError):
                ontology.source_from_csv(csv_path, self.config)

    def test_historical_import_rejects_duplicate_labels(self) -> None:
        historical = ROOT / "Archived versions/v4 (12-12-2022 snapshot)" / "Ontology _ Definitions, Examples, Connections view.csv"
        with self.assertRaises(ontology.OntologyError):
            ontology.source_from_csv(
                historical,
                self.config,
                release_override={"version": "v4", "label": "12-12-2022 snapshot", "date": "2022-12-12"},
            )

    def test_self_relation_and_invalid_status_fail(self) -> None:
        source = json.loads(json.dumps(self.source))
        source["terms"][0]["status"] = "not-a-status"
        source["terms"][0]["relations"] = [{"target": source["terms"][0]["id"], "type": "mentions"}]
        errors = ontology.validate_source(source, self.config)
        self.assertTrue(any("status is not allowed" in error for error in errors))
        self.assertTrue(any("cannot target its own term" in error for error in errors))

        source = json.loads(json.dumps(self.source))
        source["terms"][0]["relations"] = [{"target": "term_INVALID_ID", "type": "not-a-relation"}]
        errors = ontology.validate_source(source, self.config)
        self.assertTrue(any("target is invalid" in error for error in errors))
        self.assertTrue(any("type is not allowed" in error for error in errors))

    def test_case_only_label_change_is_reported(self) -> None:
        old = json.loads(json.dumps(self.source))
        new = json.loads(json.dumps(self.source))
        new["terms"][0]["term"] = old["terms"][0]["term"].swapcase()
        with tempfile.TemporaryDirectory() as directory:
            old_path = Path(directory) / "old.json"
            new_path = Path(directory) / "new.json"
            old_path.write_text(ontology.canonical_json(old), encoding="utf-8")
            new_path.write_text(ontology.canonical_json(new), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = ontology.diff_command(old_path, new_path, self.config)
        self.assertEqual(result, 0)
        diff = json.loads(output.getvalue())
        self.assertEqual(diff["renamed"][0]["id"], old["terms"][0]["id"])
        self.assertEqual(diff["caseOnlyRenames"][0]["id"], old["terms"][0]["id"])
        self.assertIn("term", diff["changed"][0]["fields"])

    def test_diff_reports_explicit_change_categories(self) -> None:
        old = json.loads(json.dumps(self.source))
        new = json.loads(json.dumps(self.source))
        term = next(item for item in new["terms"] if item["relations"])
        term["aliases"] = ["Curated alias"]
        term["status"] = "draft"
        term["tag"] = "Information" if term["tag"] != "Information" else "Action"
        term["relations"] = []
        with tempfile.TemporaryDirectory() as directory:
            old_path = Path(directory) / "old.json"
            new_path = Path(directory) / "new.json"
            old_path.write_text(ontology.canonical_json(old), encoding="utf-8")
            new_path.write_text(ontology.canonical_json(new), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = ontology.diff_command(old_path, new_path, self.config)
        self.assertEqual(result, 0)
        diff = json.loads(output.getvalue())
        term_id = term["id"]
        self.assertEqual(diff["aliasChanges"][0]["id"], term_id)
        self.assertEqual(diff["statusChanges"][0]["id"], term_id)
        self.assertEqual(diff["tagChanges"][0]["id"], term_id)
        self.assertEqual(diff["relationChanges"][0]["id"], term_id)

    def test_stale_export_fails_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repo"
            copy_repository(copy)
            export_path = copy / "ontology.json"
            export_path.write_text("{}\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(copy / "scripts/ontology.py"), "validate", "--strict"],
                cwd=copy,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("generated export is stale", result.stderr)

    def test_malformed_source_root_fails_concisely(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repo"
            copy_repository(copy)
            for raw, diagnostic in (
                ("[]\n", "JSON root must be an object"),
                ('{"release": {}, "release": {}}\n', "duplicate object key 'release'"),
                ('{"release": NaN}\n', "NaN is not a JSON value"),
            ):
                with self.subTest(raw=raw):
                    (copy / "ontology.source.json").write_text(raw, encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, str(copy / "scripts/ontology.py"), "validate", "--strict"],
                        cwd=copy,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(diagnostic, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def test_manifest_hash_and_numeric_order_failures_are_detected(self) -> None:
        manifest = json.loads(json.dumps(ontology.read_json(self.paths["manifest"])))
        current = next(item for item in manifest["releases"] if item["version"] == "v5")
        current["artifacts"][0]["sha256"] = "0" * 64
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "releases.json"
            path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
            errors = ontology.validate_manifest(path, self.config)
        self.assertTrue(any("hash mismatch" in error for error in errors))

        manifest = json.loads(json.dumps(ontology.read_json(self.paths["manifest"])))
        manifest["releases"][3], manifest["releases"][4] = manifest["releases"][4], manifest["releases"][3]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "releases.json"
            path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
            errors = ontology.validate_manifest(path, self.config)
        self.assertTrue(any("ordered numerically" in error for error in errors))

        manifest = json.loads(json.dumps(ontology.read_json(self.paths["manifest"])))
        current = next(item for item in manifest["releases"] if item["version"] == "v5")
        current["path"] = "../outside"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "releases.json"
            path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
            errors = ontology.validate_manifest(path, self.config)
        self.assertTrue(any("must stay within the repository" in error for error in errors))

    def test_manifest_symlink_escape_is_rejected(self) -> None:
        original_root = ontology.ROOT
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            outside = Path(directory) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)
            ontology.ROOT = root
            try:
                with self.assertRaises(ontology.OntologyError):
                    ontology.safe_relative_path("link", "manifest.path")
            finally:
                ontology.ROOT = original_root

    def test_sync_manifest_is_idempotent_and_preserves_validity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repo"
            copy_repository(copy)
            manifest_path = copy / "releases.json"
            before = manifest_path.read_text(encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(copy / "scripts/ontology.py"), "sync-manifest"],
                cwd=copy,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            # sync-manifest must recompute the same hashes (idempotent rewrite).
            after = manifest_path.read_text(encoding="utf-8")
            self.assertEqual(before, after)
            # And the rewritten manifest must still be internally consistent.
            manifest = json.loads(after)
            current = next(item for item in manifest["releases"] if item["version"] == "v5")
            self.assertEqual(current["validationSummary"]["termCount"], 429)

    def test_mention_relations_are_exact_word_boundary_and_conservative(self) -> None:
        # Pins the documented conservative-migration contract: only exact case-insensitive
        # label occurrences (word-boundary matched) become `mentions`; substrings, plurals,
        # aliases and stronger relations are NOT inferred.
        terms = [
            {"id": "term-markov", "term": "Markov blanket"},
            {"id": "term-energy", "term": "Free energy"},
        ]
        self_id = "term-other"
        found = {rel["target"] for rel in ontology.mention_relations(
            "The Markov blanket is central; Markov blankets differ. Markovian talk is loose.",
            self_id,
            terms,
        )}
        # Exact occurrence matches; the plural "Markov blankets" does not match the label
        # boundary, and "Markovian" must not be captured as a substring.
        self.assertEqual(found, {"term-markov"})
        self.assertNotIn("term-energy", found)

        found2 = {rel["target"] for rel in ontology.mention_relations(
            "FREE ENERGY minimizes surprise.", self_id, terms,
        )}
        self.assertEqual(found2, {"term-energy"})

        # The owning term's own label is never a self-mention.
        self.assertNotIn(self_id, found)

    def test_audit_csv_reports_duplicates_without_importing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "audit.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=ontology.SOURCE_COLUMNS)
                writer.writeheader()
                for label in ("A+B", "A B", "Same", "same"):
                    writer.writerow({
                        "List": "Core",
                        "Tag": "Action",
                        "Term": label,
                        "Proposed Definition 1": "definition",
                        "Proposed Definition 2": "",
                        "Correct Examples": "example",
                        "Incorrect Examples": "",
                        "Connections": "",
                    })
            report = ontology.audit_csv(csv_path)
        self.assertFalse(report["valid"])
        self.assertEqual(len(report["duplicateLabels"]), 1)
        self.assertEqual(len(report["generatedIdCollisions"]), 2)

    def test_audit_csv_reports_malformed_unreadable_and_unusable_input(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "historical.csv"
            missing = ontology.audit_csv(path)
            self.assertFalse(missing["valid"])
            self.assertIn("cannot read CSV file", missing["errors"][0])

            header = ",".join(ontology.SOURCE_COLUMNS)
            path.write_text(f'{header}\nCore,Action,"unterminated\n', encoding="utf-8")
            malformed = ontology.audit_csv(path)
            self.assertFalse(malformed["valid"])
            self.assertIn("malformed CSV", malformed["errors"][0])

            path.write_text(f"{header}\nSupplement,,α,,,,,\n", encoding="utf-8")
            unusable = ontology.audit_csv(path)
            self.assertFalse(unusable["valid"])
            self.assertIn("cannot generate a stable ID", unusable["errors"][0])

    def test_external_migration_output_path_is_supported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "migrated.json"
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/ontology.py"),
                    "migrate-csv",
                    str(ROOT / "Ontology_v5_May_25_2023.csv"),
                    "--output",
                    str(output),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(output), result.stdout)

    def test_schema_files_and_sidecar_task_are_present(self) -> None:
        source_schema = json.loads((ROOT / "schemas/source-v2.json").read_text(encoding="utf-8"))
        export_schema = json.loads((ROOT / "schemas/export-v2.json").read_text(encoding="utf-8"))
        self.assertEqual(source_schema["$defs"]["term"]["properties"]["id"]["pattern"], ontology.ID_PATTERN.pattern)
        self.assertEqual(export_schema["properties"]["schemaVersion"]["const"], "2.0")
        manifest_schema = json.loads((ROOT / "schemas/manifest-v2.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest_schema["properties"]["schema"]["const"], ontology.MANIFEST_SCHEMA)
        bridge_schema = ontology.read_json(self.paths["gnn_terms_schema"])
        self.assertEqual(bridge_schema["properties"]["schema"]["const"], ontology.GNN_TERMS_SCHEMA)
        tasks = (ROOT / ".aii/config.d/tasks.yaml").read_text(encoding="utf-8")
        self.assertIn("python3 scripts/ontology.py validate --strict", tasks)
        self.assertIn("python3 scripts/ontology.py schema-check", tasks)

    def test_source_selection_is_explicitly_configured(self) -> None:
        self.assertEqual(self.config["paths"]["source"], "ontology.source.json")
        self.assertNotIn("latest", json.dumps(self.config).lower())

    def test_no_unfinished_active_surface_remains(self) -> None:
        self.assertFalse((ROOT / ("TO" + "DO.md")).exists())
        self.assertNotIn("work " + "in progress", (ROOT / "README.md").read_text(encoding="utf-8").lower())

    def test_generated_site_has_provenance_examples_and_neighborhoods(self) -> None:
        site = (ROOT / "site/index.html").read_text(encoding="utf-8")
        self.assertIn('id="provenance"', site)
        self.assertIn("Correct example", site)
        self.assertIn("Relation neighborhood", site)
        self.assertIn("source.sha256", site)
        payload = re.search(
            r'<script id="ontology-data" type="application/json">(.*?)</script>', site, flags=re.S
        )
        self.assertIsNotNone(payload)
        self.assertEqual(json.loads(payload.group(1)), self.export)

    def test_site_payload_escapes_script_terminators(self) -> None:
        export = json.loads(json.dumps(self.export))
        markup = "<!--<script></script><img src=x onerror=alert(1)>"
        export["terms"][0]["term"] = markup
        site = ontology.site_text(export)
        self.assertNotIn(markup, site)
        payload = re.search(
            r'<script id="ontology-data" type="application/json">(.*?)</script>', site, flags=re.S
        )
        self.assertIsNotNone(payload)
        self.assertNotIn("<", payload.group(1))
        self.assertEqual(json.loads(payload.group(1))["terms"][0]["term"], markup)

    def test_site_requires_one_template_marker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            template = Path(directory) / "ontology_site.html"
            with patch.object(ontology, "__file__", str(template.with_name("ontology.py"))):
                for content in ("<html></html>", "@@ONTOLOGY_DATA@@ @@ONTOLOGY_DATA@@"):
                    with self.subTest(content=content):
                        template.write_text(content, encoding="utf-8")
                        with self.assertRaisesRegex(ontology.OntologyError, "exactly one"):
                            ontology.site_text(self.export)

    def test_gnn_terms_bridge_is_generated_and_current(self) -> None:
        expected = ontology.gnn_terms_text(self.source, self.config, self.paths)
        self.assertTrue(
            ontology.write_atomic(self.paths["gnn_terms"], expected, check=True)
        )
        document = ontology.read_json(self.paths["gnn_terms"])
        self.assertEqual(document["schema"], ontology.GNN_TERMS_SCHEMA)
        self.assertEqual(document["release"], self.source["release"])
        self.assertEqual(document["source"]["sha256"], ontology.sha256(self.paths["source"]))
        self.assertEqual(document["export"]["sha256"], ontology.sha256(self.paths["export"]))

    def test_gnn_terms_projection_and_mapping_rule(self) -> None:
        document = ontology.read_json(self.paths["gnn_terms"])
        source_ids = {term["id"]: term for term in self.source["terms"]}
        self.assertEqual(set(document["terms"]), {term["term"] for term in self.source["terms"]})
        self.assertEqual(document["counts"]["terms"], len(self.source["terms"]))
        for label, entry in document["terms"].items():
            self.assertEqual(entry["id"], source_ids[entry["id"]]["id"])
            self.assertEqual(source_ids[entry["id"]]["term"], label)
        declared = document["declared"]
        self.assertEqual(len(declared), document["counts"]["declaredLabels"])
        resolved = {label: entry for label, entry in declared.items() if entry["status"] == "resolved"}
        unresolved = [label for label, entry in declared.items() if entry["status"] == "unresolved"]
        self.assertEqual(len(resolved), document["counts"]["resolvedDeclaredLabels"])
        self.assertEqual(len(unresolved), document["counts"]["unresolvedDeclaredLabels"])
        self.assertEqual(len(resolved) + len(unresolved), 64)
        for label, entry in resolved.items():
            term = source_ids[entry["id"]]
            self.assertEqual(entry["match"], "normalized-label")
            self.assertEqual(entry["ontologyTerm"], term["term"])
            self.assertIn(
                ontology.normalize_label(label),
                {ontology.normalize_label(value) for value in [term["term"], *term["aliases"]]},
            )
        for entry in declared.values():
            if entry["status"] == "unresolved":
                self.assertIsNone(entry["id"])
                self.assertIsNone(entry["match"])
                self.assertIsNone(entry["ontologyTerm"])
        mapping_targets = [entry["id"] for entry in declared.values() if entry["id"]]
        mapping_targets += [entry["id"] for entry in document["terms"].values()]
        self.assertTrue(all(target.startswith("term-") for target in mapping_targets))
        self.assertFalse(any(target.startswith("obo:") for target in mapping_targets))

        for label in ("LikelihoodMapping", "LikelihoodMatrix"):
            self.assertEqual(
                declared[label],
                {"status": "resolved", "id": "term-likelihood", "match": "normalized-label",
                 "ontologyTerm": "Likelihood"},
            )
        for modality in range(3):
            self.assertEqual(declared[f"LikelihoodMatrixModality{modality}"]["status"], "unresolved")

        self.assertEqual(declared["Prior"]["id"], "term-prior")
        self.assertEqual(declared["PriorOverHiddenStates"], declared["Prior"])
        self.assertIn("Prior over Hidden States", source_ids["term-prior"]["aliases"])
        for spelling in ("Prior over Hidden States", "PRIOR  OVER hidden states", "PriorOverHiddenStates"):
            self.assertEqual(ontology.normalize_label(spelling), "prioroverhiddenstates")
        # The final s is significant. Only the plural compound is declared.
        self.assertEqual(ontology.normalize_label("Prior over Hidden State"), "prioroverhiddenstate")
        self.assertNotIn("PriorOverHiddenState", declared)
        for label in ("PriorOverHiddenStatesFactor0", "PriorOverHiddenStatesFactor1",
                      "PosteriorBelief", "LogPreferenceVector", "PolicyVector"):
            self.assertEqual(declared[label]["status"], "unresolved", label)

    def test_gnn_alias_preview_matches_isolated_regeneration(self) -> None:
        """Remove one alias at a time and replay its exact effect on all declarations."""
        for term_id, alias, label, control in (
            ("term-likelihood", "Likelihood Matrix", "LikelihoodMatrix", "LikelihoodMapping"),
            ("term-prior", "Prior over Hidden States", "PriorOverHiddenStates", "Prior"),
        ):
            with self.subTest(alias=alias):
                self.check_alias_replay(term_id, alias, label, control)

    def check_alias_replay(self, term_id: str, alias: str, label: str, control: str) -> None:
        current = ontology.read_json(self.paths["gnn_terms"])
        source = ontology.read_json(self.paths["source"])
        term = next(t for t in source["terms"] if t["id"] == term_id)
        self.assertIn(alias, term["aliases"])
        term["aliases"].remove(alias)
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            paths = dict(self.paths, source=Path(tmp) / "source.json", export=Path(tmp) / "export.json",
                         gnn_terms=Path(tmp) / "bridge.json")
            paths["source"].write_text(ontology.canonical_json(source), encoding="utf-8")
            export = ontology.build_export(source, self.config, paths["source"])
            paths["export"].write_text(ontology.canonical_json(export), encoding="utf-8")
            original = ontology.gnn_terms_document(source, self.config, paths)
            paths["gnn_terms"].write_text(ontology.canonical_json(original), encoding="utf-8")
            watched = [paths[key] for key in ("source", "export", "gnn_terms", "gnn_declared_labels")]
            before = [ontology.sha256(p) for p in watched]
            with patch.object(preview_gnn_alias.ontology, "configured_paths", return_value=paths):
                with contextlib.redirect_stdout(out):
                    self.assertEqual(preview_gnn_alias.main(["--protect-resolved", term_id, alias]), 0)
                report = json.loads(out.getvalue())
                self.assertEqual(preview_gnn_alias.gnn_alias_preview(self.config, term_id, alias), report)
            self.assertEqual(report["basis"]["bridgeSha256"], ontology.sha256(paths["gnn_terms"]))
            self.assertEqual([ontology.sha256(p) for p in watched], before)
        self.assertTrue(report["hypothetical"])
        self.assertEqual(set(report), {
            "hypothetical", "basis", "proposal", "existingOccurrences",
            "resolvedBefore", "resolvedAfter", "changes",
        })
        self.assertEqual(report["proposal"], {
            "id": term_id, "alias": alias, "normalized": ontology.normalize_label(label),
        })
        self.assertEqual(report["basis"]["declaredSha256"], ontology.sha256(self.paths["gnn_declared_labels"]))
        self.assertEqual(report["existingOccurrences"], [])
        change, = report["changes"]
        self.assertEqual(change["label"], label)
        self.assertEqual(change["before"], original["declared"][label])
        self.assertEqual(change["before"]["status"], "unresolved")
        self.assertIsNone(change["before"]["id"])
        self.assertEqual(change["after"], original["declared"][control])
        self.assertEqual(change["after"]["id"], term_id)
        self.assertEqual(current["declared"], {**original["declared"], label: change["after"]})
        self.assertEqual(report["resolvedAfter"], current["counts"]["resolvedDeclaredLabels"])
        self.assertEqual(report["resolvedAfter"], report["resolvedBefore"] + 1)

    def run_alias_preview_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "scripts.preview_gnn_alias", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_gnn_alias_preview_can_remove_unique_matches(self) -> None:
        # Even two spellings on the same record destroy uniqueness.
        for owner, existing, alias, label in (
            ("term-likelihood", "Likelihood Mapping", "Likelihood-Mapping", "LikelihoodMapping"),
            ("term-likelihood", "Likelihood Matrix", "Likelihood-Matrix", "LikelihoodMatrix"),
            ("term-prior", "Prior over Hidden States", "Prior-over-Hidden-States", "PriorOverHiddenStates"),
        ):
            for term_id in (owner, "term-transition"):
                with self.subTest(alias=alias, term_id=term_id):
                    ordinary = self.run_alias_preview_cli(term_id, alias)
                    guarded = self.run_alias_preview_cli("--protect-resolved", term_id, alias)
                    self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                    self.assertEqual(guarded.returncode, 1, guarded.stderr)
                    self.assertEqual(guarded.stdout, ordinary.stdout)
                    report = json.loads(guarded.stdout)
                    self.assertEqual(report["existingOccurrences"],
                                     [{"id": owner, "name": existing}])
                    change, = report["changes"]
                    self.assertEqual(change["label"], label)
                    self.assertEqual(change["before"]["id"], owner)
                    self.assertEqual(change["after"], {
                        "status": "unresolved", "id": None, "match": None, "ontologyTerm": None,
                    })
                    self.assertEqual(report["resolvedAfter"], report["resolvedBefore"] - 1)

    def test_gnn_alias_batch_protects_matches_even_when_gains_offset_losses(self) -> None:
        watched = ("source", "export", "gnn_terms", "gnn_declared_labels")
        digests = {key: ontology.sha256(self.paths[key]) for key in watched}
        bridge = ontology.read_json(self.paths["gnn_terms"])
        args = ("term-likelihood", "Likelihood-Matrix", "--also", "term-policy", "Policy Vector")
        ordinary = self.run_alias_preview_cli(*args)
        guarded = self.run_alias_preview_cli(*args, "--protect-resolved")
        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
        self.assertEqual(guarded.returncode, 1, guarded.stderr)
        self.assertEqual(guarded.stdout, ordinary.stdout)
        report = json.loads(guarded.stdout)
        self.assertEqual(set(report), {
            "hypothetical", "basis", "proposals", "resolvedBefore", "resolvedAfter", "changes",
        })
        self.assertTrue(report["hypothetical"])
        self.assertEqual(report["basis"], {
            "sourceSha256": digests["source"],
            "bridgeSha256": digests["gnn_terms"],
            "declaredSha256": digests["gnn_declared_labels"],
            "matchRule": bridge["matchRule"],
        })
        self.assertEqual({key: ontology.sha256(self.paths[key]) for key in watched}, digests)
        self.assertEqual(report["proposals"], [
            {
                "id": "term-likelihood", "alias": "Likelihood-Matrix", "normalized": "likelihoodmatrix",
                "existingOccurrences": [{"id": "term-likelihood", "name": "Likelihood Matrix"}],
            },
            {
                "id": "term-policy", "alias": "Policy Vector", "normalized": "policyvector",
                "existingOccurrences": [],
            },
        ])
        self.assertEqual(report["resolvedBefore"], bridge["counts"]["resolvedDeclaredLabels"])
        self.assertEqual(report["resolvedAfter"], report["resolvedBefore"])
        loss, gain = report["changes"]
        self.assertEqual(loss, {
            "label": "LikelihoodMatrix", "before": bridge["declared"]["LikelihoodMatrix"],
            "after": {"status": "unresolved", "id": None, "match": None, "ontologyTerm": None},
        })
        self.assertEqual(gain, {
            "label": "PolicyVector", "before": bridge["declared"]["PolicyVector"],
            "after": bridge["declared"]["Policy"],
        })

    def test_gnn_alias_batch_accepts_option_like_spellings_after_separator(self) -> None:
        args = ("--", "term-likelihood", "-Likelihood-Matrix", "term-policy", "--protect-resolved")
        ordinary = self.run_alias_preview_cli(*args)
        guarded = self.run_alias_preview_cli("--protect-resolved", *args)
        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
        self.assertEqual(guarded.returncode, 1, guarded.stderr)
        self.assertEqual(guarded.stdout, ordinary.stdout)
        report = json.loads(guarded.stdout)
        self.assertEqual(report["proposals"], [
            {
                "id": "term-likelihood", "alias": "-Likelihood-Matrix", "normalized": "likelihoodmatrix",
                "existingOccurrences": [{"id": "term-likelihood", "name": "Likelihood Matrix"}],
            },
            {
                "id": "term-policy", "alias": "--protect-resolved", "normalized": "protectresolved",
                "existingOccurrences": [],
            },
        ])
        change, = report["changes"]
        self.assertEqual(change["label"], "LikelihoodMatrix")
        self.assertEqual(change["before"]["id"], "term-likelihood")
        self.assertEqual(change["after"]["status"], "unresolved")

    def test_gnn_alias_batch_rejects_bad_positional_pairs_without_writes(self) -> None:
        watched = [self.paths[key] for key in ("source", "export", "gnn_terms", "gnn_declared_labels")]
        digests = [ontology.sha256(path) for path in watched]
        first = ("term-policy", "Policy Vector")
        for args, diagnostic in (
            ((*first, "--", "term-likelihood"), "expected complete TERM_ID ALIAS pairs"),
            ((*first, "term-likelihood", "Likelihood-Matrix"), "use -- before extra TERM_ID ALIAS pairs"),
            ((*first, "--", "term-likelihood", "---"), "alias has no letters or digits"),
        ):
            with self.subTest(args=args):
                invalid = self.run_alias_preview_cli(*args)
                self.assertEqual(invalid.returncode, 2, invalid.stderr)
                self.assertEqual(invalid.stdout, "")
                self.assertIn(diagnostic, invalid.stderr)
                self.assertEqual([ontology.sha256(path) for path in watched], digests)

    def test_gnn_alias_batch_applies_every_spelling_on_one_term(self) -> None:
        result = self.run_alias_preview_cli(
            "--protect-resolved", "term-likelihood", "Likelihood Matrix Modality 2",
            "--also", "term-likelihood", "Likelihood Matrix Modality 0",
            "--also", "term-likelihood", "Likelihood Matrix Modality 1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual([proposal["alias"] for proposal in report["proposals"]], [
            "Likelihood Matrix Modality 2", "Likelihood Matrix Modality 0", "Likelihood Matrix Modality 1",
        ])
        self.assertEqual(report["resolvedAfter"], report["resolvedBefore"] + 3)
        self.assertEqual([change["label"] for change in report["changes"]], [
            "LikelihoodMatrixModality0", "LikelihoodMatrixModality1", "LikelihoodMatrixModality2",
        ])
        for change in report["changes"]:
            self.assertEqual(change["before"]["status"], "unresolved")
            self.assertEqual(change["after"]["status"], "resolved")
            self.assertEqual(change["after"]["id"], "term-likelihood")

    def test_gnn_alias_batch_treats_shared_normalized_keys_as_jointly_ambiguous(self) -> None:
        for term_id in ("term-policy", "term-transition"):
            with self.subTest(term_id=term_id):
                result = self.run_alias_preview_cli(
                    "term-policy", "Policy Vector", "--also", term_id, "Policy-Vector",
                    "--protect-resolved",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["proposals"], [
                    {
                        "id": "term-policy", "alias": "Policy Vector", "normalized": "policyvector",
                        "existingOccurrences": [],
                    },
                    {
                        "id": term_id, "alias": "Policy-Vector", "normalized": "policyvector",
                        "existingOccurrences": [],
                    },
                ])
                self.assertEqual(report["resolvedAfter"], report["resolvedBefore"])
                self.assertEqual(report["changes"], [])

    def test_gnn_alias_preview_distinguishes_no_effect_and_invalid_proposals(self) -> None:
        guarded = self.run_alias_preview_cli("--protect-resolved", "term-likelihood", "UnusedCandidate")
        self.assertEqual(guarded.returncode, 0, guarded.stderr)
        self.assertEqual(json.loads(guarded.stdout)["changes"], [])
        invalid = self.run_alias_preview_cli("--protect-resolved", "term-absent", "Sketch")
        self.assertEqual(invalid.returncode, 2, invalid.stderr)
        self.assertEqual(invalid.stdout, "")
        self.assertIn("unknown term ID: term-absent", invalid.stderr)
        for term_id, alias, diagnostic in (
            ("term-absent", "Sketch", "unknown term ID: term-absent"),
            ("term-policy", "!!!", "alias has no letters or digits"),
            ("term-likelihood", "Likelihood Matrix", "duplicate label/alias"),
            ("term-transition", "POLICY   VECTOR", "duplicate label/alias"),
        ):
            with self.subTest(later_alias=alias):
                invalid = self.run_alias_preview_cli(
                    "term-policy", "Policy Vector", "--also", term_id, alias,
                )
                self.assertEqual(invalid.returncode, 2, invalid.stderr)
                self.assertEqual(invalid.stdout, "")
                self.assertIn(diagnostic, invalid.stderr)
        for target, alias in (("term-absent", "Sketch"), ("term-likelihood", "---"),
                              ("term-likelihood", "Likelihood Mapping"), ("term-likelihood", "Likelihood Matrix"),
                              ("term-prior", "PRIOR over hidden states")):
            with self.subTest(target=target, alias=alias), self.assertRaises(preview_gnn_alias.ontology.OntologyError):
                preview_gnn_alias.gnn_alias_preview(self.config, target, alias)
        with tempfile.TemporaryDirectory() as tmp:
            stale = Path(tmp) / "bridge.json"
            stale.write_text("{}\n", encoding="utf-8")
            with patch.object(preview_gnn_alias.ontology, "configured_paths", return_value=dict(self.paths, gnn_terms=stale)):
                with self.assertRaisesRegex(preview_gnn_alias.ontology.OntologyError, "stale"):
                    preview_gnn_alias.gnn_alias_preview(self.config, "term-likelihood", "Likelihood-Matrix")
            self.assertEqual(stale.read_text(encoding="utf-8"), "{}\n")

    def test_gnn_terms_placeholder_uris_are_recorded_but_not_used(self) -> None:
        declared_input = ontology.load_gnn_declared_labels(self.paths["gnn_declared_labels"])
        self.assertEqual(len(declared_input["labels"]), 64)
        self.assertTrue(
            all(entry["declaredUri"].startswith("obo:") for entry in declared_input["labels"])
        )
        self.assertIn("Neither prefix resolves", declared_input["source"]["uriPolicy"])

    def test_stale_gnn_terms_fail_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repo"
            copy_repository(copy)
            (copy / "GNN/act_inf_ontology_terms.json").write_text("{}\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(copy / "scripts/ontology.py"), "validate", "--strict"],
                cwd=copy,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("generated GNN terms are stale", result.stderr)

    def test_gnn_terms_check_mode_rejects_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repo"
            copy_repository(copy)
            artifact = copy / "GNN/act_inf_ontology_terms.json"
            artifact.write_text("{}\n", encoding="utf-8")
            stale = subprocess.run(
                [sys.executable, str(copy / "scripts/ontology.py"), "gnn-terms", "--check"],
                cwd=copy,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(stale.returncode, 2)
            self.assertIn("generated GNN terms are stale", stale.stderr)
            refreshed = subprocess.run(
                [sys.executable, str(copy / "scripts/ontology.py"), "gnn-terms"],
                cwd=copy,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(refreshed.returncode, 0, refreshed.stderr)

    def test_gnn_declared_labels_input_rejects_duplicates_and_bad_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            document = json.loads(
                (ROOT / "GNN/declared-labels.json").read_text(encoding="utf-8")
            )
            document["labels"].append({"label": "hiddenstate", "declaredUri": None})
            path = Path(directory) / "declared-labels.json"
            path.write_text(ontology.canonical_json(document), encoding="utf-8")
            with self.assertRaises(ontology.OntologyError):
                ontology.load_gnn_declared_labels(path)

            document = json.loads(
                (ROOT / "GNN/declared-labels.json").read_text(encoding="utf-8")
            )
            document["source"]["sha256"] = "not-a-digest"
            path.write_text(ontology.canonical_json(document), encoding="utf-8")
            with self.assertRaises(ontology.OntologyError):
                ontology.load_gnn_declared_labels(path)

    def test_gnn_terms_require_current_export(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "repo"
            copy_repository(copy)
            export_path = copy / "ontology.json"
            export_path.write_text("{}\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(copy / "scripts/ontology.py"), "gnn-terms"],
                cwd=copy,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("generated export is stale", result.stderr)


class OntologyAdmissionTests(unittest.TestCase):
    def test_config_requires_complete_release_identity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ontology.toml"
            path.write_text(
                'schema_version = 2\n[paths]\n[release]\nversion = "v5"\n'
                'date = "2023-05-25"\n[validation]\n',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ontology.OntologyError, "release.label"):
                ontology.load_config(path)

    def setUp(self) -> None:
        self.config = ontology.load_config()
        self.source = ontology.read_json(ontology.configured_paths(self.config)["source"])

    def invoke(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(root / "scripts/ontology.py"), *arguments],
            cwd=root, capture_output=True, text=True, check=False,
        )

    def test_sync_refuses_archive_changes_without_rebaselining(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            path = root / "releases.json"
            before = path.read_bytes()
            manifest = json.loads(before)
            archived = next(r for r in manifest["releases"] if r["status"] == "archived")
            artifact = root / archived["path"] / archived["artifacts"][0]["path"]
            changed = artifact.read_bytes() + b"\nchanged evidence\n"
            artifact.write_bytes(changed)
            result = self.invoke(root, "sync-manifest")
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("hash mismatch", result.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(artifact.read_bytes(), changed)

    def test_sync_updates_only_current_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            path = root / "releases.json"
            before = json.loads(path.read_text(encoding="utf-8"))
            current = next(r for r in before["releases"] if r["status"] == "current")
            export = next(a for a in current["artifacts"] if a["path"] == "ontology.json")
            export["sha256"] = "0" * 64
            path.write_text(ontology.canonical_json(before), encoding="utf-8")
            result = self.invoke(root, "sync-manifest")
            self.assertEqual(result.returncode, 0, result.stderr)
            after = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(
                [r for r in after["releases"] if r["status"] == "archived"],
                [r for r in before["releases"] if r["status"] == "archived"],
            )
            current = next(r for r in after["releases"] if r["status"] == "current")
            export = next(a for a in current["artifacts"] if a["path"] == "ontology.json")
            self.assertEqual(export["sha256"], ontology.sha256(root / "ontology.json"))

    def test_sync_rejects_stale_generated_artifacts_without_rebaselining(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            path = root / "releases.json"
            original = path.read_bytes()
            export = root / "ontology.json"
            export.write_bytes(export.read_bytes().replace(b"\n", b"\r\n"))
            result = self.invoke(root, "sync-manifest")
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("generated export is stale", result.stderr)
            self.assertEqual(path.read_bytes(), original)

    def test_manifest_requires_configured_artifacts_at_their_real_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            path = root / "releases.json"
            manifest = json.loads(path.read_bytes())
            current = next(r for r in manifest["releases"] if r["status"] == "current")
            current["path"] = "shadow"
            for artifact in current["artifacts"]:
                relative = artifact["path"]
                shadow = root / "shadow" / relative
                shadow.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / relative, shadow)
            path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
            result = self.invoke(root, "validate")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("missing configured artifact ontology.source.json", result.stderr)

            current["path"] = "."
            current["artifacts"][0]["kind"] = "document"
            path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
            result = self.invoke(root, "validate")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("ontology.source.json must have kind source", result.stderr)

    def test_check_missing_target_does_not_create_parent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "absent/nested/result.json"
            self.assertFalse(ontology.write_atomic(target, "{}\n", check=True))
            self.assertFalse(target.parent.exists())
            self.assertTrue(ontology.write_atomic(target, "{}\n"))
            self.assertEqual(target.read_text(encoding="utf-8"), "{}\n")

    def test_nested_source_shapes_have_classified_errors(self) -> None:
        cases = [
            ("status", []), ("list", {}), ("tag", []),
            ("definitions", ["bad"]), ("examples", "bad"), ("relations", None),
            ("relations", [{"target": "term-unknown", "type": {}}]),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                source = json.loads(json.dumps(self.source))
                source["terms"][0][field] = value
                self.assertTrue(ontology.validate_source(source, self.config))
                with self.assertRaises(ontology.OntologyError):
                    ontology.quality_report(source, self.config)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            source = json.loads(json.dumps(self.source))
            source["terms"][0]["status"] = []
            (root / "ontology.source.json").write_text(ontology.canonical_json(source), encoding="utf-8")
            result = self.invoke(root, "validate", "--strict")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("status is not allowed", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_ordinary_commands_reject_omitted_nullable_fields_and_bad_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            source = json.loads(json.dumps(self.source))
            term = source["terms"][0]
            del term["tag"]
            del term["definitions"]["secondary"]
            del term["connectionsText"]
            term["provenance"]["sourceRow"] = True
            (root / "ontology.source.json").write_text(ontology.canonical_json(source), encoding="utf-8")
            for command in ("build", "export-csv", "validate", "report"):
                with self.subTest(command=command):
                    result = self.invoke(root, command)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn("Traceback", result.stderr)
                    diagnostics = result.stdout if command == "report" else result.stderr
                    for field in ("tag", "definitions.secondary", "connectionsText", "provenance.sourceRow"):
                        self.assertIn(f"terms[1].{field} must be", diagnostics)
                    if command == "report":
                        self.assertIn("errors", json.loads(result.stdout))

    def test_bad_configuration_and_schema_metadata_are_classified(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            config_path = root / "ontology.toml"
            config = config_path.read_text(encoding="utf-8")
            for old, new, diagnostic in (
                ('export = "ontology.json"', "export = 42", "paths.export"),
                ('export = "ontology.json"', 'export = "./ontology.source.json"', "refer to the same file"),
                ('allowed_tags = [', 'allowed_tags = [1, ', "validation.allowed_tags"),
            ):
                config_path.write_text(config.replace(old, new), encoding="utf-8")
                result = self.invoke(root, "validate")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn(diagnostic, result.stderr)
            config_path.write_text(config, encoding="utf-8")
            schema_path = root / "schemas" / "source-v2.json"
            schema = json.loads(schema_path.read_bytes())
            schema["properties"] = None
            schema_path.write_text(ontology.canonical_json(schema), encoding="utf-8")
            result = self.invoke(root, "validate")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("schema identifier mismatch", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_nested_manifest_shapes_are_reported_without_tracebacks(self) -> None:
        original = ontology.read_json(ontology.configured_paths(self.config)["manifest"])
        for field, value in (
            ("artifacts", None), ("status", []), ("validationSummary", {"status": {}}),
            ("artifacts", [{"path": [], "kind": {}}]),
            ("artifacts", [{"path": "ontology\u0000.json", "kind": "export"}]),
        ):
            with self.subTest(field=field):
                manifest = json.loads(json.dumps(original))
                current = next(r for r in manifest["releases"] if r["status"] == "current")
                current[field] = value
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "releases.json"
                    path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
                    self.assertTrue(ontology.validate_manifest(path, self.config))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            copy_repository(root)
            original["releases"].insert(0, None)
            (root / "releases.json").write_text(ontology.canonical_json(original), encoding="utf-8")
            result = self.invoke(root, "validate", "--strict")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must be an object", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_release_label_and_date_must_agree(self) -> None:
        for field, value in (("label", "Different label"), ("date", "2024-01-01")):
            with self.subTest(field=field):
                source = json.loads(json.dumps(self.source))
                source["release"][field] = value
                errors = ontology.validate_source(source, self.config)
                self.assertIn(f"source release {field} does not match ontology.toml", errors)
                manifest = ontology.read_json(ontology.configured_paths(self.config)["manifest"])
                current = next(r for r in manifest["releases"] if r["status"] == "current")
                current[field] = value
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "releases.json"
                    path.write_text(ontology.canonical_json(manifest), encoding="utf-8")
                    self.assertIn(
                        f"current release {field} does not match ontology.toml",
                        ontology.validate_manifest(path, self.config),
                    )


class WorklogConventionTests(unittest.TestCase):
    """The documented worklog convention is enforced, not only asserted in prose."""

    def test_worklog_is_hyphenated_and_root_todo_is_absent(self) -> None:
        self.assertTrue((ROOT / "TO-DO.md").is_file())
        self.assertFalse(
            (ROOT / "TODO.md").exists(),
            "use the hyphenated TO-DO.md worklog; a root TODO.md is disallowed",
        )


if __name__ == "__main__":
    unittest.main()
