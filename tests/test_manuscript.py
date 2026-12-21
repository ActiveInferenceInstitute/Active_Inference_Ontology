from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from tests.test_ontology import copy_repository

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("manuscript_cli", ROOT / "scripts" / "manuscript.py")
assert SPEC and SPEC.loader
manuscript = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manuscript)


def authored_equation_count() -> int:
    text = (manuscript.RESOLVED / "combined.md").read_text(encoding="utf-8")
    return len(re.findall(r"^\$\$[ \t]+\{#eq:", text, flags=re.MULTILINE))


class ManuscriptPipelineTests(unittest.TestCase):
    def test_generated_variables_preserve_release_counts(self) -> None:
        variables = json.loads(manuscript.VARIABLES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(variables["TERM_COUNT"], 429)
        self.assertEqual(variables["VFE_NATS"], "0.693147")
        self.assertEqual(variables["EFE_NATS"], "0.143841")
        self.assertEqual(variables["GFE_NATS"], "0.823959")
        self.assertIn(manuscript.FUNCTIONAL_PROGRAM, manuscript.render_input_paths())
        self.assertEqual(variables["RELATION_COUNT"], 238)
        self.assertEqual(variables["TAG_COUNT"], 8)
        self.assertEqual(variables["lists"], {"Core": 64, "Entailed": 73, "Supplement": 292})
        self.assertEqual(variables["RELEASE_DATE"], "2023-05-25")
        self.assertEqual(variables["MANUSCRIPT_DATE"], manuscript.read_edition()["date"])
        self.assertEqual(variables["MENTION_MISMATCH_COUNT"], 0)
        self.assertEqual(variables["GNN_RESOLVED_COUNT"], 17)
        self.assertEqual(variables["GNN_UNRESOLVED_COUNT"], 47)
        self.assertEqual(
            (variables["EGO_INCOMING_COUNT"], variables["EGO_OUTGOING_COUNT"], variables["EGO_NEIGHBOR_COUNT"]),
            (3, 8, 10),
        )
        self.assertEqual(variables["LONGEST_MENTION_EDGE_COUNT"], 172)
        self.assertEqual(variables["GNN_CASEFOLD_RESOLVED_COUNT"], 8)
        counts = ("GNN_SHARED_COUNT", "GNN_BRIDGE_ONLY_COUNT", "GNN_CASEFOLD_ONLY_COUNT", "GNN_NEITHER_COUNT")
        self.assertEqual([variables[key] for key in counts], [8, 9, 0, 47])
        self.assertEqual(sum(variables[key] for key in counts), variables["GNN_DECLARED_COUNT"])
        declared = json.loads(manuscript.GNN_BRIDGE.read_text(encoding="utf-8"))["declared"]
        ids = {label: row["id"] for label, row in declared.items() if row["status"] == "resolved"}
        self.assertEqual(ids["Preference"], ids["Preferences"])
        self.assertEqual(ids["LikelihoodMapping"], ids["LikelihoodMatrix"])
        self.assertEqual(ids["Prior"], ids["PriorOverHiddenStates"])
        self.assertEqual(variables["GNN_TARGET_COUNT"], len(set(ids.values())))
        self.assertEqual(variables["GNN_TARGET_COUNT"], 14)
        # An additional alias can destroy uniqueness after spaces are stripped.
        ontology, source, *_ = manuscript.ontology_state(strict=True)
        source["terms"][0]["aliases"].append("Ac tion")
        keys = [
            ontology.normalize_label(label)
            for term in source["terms"] for label in (term["term"], *term["aliases"])
        ]
        self.assertEqual(keys.count(ontology.normalize_label("Action")), 2)
        for label in declared:
            if keys.count(ontology.normalize_label(label)) != 1:
                declared[label] = {"status": "unresolved"}
        stats = manuscript.load_local_program(manuscript.ANALYSIS_PROGRAM).analysis_variables(
            source, {"declared": declared},
        )
        self.assertEqual([stats[key] for key in counts], [7, 9, 1, 47])
        self.assertEqual(variables["mixing"]["outgoing"], {"Core": 212, "Entailed": 0, "Supplement": 26})
        self.assertEqual(variables["mixing"]["incoming"], {"Core": 111, "Entailed": 48, "Supplement": 79})
        self.assertIn("| Incoming | 111 | 48 | 79 | 238 |", variables["TABLE_RELATION_MIXING"])

    def test_refresh_uses_local_day_and_checks_replay_the_recorded_edition(self) -> None:
        class TestClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2031, 1, 1, 1, 30, tzinfo=UTC).astimezone(tz)

        config = manuscript.load_yaml(manuscript.MANUSCRIPT / "config.yaml")
        recorded = manuscript.read_edition()
        with patch.object(manuscript, "datetime", TestClock):
            fresh = manuscript.select_edition(config, check=False, edition_date=None)
            self.assertEqual(fresh["date"], "2030-12-31")
            self.assertEqual(manuscript.select_edition(config, check=True, edition_date=None), recorded)
            explicit = manuscript.select_edition(config, check=False, edition_date="2025-04-03")
            self.assertEqual(explicit["date"], "2025-04-03")
        self.assertEqual(manuscript.load_yaml(manuscript.NATIVE_CONFIG)["paper"]["date"], recorded["date"])
        self.assertEqual(manuscript.load_yaml(manuscript.PANDOC_METADATA)["date"], recorded["date"])
        with self.assertRaisesRegex(manuscript.ManuscriptError, "invalid manuscript date"):
            manuscript.select_edition(config, check=False, edition_date="2025-02-30")

    def test_generated_cover_assets_include_vector_and_raster_editions(self) -> None:
        self.assertIn(b"<svg", manuscript.COVER_SVG.read_bytes())
        self.assertTrue(manuscript.COVER_PDF.read_bytes().startswith(b"%PDF"))
        self.assertTrue(manuscript.COVER_PNG.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        receipt = manuscript.read_render_receipt("pdf")
        paths = {entry["path"] for entry in receipt["context"]["inputs"]}
        for path in (manuscript.EDITION_PATH, manuscript.COVER_PROGRAM, *manuscript.COVER_ASSETS):
            self.assertIn(path.relative_to(ROOT).as_posix(), paths)

    def test_generation_is_current_and_figures_are_deterministic(self) -> None:
        with patch.dict(os.environ, {"MANUSCRIPT_PORTABLE_CHECK": "1"}), patch.object(
            manuscript, "figure_bytes", side_effect=AssertionError("portable checks must skip rasterization")
        ):
            self.assertEqual(manuscript.generate(check=True), [])
        _, source, export, release, report = manuscript.ontology_state(strict=True)
        values = manuscript.flatten_variables(source, export, release, report)
        self.assertEqual(
            manuscript.figure_bytes("metadata_completeness", values, source),
            manuscript.figure_bytes("metadata_completeness", values, source),
        )

    def test_committed_figures_are_valid_pngs_on_the_expected_canvas(self) -> None:
        # Rasterized bytes are host-dependent, so the committed figure assets get a
        # structural check instead: PNG signature, the body or opening canvas at 160 dpi,
        # and 8-bit RGBA samples.
        import struct

        import numpy as np
        from PIL import Image

        # Both the cover and diagrams use neutral inks and one red accent.
        # The two low channels of the red ink differ by six levels.
        for path in [manuscript.COVER_PNG, *(
            manuscript.FIGURES / f"{name}.png" for name, *_ in manuscript.FIGURE_SPECS
        )]:
            with self.subTest(figure=path.name), Image.open(path) as image:
                r, g, b = np.moveaxis(np.asarray(image.convert("RGB"), dtype=np.int16), -1, 0)
                self.assertTrue(np.all(r >= np.maximum(g, b)))
                self.assertLessEqual(np.abs(g - b).max(), 6)
                self.assertGreater((r - g).max(), 100)

        for name, _, section in manuscript.FIGURE_SPECS:
            path = manuscript.FIGURES / f"{name}.png"
            self.assertTrue(path.is_file(), f"figure missing: {path.name}")
            data = path.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", f"not a PNG: {path.name}")
            expected = (1120, 1120) if section in manuscript.FRONTMATTER_FILES else (1280, 720)
            self.assertEqual(struct.unpack(">II", data[16:24]), expected, f"unexpected canvas: {path.name}")
            self.assertEqual((data[24], data[25]), (8, 6), f"unexpected PNG format: {path.name}")

    def test_figure_bytes_ignore_ambient_rcparams(self) -> None:
        # A host matplotlibrc only seeds the ambient rcParams, so overriding them here
        # stands in for one. text.hinting is the setting known to change the bytes.
        import matplotlib

        _, source, export, manifest, report = manuscript.ontology_state(strict=True)
        values = manuscript.flatten_variables(source, export, manifest, report)
        names = [name for name, *_ in manuscript.FIGURE_SPECS]
        with matplotlib.rc_context():
            matplotlib.rcdefaults()
            baseline = {name: manuscript.figure_bytes(name, values, source) for name in names}
        hostile = {
            "font.family": ["serif"],
            "font.size": 14,
            "figure.dpi": 200,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "lines.linewidth": 4,
            "axes.grid": True,
        }
        def styling() -> dict[str, object]:
            # figure_bytes selects the Agg backend; only the styling must not leak.
            return {key: value for key, value in matplotlib.rcParams.items() if not key.startswith("backend")}

        for hinting in ("no_hinting", "force_autohint"):
            with self.subTest(hinting=hinting), matplotlib.rc_context({**hostile, "text.hinting": hinting}):
                before = styling()
                for name in names:
                    self.assertEqual(manuscript.figure_bytes(name, values, source), baseline[name], name)
                self.assertEqual(styling(), before, "figure_bytes leaked rcParams")

    def test_template_sections_and_labels_are_valid(self) -> None:
        self.assertEqual(manuscript.validate_document_structure(), [])
        self.assertEqual(manuscript.validate_references_and_labels(), [])
        self.assertEqual(manuscript.validate_claim_ledger(), [])

    def test_manifest_tampering_is_detected_without_repo_write(self) -> None:
        manifest = json.loads(manuscript.MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["artifacts"][0]["sha256"] = "0" * 64
        errors = manuscript.validate_manifest_document(manifest, require_rendered=True)
        self.assertTrue(any("manifest hash mismatch" in error for error in errors))

    def test_manifest_shape_and_closure_are_fail_closed(self) -> None:
        manifest = json.loads(manuscript.MANIFEST_PATH.read_text(encoding="utf-8"))
        empty = {
            "schema": manifest["schema"],
            "release": manifest["release"],
            "source": manifest["source"],
            "inputs": [],
            "counts": manifest["counts"],
            "sections": manifest["sections"],
            "figures": manifest["figures"],
            "formats": manifest["formats"],
            "artifacts": [],
        }
        errors = manuscript.validate_manifest_document(empty, require_rendered=True)
        self.assertTrue(any("missing paths" in error for error in errors))

        malformed = json.loads(json.dumps(manifest))
        malformed["inputs"] = [{}]
        errors = manuscript.validate_manifest_document(malformed, require_rendered=True)
        self.assertTrue(any("inputs[1].path" in error for error in errors))

        unsafe = json.loads(json.dumps(manifest))
        unsafe["inputs"][0]["path"] = "../outside"
        errors = manuscript.validate_manifest_document(unsafe, require_rendered=True)
        self.assertTrue(any("must stay within the repository" in error for error in errors))

    def test_manifest_counts_and_figure_input_provenance_are_checked(self) -> None:
        manifest = json.loads(manuscript.MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["counts"]["terms"] += 1
        errors = manuscript.validate_manifest_document(manifest, require_rendered=True)
        self.assertTrue(any("counts do not match ontology" in error for error in errors))
        registry = json.loads(manuscript.REGISTRY_PATH.read_text(encoding="utf-8"))
        self.assertTrue(all(manuscript.HASH_PATTERN.fullmatch(entry["input_sha256"]) for entry in registry))

    def test_rendered_formats_are_nonempty_and_well_formed(self) -> None:
        pdf = manuscript.OUTPUT / "pdf" / "active_inference_ontology.pdf"
        html = manuscript.OUTPUT / "html" / "active_inference_ontology.html"
        docx = manuscript.OUTPUT / "docx" / "active_inference_ontology.docx"
        epub = manuscript.OUTPUT / "epub" / "active_inference_ontology.epub"
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
        self.assertIn("The Active Inference Ontology", html.read_text(encoding="utf-8"))
        self.assertEqual(docx.read_bytes()[:2], b"PK")
        self.assertEqual(epub.read_bytes()[:2], b"PK")
        self.assertGreater(pdf.stat().st_size, 1000)
        metadata = json.loads(manuscript.PANDOC_METADATA.read_text(encoding="utf-8"))
        author = "Daniel Ari Friedman"
        institute = "Active Inference Institute"
        self.assertEqual(metadata["author"], [author])
        self.assertEqual(metadata["affiliation"], [institute])
        web = html.read_text(encoding="utf-8")
        self.assertIn(f'<meta name="author" content="{author}"', web)
        self.assertIn(institute, web)
        for path, metadata_xml in ((docx, "docProps/core.xml"), (epub, "EPUB/content.opf")):
            with self.subTest(format=path.suffix), zipfile.ZipFile(path) as archive:
                properties = ElementTree.fromstring(archive.read(metadata_xml))
                self.assertEqual([e.text for e in properties.findall(".//{*}creator")], [author])

    @unittest.skipUnless(shutil.which("pdftotext"), "Poppler pdftotext is needed to inspect physical PDF pages")
    def test_pdf_cover_and_visual_plates_use_the_first_five_pages(self) -> None:
        result = subprocess.run(
            ["pdftotext", "-f", "1", "-l", "7", str(manuscript.publication_path("pdf")), "-"],
            check=True, text=True, capture_output=True,
        )
        pages = result.stdout.split("\f")
        self.assertEqual(len(pages[:7]), 7)
        expected = (
            "The Active Inference Ontology", "Vocabulary portrait", "A directed term network",
            "One record across the release", "Matching GNN labels", "Contents", "Abstract",
        )
        for page, heading in zip(pages[:7], expected, strict=True):
            self.assertIn(heading, page)
        self.assertIn("Manuscript date " + manuscript.read_edition()["date"], pages[0])
        self.assertIn("Daniel Ari Friedman", pages[0])
        self.assertIn("Active Inference Institute", pages[0])
        for index, page in enumerate(pages[1:5], start=1):
            self.assertIn(f"Figure {index}:", page)

    @unittest.skipUnless(shutil.which("pdfimages"), "Poppler pdfimages is needed to inspect cover objects")
    def test_pdf_cover_has_no_raster_objects(self) -> None:
        result = subprocess.run(
            ["pdfimages", "-f", "1", "-l", "1", "-list", str(manuscript.publication_path("pdf"))],
            check=True, text=True, capture_output=True,
        )
        self.assertNotRegex(result.stdout, r"(?m)^\s*1\s+\d+\s+(image|smask)\b")

    def test_rendered_web_and_epub_preserve_links_math_and_figure_alternatives(self) -> None:
        html = manuscript.publication_path("html").read_text(encoding="utf-8")
        alternative = manuscript.cover_alternative(manuscript.load_yaml(manuscript.MANUSCRIPT / "config.yaml"))
        self.assertIn(f'alt="{alternative}"', html)
        self.assertIn('src="data:image/svg+xml;base64,', html)
        self.assertIn('math[display="block"]', html)
        self.assertIn('overflow-x: auto', html)
        with zipfile.ZipFile(manuscript.publication_path("epub")) as archive:
            epub = "\n".join(
                archive.read(name).decode("utf-8")
                for name in archive.namelist()
                if name.startswith("EPUB/text/ch") and name.endswith(".xhtml")
            )
            cover = archive.read("EPUB/text/cover.xhtml").decode("utf-8")
            self.assertIn(alternative, cover)
            self.assertIn('aria-labelledby="ontology-cover-title"', cover)
            cover_date = archive.getinfo("EPUB/text/cover.xhtml").date_time[:3]
            self.assertEqual(tuple(map(int, manuscript.read_edition()["date"].split("-"))), cover_date)
        registry = json.loads(manuscript.REGISTRY_PATH.read_text(encoding="utf-8"))
        for edition, text in (("html", html), ("epub", epub)):
            with self.subTest(edition=edition):
                self.assertNotRegex(text, r"\[@[A-Za-z]")
                self.assertRegex(text, r'href="[^"]*#ref-gruber1993"')
                self.assertRegex(text, r'href="[^"]*#sec:methods"')
                self.assertRegex(text, r'href="[^"]*#eq:ontology-model"')
                self.assertEqual(len(re.findall(r'<math\b[^>]*\bdisplay="block"', text)), authored_equation_count())
                for role in ("Definition 1", "Definition 2", "Proposition 1"):
                    self.assertIn(role, text)
                positions = [text.index(f'id="{label}"') for label in (*manuscript.FRONTMATTER_LABELS, "sec:abstract")]
                self.assertEqual(positions, sorted(positions))
                for figure in registry:
                    self.assertIn(f'alt="{figure["metadata"]["alt_text"]}"', text)

    def test_rendered_docx_preserves_bookmarks_math_and_figure_alternatives(self) -> None:
        with zipfile.ZipFile(manuscript.publication_path("docx")) as archive:
            document = ElementTree.fromstring(archive.read("word/document.xml"))
            styles = ElementTree.fromstring(archive.read("word/styles.xml"))
        namespaces = {
            "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
            "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
            "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
        }
        word = "{" + namespaces["w"] + "}"
        colors = styles.findall(".//w:style//w:color", namespaces)
        self.assertEqual({c.get(word + "val") for c in colors}, {"A31319", "111111"})
        self.assertFalse(any(c.get(word + "themeColor") for c in colors))
        hyperlink = styles.find('.//w:style[@w:styleId="Hyperlink"]//w:color', namespaces)
        self.assertEqual(hyperlink.get(word + "val"), "A31319")
        text = "".join(element.text or "" for element in document.findall(".//w:t", namespaces))
        self.assertIn("Daniel Ari Friedman", text)
        self.assertIn("Active Inference Institute", text)
        self.assertIn("Gruber 1993", text)
        self.assertNotRegex(text, r"\[@[A-Za-z]")
        targets = {
            bookmark.get(word + "name") for bookmark in document.findall(".//w:bookmarkStart", namespaces)
        }
        links = {
            link.get(word + "anchor") for link in document.findall(".//w:hyperlink", namespaces)
        } - {None}
        self.assertTrue(links)
        self.assertLessEqual(links, targets)
        self.assertEqual(len(document.findall(".//m:oMathPara", namespaces)), authored_equation_count())
        for role in ("Definition 1", "Definition 2", "Proposition 1"):
            self.assertIn(role, text)
        registry = json.loads(manuscript.REGISTRY_PATH.read_text(encoding="utf-8"))
        alternatives = {image.get("descr") for image in document.findall(".//wp:docPr", namespaces)}
        cover_alt = manuscript.cover_alternative(manuscript.load_yaml(manuscript.MANUSCRIPT / "config.yaml"))
        self.assertEqual(alternatives, {cover_alt, *(entry["metadata"]["alt_text"] for entry in registry)})

    def test_active_lexical_hygiene_is_clean(self) -> None:
        self.assertEqual(manuscript.lexical_hygiene(), [])


class ManuscriptProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        # Resolve the temporary root: macOS links /var to /private/var, and the
        # isolated pipeline reports resolved paths.
        self.directory = Path(temporary.name).resolve()
        self.root = self.directory / "repo"
        copy_repository(self.root)
        spec = importlib.util.spec_from_file_location(
            "isolated_manuscript", self.root / "scripts/manuscript.py"
        )
        assert spec and spec.loader
        self.pipeline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.pipeline)
        # Start from an unrendered copy: the committed render receipts belong to
        # the real toolchain, and these tests publish their own with the fixture
        # renderer below.
        for fmt in self.pipeline.FORMATS:
            self.pipeline.render_receipt_path(fmt).unlink(missing_ok=True)
        self.tools = self.directory / "tools"
        self.tools.mkdir()
        program = (
            "#!" + sys.executable + "\n"
            "import pathlib, sys, zipfile\n"
            "if '--version' in sys.argv:\n"
            "    print('fixture renderer 1.0')\n"
            "    raise SystemExit(0)\n"
            "if pathlib.Path('render-failure').exists():\n"
            "    raise SystemExit(17)\n"
            "if pathlib.Path('render-content-warning').exists():\n"
            "    print('[WARNING] Could not fetch resource fixture.png', file=sys.stderr)\n"
            "args = sys.argv[1:]\n"
            "target = pathlib.Path(args[args.index('--output') + 1])\n"
            "config = pathlib.Path(args[args.index('--metadata-file') + 1])\n"
            "if target.suffix == '.docx':\n"
            "    with zipfile.ZipFile(target, 'w') as z:\n"
            "        z.writestr('word/styles.xml', '<w:styles/>')\n"
            "        z.writestr('word/document.xml', pathlib.Path(args[0]).read_bytes())\n"
            "else:\n"
            "    target.write_bytes(b'publication\\n' + pathlib.Path(args[0]).read_bytes() + config.read_bytes())\n"
            "if pathlib.Path('change-render-input').exists():\n"
            "    config.write_text(config.read_text() + '\\nkeywords: [changed]\\n')\n"
        )
        for name in ("pandoc", "pandoc-crossref"):
            tool = self.tools / name
            tool.write_text(program, encoding="utf-8")
            tool.chmod(0o700)
        previous_path = os.environ.get("PATH")
        self.addCleanup(self.restore_path, previous_path)
        os.environ["PATH"] = str(self.tools) + os.pathsep + (previous_path or "")

    @staticmethod
    def restore_path(value: str | None) -> None:
        if value is None:
            os.environ.pop("PATH", None)
        else:
            os.environ["PATH"] = value

    def invoke(self, *arguments: str) -> tuple[int, str]:
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            result = self.pipeline.main(arguments)
        return result, errors.getvalue()

    def receipt(self, fmt: str) -> dict:
        return json.loads(self.pipeline.render_receipt_path(fmt).read_text(encoding="utf-8"))

    def test_render_cli_publishes_only_rendered_format_provenance(self) -> None:
        original = self.pipeline.MANIFEST_PATH.read_bytes()
        result, errors = self.invoke("manifest")
        self.assertEqual(result, 2)
        self.assertIn("render provenance", errors)
        self.assertEqual(self.pipeline.MANIFEST_PATH.read_bytes(), original)
        result, errors = self.invoke("render", "--format", "html", "--date", "2026-11-26")
        self.assertEqual(result, 0, errors)
        pipeline = self.pipeline
        self.assertEqual(pipeline.read_edition()["date"], "2026-11-26")
        manifest = json.loads(pipeline.MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(manifest["formats"], ["html"])
        self.assertEqual(set(manifest["renders"]), {"html"})
        self.assertEqual(
            pipeline.validate_manifest_document(manifest, require_rendered=False), []
        )
        receipt = self.receipt("html")
        self.assertEqual(
            receipt["context"]["environment"]["SOURCE_DATE_EPOCH"],
            str(int(datetime(2026, 11, 26, tzinfo=UTC).timestamp())),
        )
        self.assertEqual(receipt["output"]["sha256"], pipeline.sha256(pipeline.publication_path("html")))
        self.assertEqual(
            receipt["context"]["toolchain"]["tools"]["pandoc"]["sha256"],
            pipeline.sha256(self.tools / "pandoc"),
        )
        required = {
            "docs/manuscript/config.yaml", "docs/manuscript/preamble.md",
            "docs/manuscript/output/manuscript/pandoc.yaml",
            "docs/manuscript/output/manuscript/preamble.tex",
            "scripts/manuscript.py", "scripts/ontology.py", "requirements-manuscript.txt",
        }
        self.assertTrue(required.issubset({r["path"] for r in receipt["context"]["inputs"]}))
        before = pipeline.MANIFEST_PATH.read_bytes()
        result, errors = self.invoke("manifest")
        self.assertEqual(result, 2)
        self.assertIn("render provenance", errors)
        self.assertEqual(pipeline.MANIFEST_PATH.read_bytes(), before)

    def test_partial_render_preserves_other_formats_stale_receipts(self) -> None:
        for fmt in ("html", "docx"):
            result, errors = self.invoke("render", "--format", fmt)
            self.assertEqual(result, 0, errors)
        pipeline = self.pipeline
        other_receipt = pipeline.render_receipt_path("docx").read_bytes()
        other_output = pipeline.publication_path("docx").read_bytes()
        config = pipeline.MANUSCRIPT / "config.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "\nkeywords: [changed]\n", encoding="utf-8")
        before = pipeline.MANIFEST_PATH.read_bytes()
        result, errors = self.invoke("manifest")
        self.assertEqual(result, 2)
        self.assertIn("stale", errors)
        self.assertEqual(pipeline.MANIFEST_PATH.read_bytes(), before)
        result, errors = self.invoke("render", "--format", "html")
        self.assertEqual(result, 0, errors)
        self.assertEqual(pipeline.render_receipt_path("docx").read_bytes(), other_receipt)
        self.assertEqual(pipeline.publication_path("docx").read_bytes(), other_output)
        manifest = json.loads(pipeline.MANIFEST_PATH.read_text(encoding="utf-8"))
        errors = pipeline.validate_manifest_document(manifest, require_rendered=False)
        self.assertTrue(any("docx render provenance is stale" in error for error in errors))
        self.assertFalse(any("html render provenance is stale" in error for error in errors))

    def test_input_closure_changes_cannot_be_certified_by_hash_refresh(self) -> None:
        result, errors = self.invoke("render", "--format", "html")
        self.assertEqual(result, 0, errors)
        pipeline = self.pipeline
        receipt = self.receipt("html")
        digest = pipeline.render_inputs_sha256(receipt["context"]["inputs"])
        with patch.dict(os.environ, {"MANUSCRIPT_PORTABLE_CHECK": "1"}):
            for extra in (("--date", "2026-12-01"), ("--format", "html")):
                result, errors = self.invoke("render", "--inputs-sha256", digest, *extra)
                self.assertEqual(result, 2)
                self.assertIn("checked inputs require", errors)
            with patch.object(pipeline, "render_format") as renderer, patch.object(pipeline, "write_manifest"):
                result, errors = self.invoke("render", "--format", "all", "--inputs-sha256", digest)
                self.assertEqual(result, 0, errors)
                self.assertEqual([args.args[0] for args in renderer.call_args_list], list(pipeline.FORMATS))
                self.assertTrue(all(args.kwargs["inputs_sha256"] == digest for args in renderer.call_args_list))
        paths = [
            pipeline.FIGURES / "gnn_bridge.png",
            pipeline.MANUSCRIPT / "03_methods.md",
            pipeline.MANUSCRIPT / "references.bib",
            pipeline.MANUSCRIPT / "preamble.md",
            pipeline.PANDOC_PREAMBLE,
            pipeline.MANUSCRIPT / "config.yaml",
            pipeline.FIGURES / "term_composition.png",
            self.root / "scripts/manuscript.py",
            self.root / "requirements-manuscript.txt",
        ]
        for path in paths:
            with self.subTest(path=path.relative_to(self.root)):
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b"\nchanged render input\n")
                    errors = pipeline.render_record_errors(receipt, "html", pipeline.render_input_records())
                    self.assertIn("html render provenance is stale: input closure differs", errors)
                    result, errors = self.invoke("render", "--inputs-sha256", digest)
                    self.assertEqual(result, 2)
                    self.assertIn("differ from the checked generation", errors)
                    self.assertEqual(path.read_bytes(), original + b"\nchanged render input\n")
                finally:
                    path.write_bytes(original)

    def test_manifest_detects_disagreement_with_standalone_receipt(self) -> None:
        result, errors = self.invoke("render", "--format", "html")
        self.assertEqual(result, 0, errors)
        pipeline = self.pipeline
        manifest = json.loads(pipeline.MANIFEST_PATH.read_text(encoding="utf-8"))
        receipt = self.receipt("html")
        receipt["context"]["toolchain"]["python"] = "different toolchain"
        receipt["sha256"] = hashlib.sha256(
            pipeline.canonical_json(receipt["context"]).encode("utf-8")
        ).hexdigest()
        receipt_path = pipeline.render_receipt_path("html")
        receipt_path.write_text(pipeline.canonical_json(receipt), encoding="utf-8")
        artifact = next(
            entry for entry in manifest["artifacts"]
            if entry["path"] == receipt_path.relative_to(self.root).as_posix()
        )
        artifact.update(sha256=pipeline.sha256(receipt_path), bytes=receipt_path.stat().st_size)
        self.assertIn(
            "html render receipt disagrees with manuscript manifest",
            pipeline.validate_manifest_document(manifest, require_rendered=False),
        )

    def test_missing_source_section_preserves_generated_manuscript(self) -> None:
        pipeline = self.pipeline
        paths = pipeline.generated_files()
        before = {path: path.read_bytes() for path in paths}
        (pipeline.MANUSCRIPT / pipeline.SECTION_FILES[-1]).unlink()
        result, errors = self.invoke("generate")
        self.assertEqual(result, 2)
        self.assertIn("missing manuscript source section", errors)
        self.assertEqual({path: path.read_bytes() for path in paths}, before)

    def test_failed_visual_generation_preserves_previous_edition(self) -> None:
        pipeline = self.pipeline
        paths = pipeline.generated_files()
        before = {path: path.read_bytes() for path in paths}
        with patch.object(pipeline, "figure_bytes", side_effect=pipeline.ManuscriptError("figure fixture failed")):
            result, errors = self.invoke("generate", "--date", "2026-11-26")
        self.assertEqual(result, 2)
        self.assertIn("figure fixture failed", errors)
        self.assertEqual({path: path.read_bytes() for path in paths}, before)

    def test_failed_or_changed_input_render_preserves_previous_publication(self) -> None:
        result, errors = self.invoke("render", "--format", "html")
        self.assertEqual(result, 0, errors)
        pipeline = self.pipeline
        paths = [
            pipeline.publication_path("html"), pipeline.render_receipt_path("html"),
            pipeline.MANIFEST_PATH,
        ]
        before = {path: path.read_bytes() for path in paths}
        for flag, message in (
            ("render-failure", "rendering failed"),
            ("render-content-warning", "rendering degraded manuscript content"),
            ("change-render-input", "changed during rendering"),
        ):
            with self.subTest(flag=flag):
                flag_path = self.root / flag
                flag_path.touch()
                try:
                    result, errors = self.invoke("render", "--format", "html")
                    self.assertEqual(result, 2)
                    self.assertIn(message, errors)
                    self.assertEqual({path: path.read_bytes() for path in paths}, before)
                finally:
                    flag_path.unlink()

    def test_manifest_and_claim_paths_reject_external_or_malformed_evidence(self) -> None:
        pipeline = self.pipeline
        outside = self.directory / "outside.txt"
        outside.write_text("evidence", encoding="utf-8")
        (self.root / "outside-link").symlink_to(outside)
        for value in (".", "./", "", [], None, "../outside.txt", str(outside), "outside-link", "\x00"):
            with self.subTest(value=value):
                path, error = pipeline._manifest_path(value, "evidence")
                self.assertIsNone(path)
                self.assertIsNotNone(error)
        citation = next(iter(pipeline.parse_bib(pipeline.MANUSCRIPT / "references.bib")))
        claim = {
            "id": "claim-one", "claim": "Fixture claim",
            "evidence": ["ontology.source.json"], "citations": [citation],
        }
        ledger = pipeline.DATA / "claim_ledger.yaml"
        ledger.write_text(json.dumps({"claims": [claim]}), encoding="utf-8")
        self.assertEqual(pipeline.validate_claim_ledger(), [])
        for field, value in (
            ("evidence", None), ("evidence", [3]), ("evidence", [str(outside)]),
            ("citations", "not-an-array"), ("citations", [{}]),
        ):
            with self.subTest(field=field, value=value):
                changed = {**claim, field: value}
                ledger.write_text(json.dumps({"claims": [changed]}), encoding="utf-8")
                self.assertTrue(pipeline.validate_claim_ledger())
        ledger.write_text(json.dumps({"claims": [claim, claim]}), encoding="utf-8")
        self.assertIn("duplicate claim id: claim-one", pipeline.validate_claim_ledger())


if __name__ == "__main__":
    unittest.main()
