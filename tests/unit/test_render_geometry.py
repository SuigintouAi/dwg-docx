"""Synthetic model coordinates only. No rendering process or project data."""

import unittest
from collections import Counter
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from dwg_docx import PreviewError
from dwg_docx.render import _model
from dwg_docx.render._validation import _check_contents
from dwg_docx.render.curves import Unsupported, expand
from dwg_docx.render.pattern import hatch_segments


def square(lo, hi):
    return dict(closed=True, points=[(lo, lo), (hi, lo), (hi, hi), (lo, hi)])


def family(dashes=(), **changes):
    return [dict(dict(base=(0, 0), offset=(0, 1), dashes=dashes, angle=0), **changes)]


class HatchTests(unittest.TestCase):
    def test_hole_and_island(self):
        paths = [square(0, 10), square(2, 8), square(4, 6)]
        segments, dots = hatch_segments(paths, family())
        row = segments[segments[:, 0, 1] == 5]
        np.testing.assert_allclose(row[:, :, 0], [[0, 2], [4, 6], [8, 10]])
        self.assertEqual(len(dots), 0)

    def test_dashes_retain_origin_across_hole_and_negative_rows(self):
        strokes, _ = hatch_segments([square(-5, 5), square(-1, 1)], family([2, -2]))
        row = strokes[strokes[:, 0, 1] == 0]
        np.testing.assert_allclose(row[:, :, 0], [[-4, -2], [1, 2], [4, 5]])
        self.assertLess(strokes[:, 0, 1].min(), 0)

    def test_dots_on_staggered_rows(self):
        lines, dots = hatch_segments([square(0, 4)], family([0, -2], offset=(1, 1)))
        self.assertFalse(lines.size)
        np.testing.assert_allclose(dots[dots[:, 1] == 1], [[1, 1], [3, 1]])

    def test_diagonal_with_reversed_offset(self):
        a, _ = hatch_segments([square(0, 4)], family(angle=45, offset=(-1, 1)))
        b, _ = hatch_segments([square(0, 4)], family(angle=45, offset=(1, -1)))
        np.testing.assert_allclose(a, b[::-1], atol=1e-12)
        np.testing.assert_allclose(a[:, 1, 0] - a[:, 0, 0], a[:, 1, 1] - a[:, 0, 1])

    def test_invalid_patterns_and_excessive_work(self):
        for lines in (
            [],
            family([0]),
            family(offset=(1, 0)),
            family(offset=(0, 1e-9)),
            family([1e-10, -1e-10]),
            family(angle=float("inf")),
        ):
            with self.subTest(lines=lines), self.assertRaises(Unsupported):
                hatch_segments([square(0, 8)], lines)
        with self.assertRaisesRegex(Unsupported, "open-hatch"):
            hatch_segments([dict(square(0, 3), closed=False)], family())


def entity(kind, handle=1, **data):
    return SimpleNamespace(dxftype=kind, handle=handle, dxf=data)


def instance(name="test", **changes):
    data = dict(name=name, extrusion=(0, 0, 1), rotation=0, insert=(5, 6), xscale=1, yscale=1)
    return entity("INSERT", **(data | changes))


def block(*entities):
    return dict(base=(0, 0), xref=False, entities=entities)


class VisibilityTests(unittest.TestCase):
    def decode(self, entities, definitions=None):
        meta = dict(
            alerts=set(),
            types=Counter(),
            expanded=Counter(),
            detailed=False,
            spline_count=0,
            insert_count=0,
            ink=500,
            bounds=[0, 0, 10, 10],
        )
        doc = Mock(conversion=None)
        doc.modelspace.return_value.query.return_value = entities
        doc.layers.return_value = {}
        doc.linetypes.return_value = {}
        doc.header_variables.return_value = {}
        with (
            patch.object(_model.ezdwg, "read", return_value=doc),
            patch.object(_model, "extract_blocks", return_value=definitions or {}),
            patch.object(_model, "_adapter") as adapter,
        ):
            adapter.dimension_tables.return_value = ({}, {})
            adapter.spline_records.return_value = {}
            model = _model.read_model("synthetic.dwg", meta)
            return model, meta, adapter

    def test_hidden_root_and_attached_attribute_do_not_reject_visible_line(self):
        line = entity("LINE", 2, start=(1, 2), end=(4, 5))
        hidden = [
            instance(invisible=True),
            entity("ATTRIB", 3, owner_handle=1, tag="A"),
            entity("SPLINE", 4, invisible=True, fit_points=[1, 2, 3]),
        ]
        model, meta, adapter = self.decode([line, *hidden])
        self.assertEqual(model.entities, [line])
        self.assertEqual(meta["types"], Counter(LINE=1))
        adapter.spline_records.assert_not_called()
        _check_contents(model.doc, meta)
        self.assertFalse(meta["alerts"])
        with self.assertRaises(PreviewError) as ctx:
            self.decode(hidden)
        self.assertEqual(ctx.exception.code, "empty-model")

    def test_nested_hidden_instance_does_not_expand_or_draw_its_attribute(self):
        nested = instance("missing", invisible=True)
        value = entity("ATTRIB", 3, owner_handle=1, tag="A", insert=(0, 0))
        line = entity("LINE", 2, start=(1, 2), end=(4, 5))
        for children in ((nested, value), (nested, value, line)):
            model, meta, _ = self.decode([line, instance("outer")], {"outer": block(*children)})
            self.assertEqual([e.dxftype for e in model.entities], ["LINE"] * (len(children) - 1))
            self.assertEqual(meta["insert_count"], 1)
        for definitions in ({}, {"outer": block()}, {"outer": block(instance("missing"))}):
            with self.assertRaisesRegex(Unsupported, "missing-block"):
                self.decode([line, instance("outer")], definitions)

    def test_multipoint_block_fit_loads_raw_records_once(self):
        fit = entity("SPLINE", 3, scenario=2, fit_points=[(1, 2, 0), (2, 3, 0), (3, 4, 0)])
        model, meta, adapter = self.decode([instance(), instance()], {"test": block(fit)})
        adapter.spline_records.assert_called_once_with("synthetic.dwg")
        self.assertIs(model.fits, adapter.spline_records.return_value)
        self.assertIn("review-spline-tangents", meta["alerts"])
        self.assertEqual(meta["expanded"]["SPLINE"], 2)
        _check_contents(model.doc, meta)
        self.assertIn("incomplete-splines", meta["alerts"])


