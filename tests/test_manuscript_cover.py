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
        root = ET.fromstring(svg)
        texts = [element.text for element in root.iter("{http://www.w3.org/2000/svg}text")]
        self.assertEqual(
            texts[2:8], ["3", "canonical terms", "2", "directed mentions",
                         "3", "terms with a mention edge"]
        )
        self.source["terms"][1]["relations"].clear()
        revised = ET.fromstring(cover_bytes(self.source, "svg"))
        revised_texts = [element.text for element in revised.iter("{http://www.w3.org/2000/svg}text")]
        self.assertEqual(revised_texts[4:8], ["1", "directed mentions", "2",
                                             "terms with a mention edge"])

    def test_pdf_has_no_raster_images_and_png_is_generated_on_request(self) -> None:
        pdf = cover_bytes(self.source, "pdf")
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertNotIn(b"/Subtype /Image", pdf)
        self.assertTrue(cover_bytes(self.source, "png").startswith(b"\x89PNG\r\n\x1a\n"))
