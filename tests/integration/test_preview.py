"""End-to-end preview and isolated drawing checks using synthetic content."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ezdwg
import numpy as np
from PIL import Image

import dwg_docx as api


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name)
        checks = Path(__file__).resolve().parents[1] / "fixtures/preview_checks.py"
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(checks)],
            cwd=tmp.name,
            env=dict(
                os.environ,
                DWG_DOCX_CHILD="1",
                MPLCONFIGDIR=tmp.name,
                MPLBACKEND="Agg",
                DWG_DOCX_FONTS="",
            ),
            capture_output=True,
            timeout=60,
        )
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace"))
        cls.checks = json.loads(result.stdout)

    def test_text_width_matches_identity_and_mirrored_blocks(self):
        for width, rotation, identity, mirrored in self.checks["widths"]:
            with self.subTest(width=width):
                self.assertLess(max(rotation, identity, mirrored), 1e-9)

    def preview_of(self, drawing, name):
        source = self.folder / (name + ".dwg")
        drawing.save(source)
        original = source.read_bytes()
        result = api.create_docx(source, source.with_suffix(".docx"))
        (item,) = api.list_drawings(result.output)
        self.assertEqual(item.data, original)
        self.assertEqual(source.read_bytes(), original)
        return item.preview

    def test_hidden_geometry_keeps_visible_png_and_rejects_empty_model(self):
        drawing = ezdwg.new("AC1032")
        block = drawing.blocks.new("hidden")
        block.add_line((0, 0), (1, 2))
        drawing.modelspace().add_blockref("hidden", (4, 1), invisible=True)
        with self.assertRaises(api.PreviewError) as ctx:
            self.preview_of(drawing, "hidden-only")
        self.assertEqual(ctx.exception.code, "empty-model")
        self.assertFalse((self.folder / "hidden-only.docx").exists())
        control = ezdwg.new("AC1032")
        for doc in (drawing, control):
            doc.modelspace().add_line((0, 0), (10, 8))
        plain = self.preview_of(control, "line")
        mixed = self.preview_of(drawing, "line-hidden")
        self.assertTrue(plain == mixed)

    def test_stored_width_yields_same_png_inside_and_outside_block(self):
        def label(name, width, in_block):
            drawing = ezdwg.new("AC1032")
            model = drawing.modelspace()
            model.add_line((0, 0), (10, 8))
            target = drawing.blocks.new("label") if in_block else model
            target.add_text("Test", (1, 1), height=1, width=width)
            if in_block:
                model.add_blockref("label", (0, 0))
            return self.preview_of(drawing, name)

        narrow = label("narrow", 0.7, False)
        self.assertTrue(narrow == label("in-block", 0.7, True))
        self.assertTrue(narrow != label("normal", 1.0, False))

    def test_pattern_ink_respects_hole(self):
        self.assertEqual(self.checks["inside"], 0)
        self.assertGreater(self.checks["outside"], 100)
        self.assertIn("pattern-fill", self.checks["alerts"])

    def test_solid_hatch_without_diagnostics(self):
        solid = self.checks["solid"]
        self.assertEqual(solid["alerts"], [])
        self.assertEqual(solid["hole"], 255)
        self.assertLess(solid["interior"], 100)
        self.assertFalse(solid["traced"])

    def test_worker_keeps_preview_without_collecting_geometry_traces(self):
        result = self.checks["trace"]
        self.assertTrue(result["same"])
        self.assertFalse(result["rejected"])
        self.assertEqual((result["paths"], result["texts"]), (1, 1))
        self.assertEqual(result["ordinary_trace"], [])

    def test_stored_readings_and_uncertain_fallbacks(self):
        results = self.checks["readings"]
        self.assertEqual(results["native"], [["L=40"], []])
        self.assertEqual(results["fallback"], [["L=40"], ["dimension-symbols"]])
        self.assertEqual(results["unowned"][0], ["L=40"])
        for key in ("conflict", "constraint", "unknown"):
            with self.subTest(key=key):
                texts, alerts = results[key]
                self.assertIn("unresolved-dimension", alerts)
                self.assertNotIn("10", texts)

    def test_both_tolerance_rows_are_drawn(self):
        result = self.checks["tolerance"]
        self.assertEqual(result["value"], "10+0.2^-0.1")
        self.assertEqual(result["alerts"], ["review-dimension-stack"])
        self.assertGreater(min(result["upper"], result["lower"]), 50)

    def test_dimension_width_fits_only_the_explicit_line_gap(self):
        full = self.checks["tolerance"]
        narrow = self.checks["narrow"]
        x0, y0, x1, y1 = narrow["box"]
        self.assertGreater(x0, 4.25)
        self.assertLess(x1, 5.75)
        self.assertAlmostEqual((x0 + x1) / 2, 5)
        self.assertAlmostEqual(y1 - y0, full["box"][3] - full["box"][1])
        self.assertEqual(narrow["value"], full["value"])
        self.assertIn("review-dimension-width", narrow["alerts"])

    def test_large_line_batch_keeps_extents_color_and_source(self):
        drawing = ezdwg.new("AC1032")
        space = drawing.modelspace()
        for i in range(4096):
            x, y = i % 64, i // 64
            space.add_line((x, y), (x + 0.6, y + 0.6))
        space.add_line((0, 70), (64, 70), color_index=5)
        src = self.folder / "lines.dwg"
        doc = self.folder / "lines.docx"
        drawing.save(src)
        api.create_docx(src, doc)
        (drawing,) = api.list_drawings(doc)
        self.assertEqual(drawing.data, src.read_bytes())
        with Image.open(io.BytesIO(drawing.preview)) as im:
            pixels = np.array(im.convert("RGB"))
        self.assertGreater(((pixels[:120, :, 2] > 230) & (pixels[:120, :, 0] < 100)).sum(), 1000)
        self.assertGreater((pixels[-120:, :, :].max(axis=2) < 180).sum(), 100)

    def test_multileader_keeps_notes_even_without_a_branch(self):
        self.assertEqual(self.checks["notes"], [["Label", "next"]] * 2)
        self.assertGreater(min(self.checks["ink"]), 100)
        self.assertEqual(self.checks["leader"], [[1, 2], [4, 4], [4.5, 4]])
        self.assertIn("review-MULTILEADER", self.checks["alerts"])

    def test_nested_block_blue_text_and_roundtrip(self):
        drawing = ezdwg.new("AC1032")
        inner = drawing.blocks.new("inner")
        inner.add_lwpolyline([(0, 0), (6, 0), (6, 3), (0, 3)], closed=True)
        inner.add_text("Blue", (1, 0.5), height=1, color_index=5)
        outer = drawing.blocks.new("outer")
        outer.add_blockref("inner", (2, 1))
        drawing.modelspace().add_blockref("outer", (3, 1), rotation=45)
        src = self.folder / "synthetic.dwg"
        doc = self.folder / "check.docx"
        drawing.save(src)
        api.create_docx(src, doc)
        (item,) = api.list_drawings(doc)
        self.assertEqual(item.data, src.read_bytes())
        with Image.open(io.BytesIO(item.preview)) as im:
            pixels = np.array(im.convert("RGB"))
        self.assertGreater(((pixels[:, :, 2] > 220) & (pixels[:, :, 0] < 50)).sum(), 500)
        self.assertGreater((pixels.max(axis=2) < 110).sum(), 500)
