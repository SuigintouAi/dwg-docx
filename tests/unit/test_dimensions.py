"""Stored dimension labels and coordinate-level checks without a desktop client."""

import unittest
from types import SimpleNamespace

import numpy as np

from dwg_docx.render.curves import Unsupported, attribute_index, dash_style, spline
from dwg_docx.render.dimensions import centered_gap, parse_label, stored_label


class DimensionTests(unittest.TestCase):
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
