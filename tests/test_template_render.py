from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import manuscript, render_template


class NativeTemplateStagingTests(unittest.TestCase):
    def test_stage_uses_resolved_sections_frontmatter_cover_and_figure_registry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            output = render_template.stage_project(project)
            source = project / "docs" / "manuscript"
            names = set(manuscript.SECTION_FILES) | set(manuscript.FRONTMATTER_FILES)
            cover = Path("assets") / manuscript.COVER_PNG.name
            resolved = output / "manuscript"
            self.assertEqual(
                {path.name for path in source.iterdir()},
                names | set(render_template.AUXILIARY) | {cover.parts[0]},
            )
            self.assertEqual(
                {path.name for path in resolved.iterdir()},
                names | {cover.parts[0], "config.yaml"},
            )
            for name in names:
                self.assertEqual(
                    (resolved / name).read_bytes(),
                    (manuscript.RESOLVED / name).read_bytes(),
                )
            for directory in (source, resolved):
                self.assertEqual((directory / cover).read_bytes(), manuscript.COVER_PNG.read_bytes())
            config = (resolved / "config.yaml").read_text(encoding="utf-8")
            self.assertTrue(config.startswith("# Project-resolved config\n"))
            self.assertEqual(config, manuscript.NATIVE_CONFIG.read_text(encoding="utf-8"))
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
