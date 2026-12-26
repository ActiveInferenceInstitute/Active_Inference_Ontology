from __future__ import annotations

import unittest

from scripts.validate_gnn_conformance import _pip_bootstrap_diagnostic


class BootstrapDiagnosticTests(unittest.TestCase):
    def test_multiline_build_dependency_failure_uses_pip_exit_code(self) -> None:
        message = _pip_bootstrap_diagnostic(
            17,
            "",
            "× pip subprocess to install build dependencies did not run successfully.\n"
            "│ exit code: 1\n"
            "ERROR: No matching distribution found for build-input-label\n"
            "note: This error originates from a subprocess, and is likely not a problem with pip.\n",
        )
        self.assertTrue(
            message.startswith("installing the pinned GNN parser failed: pip exited with code 17;")
        )
        self.assertIn("could not install build dependencies", message)
        self.assertNotIn("build-input-label", message)

    def test_python_failure_on_stdout_survives_generic_stderr(self) -> None:
        message = _pip_bootstrap_diagnostic(
            1,
            "ERROR: Package 'stdout-label' requires a different Python: 3.11.9 not in '>=3.12'\n",
            "error: subprocess-exited-with-error (stderr-label)\n",
        )
        self.assertIn("unsupported Python version", message)
        self.assertNotIn("stdout-label", message)
        self.assertNotIn("stderr-label", message)
        self.assertNotIn("3.11.9", message)

    def test_python_incompatibility_explains_build_dependency_failure(self) -> None:
        message = _pip_bootstrap_diagnostic(
            1,
            "Installing build dependencies: finished with status 'error'\n",
            "ERROR: Package 'build-input-label' requires a different Python: 3.11.9 not in '>=3.12'\n",
        )
        self.assertIn("unsupported Python version", message)
        self.assertNotIn("could not install build dependencies", message)

    def test_git_source_failure_uses_fixed_diagnostic(self) -> None:
        fetch = "fatal: could not fetch inert-object-id from promisor remote\n"
        checkout = "warning: Clone succeeded, but checkout failed.\n"
        footer = (
            "error: subprocess-exited-with-error\n"
            "× git clone --filter=blob:none --quiet https://example.invalid/inert-repository "
            "/inert/path did not run successfully.\n"
            "│ exit code: 128\n"
        )
        for kind, stdout, stderr in (
            ("reported failure", "stdout-label\n", fetch + checkout + footer),
            ("fetch only", fetch, footer),
            ("checkout only", "", checkout + footer),
            ("pre-checkout failure", "", "fatal: repository 'inert-repository' not found\n" + footer),
        ):
            with self.subTest(kind=kind):
                self.assertEqual(
                    _pip_bootstrap_diagnostic(1, stdout, stderr),
                    "installing the pinned GNN parser failed: pip exited with code 1; "
                    "could not fetch or check out the Git source; "
                    "check access to the pinned repository and revision",
                )

    def test_git_install_context_without_clone_failure_uses_fallback(self) -> None:
        message = _pip_bootstrap_diagnostic(
            1,
            "Collecting inert-label @ git+https://example.invalid/inert-repository\n"
            "Cloning https://example.invalid/inert-repository to /inert/path\n",
            "Running command git clone --quiet https://example.invalid/inert-repository /inert/path\n"
            "error: subprocess-exited-with-error\n"
            "× Preparing metadata (pyproject.toml) did not run successfully.\n"
            "│ exit code: 1\n",
        )
        self.assertEqual(
            message,
            "installing the pinned GNN parser failed: pip exited with code 1; "
            "unclassified pip failure; check the pip environment and package index configuration",
        )

    def test_unknown_and_empty_outputs_share_a_fixed_fallback(self) -> None:
        empty = _pip_bootstrap_diagnostic(2, "", "")
        unknown = _pip_bootstrap_diagnostic(2, "stdout-label\n", "stderr-label\n")
        self.assertIn("pip exited with code 2; unclassified pip failure", empty)
        self.assertEqual(unknown, empty)


if __name__ == "__main__":
    unittest.main()
