from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import manuscript, render_template


class NativeTemplateStagingTests(unittest.TestCase):
    def test_stage_uses_numbered_resolved_sections_and_the_figure_registry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            output = render_template.stage_project(project)
            source = project / "docs" / "manuscript"
            self.assertEqual(
                {path.name for path in source.iterdir()},
                set(manuscript.SECTION_FILES) | set(render_template.AUXILIARY),
            )
            self.assertEqual(
                {path.name for path in (output / "manuscript").iterdir()},
                set(manuscript.SECTION_FILES),
            )
            for name in manuscript.SECTION_FILES:
                self.assertEqual(
                    (output / "manuscript" / name).read_bytes(),
                    (manuscript.RESOLVED / name).read_bytes(),
                )
            self.assertEqual(
                {path.name for path in (output / "figures").iterdir()},
                {"figure_registry.json", *(f"{spec[0]}.png" for spec in manuscript.FIGURE_SPECS)},
            )

    def test_render_requires_a_new_destination_before_working(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            evidence = destination / "existing.txt"
            evidence.write_text("previous render", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "new Template output directory"):
                render_template.render(destination, destination / "python", destination)
            self.assertEqual(evidence.read_text(encoding="utf-8"), "previous render")
