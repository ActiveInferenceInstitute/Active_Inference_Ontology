from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GateReportTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "scripts").mkdir()
        (self.root / "tests").mkdir()
        shutil.copyfile(ROOT / "scripts/report_gate.py", self.root / "scripts/report_gate.py")
        (self.root / "ontology.source.json").write_text('{"terms": [{}]}', encoding="utf-8")
        runner = self.root / "run.sh"
        runner.write_text(
            """#!/usr/bin/env bash
case "$1" in
  --arms) printf '%s\\n' docs render bench all ;;
  docs) "$PYTHON" scripts/report_gate.py --check ;;
  *) exit 2 ;;
esac
""",
            encoding="utf-8",
        )
        runner.chmod(0o755)
        self.env = os.environ.copy()
        # A parent benchmark can set this for its docs arm. Each fixture checks
        # its own report from a clean environment.
        self.env.pop("ONTOLOGY_GATE_REPORT_CANDIDATE", None)

    def report(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "scripts/report_gate.py", *args],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_benchmark_recovers_missing_and_outdated_inventory(self) -> None:
        self.assertEqual(self.report("--check").returncode, 1)
        initial = self.report()
        self.assertEqual(initial.returncode, 0, initial.stdout + initial.stderr)

        (self.root / "tests/test_added.py").write_text(
            "import unittest\n"
            "class Added(unittest.TestCase):\n"
            "    def test_added(self):\n"
            "        pass\n",
            encoding="utf-8",
        )
        stale = self.report("--check")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("recorded regression_tests=0 but measured 1", stale.stdout)
        refreshed = self.report()
        self.assertEqual(refreshed.returncode, 0, refreshed.stdout + refreshed.stderr)
        self.assertEqual(self.report("--check").returncode, 0)

    def test_discovery_failures_do_not_publish_a_report(self) -> None:
        (self.root / "tests/test_broken.py").write_text(
            "raise ImportError('test discovery probe')\n", encoding="utf-8"
        )
        result = self.report()
        self.assertEqual(result.returncode, 1)
        self.assertIn("test discovery probe", result.stderr)
        self.assertFalse((self.root / "docs/_generated/gate.md").exists())
