"""Exercise decoded dimension entities inside the renderer, including stored text and gaps."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ezdwg
from PIL import Image

LABEL = r"\U+76F4\U+5F84\U+230032"
RENDER = """
import json
from dwg_docx.render._engine import render
meta = render("dims.dwg", "dims.png")
print(json.dumps([meta["dimensions"], meta["alerts"], meta["font_used"], meta["reject"]]))
"""


def dimension_sheet(path, *, remote=False):
    # ezdwg 0.24 writes true DIMENSION objects in AC1015. Exercise the engine
    # directly without expanding the public API's AC1027/AC1032 input contract.
    doc = ezdwg.new("AC1015")
    model = doc.modelspace()
    model.add_line((0, 0), (45, 0))
    if remote:
        model.add_line((-2_000_000_000, 1_500_000_000), (3_000_000_000, -1_000_000_000))
    for n, direction in enumerate([(1, 0, 0), (0, 1, 0), (1, 0, 0), None]):
        y = 8 + 14 * n
        entity = model.add_linear_dim((0, y), (0, y - 6), (32, y - 6), text=LABEL)
        if direction is None:
            continue
        block = doc.blocks[entity.dxf["geometry"]]
        (text,) = block.query("TEXT")
        block.delete(text)
        mid = entity.dxf["text_midpoint"]
        block.add_mtext(LABEL, mid, char_height=2.5, attachment_point=5, text_direction=direction)
        if n == 2:
            block.add_line((0, mid[1]), (13, mid[1]))
            block.add_line((19, mid[1]), (32, mid[1]))
    doc.save(path)


class MixedDimensions(unittest.TestCase):
    def test_reading_reaches_glyphs_without_measurement_substitution(self):
        # AC1015 supplies real decoded dimensions for this internal renderer test.
        code = """
import json
from unittest.mock import patch
from dwg_docx.render import _adapter as adapter
from dwg_docx.render._engine import render

paint = adapter.er._draw_text
def reference(ax, pos, text, *args, **kwargs):
    return paint(ax, pos, "L=40", *args, **kwargs)

def observe(name, output, detailed=False, artist=paint):
    with patch.object(adapter.er, "_draw_text", wraps=artist) as draw:
        result = render(name + ".dwg", output, detailed=detailed)
    return [result["reject"], [c.args[2] for c in draw.call_args_list], result["output"]]

print(json.dumps([observe("override", "literal.png"), observe("measured", "measured.png"),
                  observe("override", "trace.png", detailed=True),
                  observe("override", "reference.png", artist=reference)]))
"""
        with tempfile.TemporaryDirectory() as tmp:
            for name, label in (("override", "L=40"), ("measured", "36.656")):
                doc = ezdwg.new("AC1015")
                doc.modelspace().add_linear_dim((0, 12), (0, 0), (36.65599896, 0), text=label)
                doc.save(Path(tmp) / (name + ".dwg"))
            env = dict(os.environ, DWG_DOCX_CHILD="1", MPLCONFIGDIR=tmp)
            env.pop("DWG_DOCX_FONTS", None)
            data = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", code], cwd=tmp, env=env, timeout=60
            )
        literal, measured, traced, reference = json.loads(data)
        self.assertEqual(literal[:2], [False, ["L=40"]])
        self.assertEqual(measured[:2], [False, ["36.656"]])
        self.assertNotEqual(literal[2], measured[2])
        self.assertEqual(traced, literal)
        self.assertEqual(literal[2], reference[2])

    def test_extreme_span_keeps_original_scale_and_optional_proof(self):
        code = """
import json
from pathlib import Path
from dwg_docx.render._engine import render
a = render("dims.dwg", "first.png", detailed=False)
assert not Path("proof.png").exists()
b = render("dims.dwg", "again.png", review="proof.png")
assert a["output"] == b["output"] and a["alerts"] == b["alerts"]
print(json.dumps([b["bounds"], b["alerts"], b["dimension_checks"], b["reject"]]))
"""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "dims.dwg"
            dimension_sheet(src, remote=True)
            before = src.read_bytes()
            env = dict(os.environ, DWG_DOCX_CHILD="1", MPLCONFIGDIR=tmp)
            env.pop("DWG_DOCX_FONTS", None)
            data = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", code], cwd=tmp, env=env, timeout=60
            )
            bounds, alerts, checks, rejected = json.loads(data)
            self.assertFalse(rejected)
            self.assertGreaterEqual(bounds[2], 5_000_000_000)
            self.assertGreaterEqual(bounds[3], 2_500_000_000)
            self.assertEqual(src.read_bytes(), before)
            self.assertIn("review-subpixel-dimension", alerts)
            self.assertIn("review-no-ink-dimension", alerts)
            self.assertEqual(len(checks), 4)
            self.assertTrue(all(0 < r["height_px"] < 1 for r in checks))
            with Image.open(Path(tmp) / "proof.png") as im:
                self.assertEqual(im.size, (960, 468))
                for x, y in [(0, 52), (480, 52), (0, 260), (480, 260)]:
                    panel = im.crop((x + 16, y + 40, x + 464, y + 192))
                    self.assertGreater(sum(panel.convert("L").histogram()[:128]), 30)

    def test_decoded_labels_keep_anchor_rotation_and_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            dimension_sheet(Path(tmp) / "dims.dwg")
            env = dict(os.environ, DWG_DOCX_CHILD="1", MPLCONFIGDIR=tmp)
            env.pop("DWG_DOCX_FONTS", None)
            data = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", RENDER], cwd=tmp, env=env, timeout=60
            )
        rows, alerts, fonts, rejected = json.loads(data)
        self.assertFalse(rejected)
        self.assertFalse({"missing-glyph", "renderer-warning", "dimension-not-drawn"} & set(alerts))
        self.assertTrue(fonts)
        self.assertEqual(len(rows), 4)
        rows.sort(key=lambda row: row["pos"][1])
        for row in rows:
            self.assertTrue(row["drawn"])
            self.assertEqual(row["effective"], "直径⌀32")
        self.assertEqual(rows[-1]["mode"], "raw")
        sizes = []
        for row in rows[:3]:
            self.assertEqual(row["mode"], "anonymous-mtext")
            left, bottom, right, top = row["label_bounds"]
            self.assertAlmostEqual((left + right) / 2, row["pos"][0])
            self.assertAlmostEqual((bottom + top) / 2, row["pos"][1])
            sizes.append((right - left, top - bottom))
        self.assertAlmostEqual(rows[1]["angle"], 90)
        self.assertAlmostEqual(sizes[0][0], sizes[1][1])
        self.assertAlmostEqual(sizes[0][1], sizes[1][0])
        self.assertLess(rows[2]["width_scale"], 1)
        self.assertAlmostEqual(sizes[2][0], 6 * 0.94)
        self.assertAlmostEqual(sizes[2][1], sizes[0][1])
