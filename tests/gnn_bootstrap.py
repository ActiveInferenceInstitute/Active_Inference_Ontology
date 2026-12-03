"""GNN-arm integration test: run only after the pinned parser is installed.

The ordinary unit suite needs no parser; the GNN arm explicitly runs this module
rather than discovering it before provisioning its environment.
"""

from __future__ import annotations

import unittest

from gnn.importers import read_pin

from scripts.validate_gnn_conformance import (
    PIN_PATH,
    ConformanceError,
    bootstrap_pin,
    verify_installed_revision,
    verify_reviewed_uris,
)


class BootstrapConsistencyTests(unittest.TestCase):
    def test_bootstrap_pair_matches_shipped_reader(self) -> None:
        bootstrap = bootstrap_pin(PIN_PATH)
        pin = read_pin(PIN_PATH)
        normalized = (pin.repository, pin.commit)
        self.assertEqual(bootstrap, normalized)
        print(f"bootstrap pair: {bootstrap!r}; read_pin pair: {normalized!r}")

    def test_installed_origin_requires_the_exact_commit(self) -> None:
        repository, revision = bootstrap_pin(PIN_PATH)
        verify_installed_revision(repository, revision)
        with self.assertRaisesRegex(ConformanceError, "pinned repository and revision"):
            verify_installed_revision(repository, "0" * len(revision))

    def test_reviewed_uri_must_match_the_bundled_value(self) -> None:
        vocabulary = {"Observation": {"uri": "obo:ACTO_000003"}}
        labels = [{"label": "Observation", "declaredUri": "obo:ACTO_000003"}]
        verify_reviewed_uris(vocabulary, labels)
        labels[0]["declaredUri"] = "obo:ACTO_000001"
        with self.assertRaisesRegex(ConformanceError, "declaredUri for 'Observation'"):
            verify_reviewed_uris(vocabulary, labels)


if __name__ == "__main__":
    unittest.main()
