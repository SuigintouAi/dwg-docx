"""Stored dimension labels and coordinate-level checks without a desktop client."""

import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from dwg_docx import PreviewError
from dwg_docx.render import _adapter
from dwg_docx.render.curves import Unsupported, attribute_index, dash_style, spline
from dwg_docx.render.dimensions import centered_gap, parse_label, stored_label, usable_raw_label


class DimensionTests(unittest.TestCase):
    def test_unverified_constraints_are_not_literal_readings(self):
        for text in ("L=40", "R = 0.50 mm", "⌀=10", "D=12,5", "custom"):
            self.assertTrue(usable_raw_label(text, []), text)
        for text in ("KEYwidth=40", "L=2*20", "L=A", "L=<>", "L=4=0", "=40", "L=12..5"):
            self.assertFalse(usable_raw_label(text, []), text)
        self.assertFalse(usable_raw_label("L=40", [object()]))

    def test_fallback_sends_exact_reading_to_text_artist(self):
        for kind in ("LINEAR", "ALIGNED", "RADIUS", "DIAMETER"):
            for measurement in (0, 36.65599896, None):
                row = dict(
                    dimtype=kind,
                    defpoint=(0, 10, 0),
                    defpoint2=(0, 0, 0),
                    defpoint3=(36, 0, 0),
                    text_midpoint=(18, 12, 0),
                    text="L=40.00 mm",
                    common={"actual_measurement": 25.1},
                )
                if measurement is not None:
                    row["actual_measurement"] = measurement
                original = deepcopy(row)
                with (
                    self.subTest(kind=kind, value=measurement),
                    patch.object(_adapter.er, "_draw_text") as draw,
                ):
                    _adapter.draw_dimension(Mock(), row, 0.25)
                    draw.assert_called_once()
                    self.assertEqual(draw.call_args.args[2], "L=40.00 mm")
                    self.assertEqual(row, original)

    def test_changed_resolution_stops_before_drawing(self):
        with (
            patch.object(_adapter.er, "_resolve_dimension_text", return_value="40"),
            patch.object(_adapter.er, "_draw_dimension") as paint,
            self.assertRaises(PreviewError) as ctx,
        ):
            _adapter.draw_dimension(Mock(), {"text": "L=40"}, 0.25)
        paint.assert_not_called()
        self.assertEqual(ctx.exception.code, "preview-rejected")
        self.assertIn("unresolved-dimension", ctx.exception.details)

    def test_gap_is_measured_in_rotated_text_coordinates(self):
        row = dict(attachment_point=5, text_midpoint=(10, 20), text_rotation=90, char_height=2)
        edges = [((10, 1), (10, 16)), ((10, 30), (10, 25)), ((0, 20), (8, 20))]
        self.assertAlmostEqual(centered_gap(row, edges), 8)
        self.assertIsNone(centered_gap(row, edges[:1]))
        self.assertIsNone(centered_gap(dict(row, attachment_point=1), edges))
        self.assertIsNone(centered_gap(row, edges + [((10, 13), (10, 27))]))

    def test_stored_units_and_symbols(self):
        cases = {
            r"\A1;{12,50}": "12,50",
            r"25\U+00B0": "25°",
            "20%%d": "20°",
            "%%c1.5": "⌀1.5",
            "R9.0": "R9.0",
            "2' [609.6mm]": "2' [609.6mm]",
            '8"': '8"',
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(parse_label(raw, "<>", 3).text, expected)

    def test_stack_preserves_signed_values_and_height(self):
        label = parse_label(r"\A2;15{\H0.5x;\S+0.2^-0.1;}", "", 3)
        self.assertEqual((label.prefix, label.upper, label.lower), ("15", "+0.2", "-0.1"))
        self.assertEqual((label.alignment, label.height, label.separator), (2, 1.5, "^"))
        self.assertEqual(parse_label(r"{\H1.25;\S10.5^9.5;}", "", 2).height, 1.25)
        self.assertEqual(parse_label(r"15{\H1;%%p0.3}", "", 2).text, "15±0.3")
        fraction = parse_label(r'3{\H1x;\S1#8;}"', "", 2)
        self.assertEqual(
            (fraction.prefix, fraction.upper, fraction.lower, fraction.suffix), ("3", "1", "8", '"')
        )

    def test_overrides_and_nonmatching_literals(self):
        self.assertEqual(parse_label(r"\A1;custom", "custom", 1).text, "custom")
        self.assertIsNone(parse_label("7", "8", 1))
        self.assertIsNone(parse_label("30", "R<>", 1))
        self.assertEqual(parse_label("R30", "R<>", 1).text, "R30")

    def test_mixed_prefix_with_stacked_tolerance_and_suffix(self):
        raw = r"直径⌀32{\H0.7x;\S+0.2^-0.1;}毫米"
        result = parse_label(raw, "直径⌀<>毫米", 2.5)
        self.assertEqual((result.prefix, result.suffix), ("直径⌀32", "毫米"))
        self.assertEqual((result.upper, result.lower), ("+0.2", "-0.1"))
        for bad in ("直径<>英寸", "直径⌀<>1毫米", "直径⌀32+<>毫米"):
            self.assertIsNone(parse_label(raw, bad, 2.5))

    def test_not_a_renderable_label(self):
        for value in (
            "",
            "?",
            "<>",
            "R<>",
            "%%z3",
            r"\A2;<>",
            r"\Ftest;37",
            r"4{\H1;\S2^;}",
            r"5{\H0;\S1^2;}",
            r"\U+003C\U+003E",
        ):
            with self.subTest(value=value):
                self.assertIsNone(parse_label(value, "", 1))

    def test_position_direction_and_unambiguous_ownership(self):
        row = dict(text="<>", anonymous_block_handle=15, text_midpoint=(1, 2, 0))
        item = (100, "59°", (1, 2, 0), (0, 0, 1), (0, 1, 0), 0, 2, 5, 1, (), 15)
        self.assertEqual(stored_label(row, [item])[1]["text_rotation"], 90)
        self.assertIsNone(stored_label(row, []))
        self.assertIsNone(stored_label(row, [item, item]))
        self.assertIsNone(stored_label(dict(row, anonymous_block_handle=None), [item]))
        for i, bad in [(2, (10, 20, 0)), (3, (0, 0, -1)), (4, (0, 0, 0)), (6, 0), (7, 10)]:
            candidate = list(item)
            candidate[i] = bad
            self.assertIsNone(stored_label(row, [candidate]))


def entity(kind, handle, **dxf):
    return SimpleNamespace(dxftype=kind, handle=handle, dxf=dxf)


class AttributeTests(unittest.TestCase):
    def setUp(self):
        self.ref = entity("INSERT", 1, name="frame")
        self.field = entity("ATTDEF", 2, tag="ID", text="")
        self.defs = {"frame": {"entities": [self.field]}}
        self.alerts = set()

    def resolve(self, entries, links):
        return attribute_index([self.ref, *entries], links, self.defs, self.alerts)

    def test_unpopulated_insert_requires_positive_empty_chain(self):
        self.assertEqual(self.resolve([], {}), set())
        self.assertEqual(self.resolve([], {1: []}), {(1, "id")})
        self.assertIn("review-empty-attribute", self.alerts)
        self.field.dxf["text"] = "must not be copied"
        self.assertFalse(self.resolve([], {1: []}))

    def test_owner_scope_and_numbered_tag(self):
        other = entity("ATTRIB", 8, owner_handle=7, tag="ID")
        alias = entity("ATTRIB", 3, owner_handle=1, tag="id_007")
        self.assertFalse(self.resolve([other], {}))
        self.assertFalse(self.resolve([alias], {}))
        self.assertEqual(self.resolve([alias, other], {1: [3]}), {(1, "id")})
        self.assertIn("review-attribute-tag", self.alerts)

    def test_do_not_steal_a_different_field(self):
        self.defs["frame"]["entities"].append(entity("ATTDEF", 4, tag="ID_001", text=""))
        first = entity("ATTRIB", 3, owner_handle=1, tag="ID_001")
        self.assertEqual(self.resolve([first], {1: [3]}), {(1, "id_001")})

    def test_ambiguous_or_inconsistent_links(self):
        first = entity("ATTRIB", 3, owner_handle=1, tag="id_001")
        second = entity("ATTRIB", 4, owner_handle=1, tag="id_002")
        self.assertFalse(self.resolve([first, second], {1: [3, 4]}))
        with self.assertRaisesRegex(Unsupported, "attribute-link"):
            self.resolve([first], {1: [8]})
        second.dxf["tag"] = "ID_001"
        with self.assertRaisesRegex(Unsupported, "ambiguous-attribute"):
            self.resolve([first, second], {1: [3, 4]})

    def test_unused_definitions_cannot_break_an_insert(self):
        invalid = entity("ATTRIB", 9, owner_handle=None, tag="ID")
        self.defs["unused"] = {"entities": [invalid]}
        value = entity("ATTRIB", 8, owner_handle=1, tag="id")
        self.assertEqual(self.resolve([value], {1: [8]}), {(1, "id")})
        self.assertFalse(self.alerts)


class CurveTests(unittest.TestCase):
    def setUp(self):
        self.fit = dict(
            scenario=2,
            degree=3,
            rational=False,
            closed=False,
            periodic=False,
            fit_points=[(0, 0, 0), (1, 1, 0), (2, 0, 0)],
        )
        self.record = dict(
            self.fit,
            spline_flags1=9,
            knot_parameter=0,
            start_tangent=(0, 1, 0),
            end_tangent=(0, -1, 0),
        )

    def test_clamped_fit_matches_two_independent_bezier_spans(self):
        pts = spline(self.fit, self.record)
        # Two equal chords and symmetric tangents give horizontal velocity at the join.
        t = np.linspace(0, 1, 33)[:, None]
        first = (
            3 * t * (1 - t) ** 2 * [0, np.sqrt(2) / 3]
            + 3 * t**2 * (1 - t) * [0.5, 1]
            + t**3 * [1, 1]
        )
        np.testing.assert_allclose(pts[:33], first, atol=1e-12)
        np.testing.assert_allclose(pts[32:], [2, 0] + first[::-1] * [-1, 1], atol=1e-12)

    def test_one_sided_tangent_and_natural_boundary(self):
        zero = (0, 0, 0)
        for reverse in (False, True):
            rec = dict(self.record, **{"start_tangent" if reverse else "end_tangent": zero})
            p = spline(self.fit, rec)
            if reverse:
                p = p[::-1]
            # Exact finite differences at the endpoints of a cubic span.
            velocity = -11 * p[0] + 18 * p[1] - 9 * p[2] + 2 * p[3]
            np.testing.assert_allclose(velocity, [0, 6 * np.sqrt(2) / 32], atol=1e-12)
            natural = 2 * p[-1] - 5 * p[-2] + 4 * p[-3] - p[-4]
            np.testing.assert_allclose(natural, [0, 0], atol=1e-12)
        rec = dict(self.record, start_tangent=zero, end_tangent=zero)
        np.testing.assert_array_equal(spline(self.fit, rec), spline(self.fit))

    def test_unmatched_or_invalid_tangent_data_cannot_distort_fit(self):
        for fields in (
            dict(fit_points=[]),
            dict(start_tangent=(0, 0, 1)),
            dict(end_tangent=(np.nan, 1, 0)),
            dict(start_tangent=(1,)),
            dict(knot_parameter=15),
            dict(spline_flags1=13),
        ):
            with self.subTest(fields=fields), self.assertRaises(Unsupported):
                spline(self.fit, self.record | fields)

    def test_two_point_fit_matches_independent_bezier(self):
        fit = dict(
            scenario=2,
            degree=3,
            rational=False,
            closed=False,
            periodic=False,
            fit_points=[(0, 0, 0), (2, 1, 0)],
        )
        record = dict(fit, knot_parameter=2, start_tangent=(3, 6, 0), end_tangent=(0, 3, 0))
        points = spline(fit, record)
        t = np.linspace(0, 1, len(points))[:, None]
        reference = 3 * t * (1 - t) ** 2 * [1, 2] + 3 * t**2 * (1 - t) * [2, 0] + t**3 * [2, 1]
        np.testing.assert_allclose(points, reference, atol=1e-12)
        for invalid in (
            None,
            dict(record, end_tangent=None),
            dict(record, knot_parameter=0),
            dict(record, start_tangent=(0, 0, 0)),
            dict(record, fit_points=[]),
        ):
            with self.assertRaises(Unsupported):
                spline(fit, invalid)

    def test_dash_phase_and_short_segments(self):
        xy = np.array([[1.0, 0], [20.0, 0]])
        alerts = set()
        args = ([3, -2], 2.0, 1.0, "LINE", alerts)
        offset, pattern = dash_style(xy, *args)
        self.assertEqual(pattern, [6, 4])
        self.assertEqual(offset, 5)
        self.assertEqual(dash_style(xy + np.array([5, 0]), *args), (offset, pattern))
        self.assertIsNone(dash_style(xy * 0, *args))
        dash_style(xy * 0.001, *args)
        self.assertIn("tiny-dash", alerts)
        self.assertIsNone(dash_style(xy, [1, 2], 2, 1, "LINE", alerts))
        self.assertIn("complex-linetype", alerts)
