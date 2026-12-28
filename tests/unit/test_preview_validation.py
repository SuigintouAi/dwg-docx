"""Exercise acceptance policy with synthetic masks, without loading the plotting backend."""

import io
import unittest
from collections import Counter
from types import SimpleNamespace

from PIL import Image

from dwg_docx import PreviewError
from dwg_docx.render._validation import validate


class ValidationTests(unittest.TestCase):
    def check_image(self, box=(4, 4, 20, 20), *, header=None, **changes):
        image = Image.new("L", (24, 24), 255)
        if box:
            image.paste(0, box)
        stream = io.BytesIO()
        image.save(stream, format="PNG")
        meta = dict(
            alerts=set(),
            detailed=False,
            types=Counter(),
            expanded=Counter(),
            bounds=[0, 0, 10, 8],
            insert_count=0,
            spline_count=0,
            warnings=[],
        )
        meta.update(changes)
        doc = SimpleNamespace(header_variables=lambda: header or {})
        fonts = SimpleNamespace(subs=set(), used=set(), unreadable_custom=set())
        validate(stream, doc, meta, fonts)
        return meta

    def test_sparse_boundary_and_touching_edge(self):
        self.assertFalse(self.check_image()["reject"])
        for box, alert in [((4, 4, 20, 19), "sparse-output"), ((0, 4, 16, 20), "touch-edge")]:
            with self.subTest(box=box):
                row = self.check_image(box)
                self.assertTrue(row["reject"])
                self.assertEqual(row["alerts"], [alert])

    def test_blank_or_missing_glyph_still_raises(self):
        with self.assertRaises(PreviewError) as blank:
            self.check_image(None)
        self.assertEqual(blank.exception.code, "blank-preview")
        with self.assertRaises(PreviewError) as missing:
            self.check_image(warnings=["Glyph 65 (A) missing from font"])
        self.assertEqual(missing.exception.code, "missing-glyph")
        self.assertEqual(missing.exception.details, ("U+0041",))

    def test_nonfatal_alerts_preserve_order_and_severity(self):
        row = self.check_image(
            alerts={"tiny-dash", "review-small-dimension", "pattern-fill"}, warnings=["diagnostic"]
        )
        self.assertFalse(row["reject"])
        self.assertEqual(
            row["alerts"],
            ["pattern-fill", "renderer-warning", "review-small-dimension", "tiny-dash"],
        )

    def test_incomplete_content_stays_rejected(self):
        for value in ("unresolved-dimension", "dimension-not-drawn", "open-fill"):
            with self.subTest(alert=value):
                self.assertTrue(self.check_image(alerts={value})["reject"])

    def test_counts_cover_nested_splines_without_paths(self):
        counts = dict(types=Counter(INSERT=1, SPLINE=1), expanded=Counter(SPLINE=2))
        self.assertFalse(self.check_image(insert_count=1, spline_count=3, **counts)["reject"])
        row = self.check_image(spline_count=2, **counts)
        self.assertTrue(row["reject"])
        self.assertEqual(row["alerts"], ["empty-insert", "incomplete-splines"])

    def test_extent_check_requires_insert(self):
        header = {"extmin": (0, 0), "extmax": (51, 1)}
        self.assertFalse(self.check_image(header=header)["reject"])
        row = self.check_image(header=header, types=Counter(INSERT=1), insert_count=1)
        self.assertTrue(row["reject"])
        self.assertEqual(row["alerts"], ["unresolved-block-extents"])
