from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

import matplotlib as mpl

from scripts.manuscript_cover import cover_bytes


class ManuscriptCoverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = {
            "release": {"version": "v-test"},
            "terms": [
                {"id": "term-alpha", "term": "Alpha", "list": "Core",
                 "relations": [{"type": "mentions", "target": "term-beta"}]},
                {"id": "term-beta", "term": "Beta", "list": "Entailed",
                 "relations": [{"type": "mentions", "target": "term-gamma"}]},
                {"id": "term-gamma", "term": "Gamma", "list": "Supplement", "relations": []},
            ],
        }

    def test_vector_counts_respond_to_source_data_and_ignore_local_styles(self) -> None:
        svg = cover_bytes(self.source, "svg")
        with mpl.rc_context({"text.color": "red", "font.size": 24}):
            self.assertEqual(cover_bytes(self.source, "svg"), svg)
        self.assertTrue(all(line == line.rstrip() for line in svg.splitlines()))
        def assert_counts(vector: bytes, edges: int, linked: int, core_hits: int) -> None:
            root = ET.fromstring(vector)
            texts = [element.text for element in root.iter("{http://www.w3.org/2000/svg}text")]
            for label, value in (("terms in the vocabulary", 3), ("Mentions", edges), ("Linked terms", linked)):
                self.assertEqual(texts[texts.index(label) - 1], str(value))
            self.assertIn(
                f"Core contains 1 of 3 terms and receives {core_hits} of {edges} directed mentions.", texts
            )

        assert_counts(svg, edges=2, linked=3, core_hits=0)
        self.source["terms"][1]["relations"].clear()
        assert_counts(cover_bytes(self.source, "svg"), edges=1, linked=2, core_hits=0)
        self.source["terms"][1]["relations"].append({"type": "mentions", "target": "term-alpha"})
        assert_counts(cover_bytes(self.source, "svg"), edges=2, linked=2, core_hits=1)

    def test_pdf_has_no_raster_images_and_png_is_generated_on_request(self) -> None:
        pdf = cover_bytes(self.source, "pdf")
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertNotIn(b"/Subtype /Image", pdf)
        self.assertTrue(cover_bytes(self.source, "png").startswith(b"\x89PNG\r\n\x1a\n"))
