"""Exercise scale, budget and aggregate visibility with synthetic vector paths."""

import unittest
from unittest.mock import Mock

from matplotlib.patches import PathPatch
from matplotlib.path import Path
from matplotlib.transforms import Affine2D

from dwg_docx import PreviewError
from dwg_docx.render._visibility import MAX_REVIEW, Label, inspect_labels, measure


def label(height, angle=0, width=16, nominal=None):
    matrix = Affine2D().scale(width, height).rotate_deg(angle).translate(1000, -20)
    path = matrix.transform_path(Path.unit_rectangle())
    return Label(42, PathPatch(path), angle, nominal)


class VisibilityTests(unittest.TestCase):
    def test_actual_height_uses_rotated_baseline(self):
        for angle in (0, 45, -73, 90):
            flags, height = measure(label(0.4, angle), Affine2D().scale(2))
            self.assertAlmostEqual(height, 0.8)
            self.assertIn("review-subpixel-dimension", flags)

    def test_exact_boundaries_and_nominal_height(self):
        scale = Affine2D()
        self.assertEqual(measure(label(6), scale)[0], set())
        self.assertEqual(measure(label(1), scale)[0], {"review-small-dimension"})
        self.assertEqual(measure(label(8, nominal=5), scale)[0], {"review-small-dimension"})
        self.assertIn("review-subpixel-dimension", measure(label(10, width=0.5), scale)[0])
        self.assertIn("dimension-not-drawn", measure(label(0), scale)[0])

    def test_aggregate_zero_and_nonzero_are_distinct(self):
        for changed in (False, True):
            canvas = Mock()
            canvas.buffer_rgba.side_effect = [b"aaa", b"aba" if changed else b"aaa"]
            labels = [label(0.25), label(0.5)]
            meta = dict(label_paths=labels, alerts=set(), detailed=False)
            inspect_labels(meta, Affine2D(), canvas)
            canvas.draw.assert_called_once_with()
            self.assertTrue(all(r.artist.get_visible() for r in labels))
            self.assertEqual("review-no-ink-dimension" in meta["alerts"], not changed)
            self.assertNotIn("dimension_checks", meta)
            self.assertNotIn("label_paths", meta)

    def test_visibility_restored_on_draw_error(self):
        tiny = label(0.2)
        canvas = Mock()
        canvas.buffer_rgba.return_value = b"aaa"
        canvas.draw.side_effect = RuntimeError("draw failed")
        meta = dict(label_paths=[tiny], alerts=set(), detailed=False)
        with self.assertRaisesRegex(RuntimeError, "draw failed"):
            inspect_labels(meta, Affine2D(), canvas)
        self.assertTrue(tiny.artist.get_visible())

    def test_review_limit_only_applies_to_explicit_sheet(self):
        canvas = Mock()
        labels = [label(2)] * (MAX_REVIEW + 1)
        meta = dict(label_paths=labels, alerts=set(), detailed=False)
        inspect_labels(meta.copy(), Affine2D(), canvas)
        self.assertEqual(meta["alerts"], {"review-small-dimension"})
        canvas.draw.assert_not_called()
        with self.assertRaises(PreviewError) as caught:
            inspect_labels(meta.copy(), Affine2D(), canvas, [])
        self.assertEqual(caught.exception.code, "dimension-review-limit")