class BlockTests(unittest.TestCase):
    def setUp(self):
        self.meta = dict(instances=[], block_paths=[], block_circles=[], alerts=set())

    def test_extreme_reflection_keeps_full_extent_and_parent_attribute(self):
        line = entity("LINE", start=(1, 2), end=(1001, 502))
        nested = instance(xscale=3000, yscale=-2000, rotation=90, insert=(0, 0))
        attr = entity("ATTRIB", insert=(-100000, 900000))
        defs = {"test": block(line), "outer": block(nested, attr)}
        a, b = expand(instance("outer"), defs, self.meta)
        np.testing.assert_allclose(a.dxf["_xy"], [[4005, 3006], [1004005, 3003006]])
        self.assertEqual(b.dxf["insert"], (-100000, 900000))
        np.testing.assert_allclose(b.dxf["_matrix"][:2, 2], [5, 6])
        self.assertEqual(line.dxf["end"], (1001, 502))

    def test_reflected_bulge_and_closed_path(self):
        poly = entity("LWPOLYLINE", points=[(0, 0), (2, 0)], bulges=[1, 0], closed=True)
        (child,) = expand(instance(xscale=-2), {"test": block(poly)}, self.meta)
        xy = child.dxf["_xy"]
        np.testing.assert_allclose(xy[[0, -1]], [[5, 6], [5, 6]])
        np.testing.assert_allclose([xy[:, 0].min(), xy[:, 1].min()], [1, 5])

    def test_nested_solid_and_local_hatch(self):
        inner = block(
            entity("SOLID", points=[(0, 0), (1, 0), (0, 1)]), entity("HATCH", paths=[square(0, 1)])
        )
        defs = {"inner": inner, "test": block(instance("inner", insert=(1, 2)))}
        tri, hatch = expand(instance(rotation=90), defs, self.meta)
        np.testing.assert_allclose(tri.dxf["points"][0], [3, 7, 0])
        np.testing.assert_allclose(hatch.dxf["paths"][0]["points"][0], [3, 7])
        self.assertEqual(hatch.dxf["_local_paths"][0]["points"][0], (0, 0))

    def test_attributes_match_instance_not_just_tag(self):
        field = entity("ATTDEF", tag="Code", attribute_flags=0, text="default")
        defs = {"test": block(field)}
        self.assertEqual(expand(instance(), defs, self.meta, {(1, "code")}), [])
        with self.assertRaisesRegex(Unsupported, "attribute-value"):
            expand(instance(), defs, self.meta, {(2, "code")})

    def test_hidden_and_constant_fields(self):
        defs = {
            "test": block(
                entity("ATTDEF", tag="A", attribute_flags=1),
                entity("ATTDEF", tag="B", attribute_flags=2, text="fixed"),
            )
        }
        (item,) = expand(instance(), defs, self.meta)
        self.assertEqual((item.dxftype, item.dxf["text"]), ("TEXT", "fixed"))
        self.assertEqual(self.meta["hidden_attributes"], 1)

    def test_only_unrepresented_constraint_is_omitted_with_warning(self):
        dim = entity("DIMENSION", layer_handle=8, anonymous_block_handle=None)
        defs = {"test": block(dim, entity("POINT", location=(3, 2, 0)))}
        (point,) = expand(instance(), defs, self.meta, constraint_layer=8)
        np.testing.assert_allclose(point.dxf["location"], [8, 8, 0])
        self.assertIn("review-block-constraint", self.meta["alerts"])
        with self.assertRaisesRegex(Unsupported, "block-child-DIMENSION"):
            expand(instance(), defs, self.meta, constraint_layer=9)
        dim.dxf["anonymous_block_handle"] = 42
        with self.assertRaisesRegex(Unsupported, "block-child-DIMENSION"):
            expand(instance(), defs, self.meta, constraint_layer=8)

    def test_cyclic_and_external_references_stay_blocked(self):
        for data in (block(instance()), dict(block(instance()), xref=True)):
            with self.assertRaises(Unsupported):
                expand(instance(), {"test": data}, self.meta)
