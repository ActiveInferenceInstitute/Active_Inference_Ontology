from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("documentation_checker", ROOT / "scripts/check_docs.py")
assert SPEC and SPEC.loader
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class DocumentationCheckerTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        # Use a canonical root just like the CLI, including on hosts with a symlinked tempdir.
        self.root = Path(temporary.name).resolve()
        original_root, original_index = checker.ROOT, checker.INDEX
        self.addCleanup(setattr, checker, "ROOT", original_root)
        self.addCleanup(setattr, checker, "INDEX", original_index)
        checker.ROOT = self.root
        checker.INDEX = self.root / "docs/documentation-index.md"

    def document(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def problems(self, path: Path) -> list[str]:
        return checker.check(path, {})[1]

    def test_hidden_authored_documents_are_checked_without_dependency_traversal(self) -> None:
        self.document(".aii/docs/guide.md", "[missing](absent.md)\n")
        self.document(".github/guide.md", "[missing](absent.md)\n")
        self.document("README.md", "# Read me\n")
        for directory in (".venv", "venv", "node_modules", "build", "Archived versions"):
            self.document(directory + "/ignored.md", "[broken](absent.md)\n")
        documents = checker.markdown_files()
        self.assertEqual(
            {p.relative_to(self.root).as_posix() for p in documents},
            {"README.md", ".aii/docs/guide.md", ".github/guide.md"},
        )
        problems = [problem for path in documents for problem in self.problems(path)]
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("unresolved link target" in problem for problem in problems))

    def test_code_heading_text_and_duplicate_anchors_resolve(self) -> None:
        self.document("target.md", "# `tool_name.py`\n# `tool_name.py`\n# _Emphasis_\n")
        source = self.document(
            "README.md",
            "[one](target.md#tool_namepy)\n[two](target.md#tool_namepy-1)\n"
            "[three](target.md#emphasis)\n",
        )
        self.assertEqual(self.problems(source), [])
        self.assertEqual(
            checker.anchors(self.root / "target.md"),
            {"tool_namepy", "tool_namepy-1", "emphasis"},
        )

    def test_fence_delimiters_and_inline_links_do_not_create_false_links(self) -> None:
        source = self.document(
            "README.md",
            "# Actual\n````python\n# Hidden\n```\n[hidden](absent.md)\n````\n"
            "`[inline](absent.md)`\n`{#invented}`\n`<a id=\"invented-html\">`\n"
            "~~~\n# Also hidden\n~~~\n",
        )
        self.assertEqual(self.problems(source), [])
        self.assertEqual(checker.anchors(source), {"actual"})

    def test_explicit_anchors_resolve_but_inline_examples_do_not(self) -> None:
        self.document(
            "target.md",
            "# Actual {#declared}\n<a id=\"live\"></a>\n"
            "`{#invented}`\n`<a id=\"invented-html\">`\n",
        )
        valid = self.document(
            "valid.md", "[declared](target.md#declared)\n[html](target.md#live)\n",
        )
        invalid = self.document(
            "invalid.md", "[literal](target.md#invented)\n[html literal](target.md#invented-html)\n",
        )
        self.assertEqual(self.problems(valid), [])
        self.assertEqual(len(self.problems(invalid)), 2)

    def test_exact_case_is_checked_before_filesystem_resolution(self) -> None:
        self.document("docs/Target.md", "# Target\n")
        wrong = self.document("README.md", "[wrong](docs/target.md#target)\n")
        errors = self.problems(wrong)
        self.assertEqual(len(errors), 1)
        self.assertIn("unresolved link target", errors[0])
        right = self.document("README.md", "[right](docs/Target.md#target)\n")
        self.assertEqual(self.problems(right), [])

    def test_link_destination_forms_resolve_from_nested_document(self) -> None:
        self.document(
            "details/paper (notes).md",
            "  ## File_name ###\n<a class='manual' id='custom'></a>\n",
        )
        self.document("details/paper(notes).md", "# Matched\n")
        source = self.document(
            "docs/guide.md",
            "[root](/details/paper%20(notes).md#file_name)\n"
            "[balanced](../details/paper(notes).md#matched (Title))\n"
            "[spaced]: </details/paper (notes).md#custom> \"Title [literal](absent.md)\"\n",
        )
        links, problems = checker.check(source, {})
        self.assertEqual([target for _, target in links], [
            "/details/paper%20(notes).md#file_name",
            "../details/paper(notes).md#matched",
            "/details/paper (notes).md#custom",
        ])
        self.assertEqual(problems, [])

    def test_comments_and_multibacktick_code_preserve_error_line_numbers(self) -> None:
        source = self.document(
            "README.md",
            "<!--\n```\n[hidden](absent.md)\n-->\n"
            "`` `[also hidden](absent.md)` ``\n"
            "[missing](other-(absent).md)\n",
        )
        self.assertEqual(self.problems(source), [
            "README.md:6: unresolved link target 'other-(absent).md'",
        ])

    def test_links_cannot_escape_repository(self) -> None:
        outside = self.document("outside.md", "# Outside\n")
        with patch.object(checker, "ROOT", self.root / "repository"):
            source = self.document("repository/README.md", "[escape](../outside.md)\n")
            (source.parent / "alias.md").symlink_to(outside)
            source.write_text(source.read_text(encoding="utf-8") + "[alias](alias.md)\n", encoding="utf-8")
            self.assertEqual(checker.markdown_files(), [source])
            self.assertEqual(len(self.problems(source)), 2)

    def test_unreadable_markdown_is_reported_in_json(self) -> None:
        self.document("README.md", "").write_bytes(b"\xff")
        self.document("docs/documentation-index.md", "[Index](documentation-index.md)\n")
        output = io.StringIO()
        with patch.object(checker.sys, "argv", ["check_docs.py", "--json"]), redirect_stdout(output):
            self.assertEqual(checker.main(), 1)
        report = json.loads(output.getvalue())
        self.assertEqual(report["documents"], 2)
        self.assertEqual(report["links"], 1)
        self.assertEqual(len(report["problems"]), 1)
        self.assertIn("README.md: unreadable:", report["problems"][0])


if __name__ == "__main__":
    unittest.main()
