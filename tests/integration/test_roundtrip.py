"""End-to-end public tests using only a newly generated DWG and DOCX."""

import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from docx import Document
from fixtures.synthetic import circle

import dwg_docx as api


def parts(doc):
    with zipfile.ZipFile(doc) as z:
        return {n: z.read(n) for n in z.namelist()}


class RoundTrips(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="图纸 ")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.directory = Path(cls.temp.name)
        cls.src = circle(cls.directory / "圆形 1.dwg")
        cls.doc = cls.directory / "初始.docx"
        cls.snapshot = {
            k: os.environ.get(k) for k in ("MPLCONFIGDIR", "MPL_IGNORE_SYSTEM_FONTS", "MPLBACKEND")
        }
        cls.init = api.create_docx(cls.src, cls.doc)
        (cls.item,) = api.list_drawings(cls.doc)
        cls.second = cls.directory / "成对.docx"
        cls.added = api.insert_dwg(cls.doc, cls.src, cls.second)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name) / "result.docx"

    def test_roundtrip(self):
        self.assertEqual(self.item.data, self.src.read_bytes())
        self.assertTrue(self.item.preview.startswith(b"\x89PNG"))
        self.assertEqual(self.item.preview_format, "png")
        self.assertEqual(len(Document(self.doc).paragraphs), 1)

    def test_render_isolation(self):
        self.assertEqual(self.snapshot, {k: os.environ.get(k) for k in self.snapshot})
        self.assertNotIn("dwg_docx.render._engine", sys.modules)

    def test_non_overwriting(self):
        before = self.doc.read_bytes()
        with self.assertRaises(FileExistsError):
            api.insert_dwg(self.doc, self.src, self.doc)
        self.assertEqual(self.doc.read_bytes(), before)

    def test_multiple(self):
        a, b = api.list_drawings(self.second)
        self.assertEqual(a, self.item)
        self.assertNotEqual(a.object_id, b.object_id)
        original = parts(self.doc)
        current = parts(self.second)
        self.assertEqual(
            set(current) - set(original),
            {"word/embeddings/oleObject2.bin", "word/media/image2.png"},
        )
        self.assertEqual(
            current["word/embeddings/oleObject1.bin"], original["word/embeddings/oleObject1.bin"]
        )
        tree = ET.fromstring(current["word/document.xml"])
        self.assertEqual(len(tree.findall(".//{urn:schemas-microsoft-com:vml}shapetype")), 1)
        extracted = api.extract_dwgs(self.second, self.output.parent)
        self.assertEqual([p.read_bytes() for p in extracted], [self.src.read_bytes()] * 2)

    def test_existing_second_output_blocks_first(self):
        p = self.output.parent
        (p / "drawing-002.dwg").write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            api.extract_dwgs(self.second, p)
        self.assertFalse((p / "drawing-001.dwg").exists())

    def test_fit(self):
        result = api.fit_drawings(self.second, self.output, index=1, max_width_pt=140)
        self.assertEqual(result.changed, (1,))
        a, b = api.list_drawings(self.output)
        self.assertEqual(a, self.item)
        self.assertEqual(b.width_pt, 140)
        self.assertEqual(b.data, self.item.data)
        old = parts(self.second)
        new = parts(self.output)
        self.assertEqual({k for k in old if old[k] != new[k]}, {"word/document.xml"})

    def test_nonempty_target(self):
        with self.assertRaises(api.LocationError):
            api.insert_dwg(self.doc, self.src, self.output, target=api.Paragraph(0))
        self.assertFalse(self.output.exists())

    def test_explicit_paragraph(self):
        d = Document()
        d.add_paragraph("keep text")
        d.add_paragraph()
        d.add_paragraph("after")
        src = self.output.with_name("base.docx")
        d.save(src)
        api.insert_dwg(src, self.src, self.output, target=api.Paragraph(1))
        after = Document(self.output)
        self.assertEqual([p.text for p in after.paragraphs], ["keep text", "", "after"])
        self.assertIn("OLEObject", after.paragraphs[1]._p.xml)

    def test_cell_target(self):
        d = Document()
        table = d.add_table(1, 2)
        table.cell(0, 0).text = "untouched"
        src = self.output.with_name("base.docx")
        d.save(src)
        api.insert_dwg(src, self.src, self.output, target=api.TableCell(0, 0, 1), max_width_pt=110)
        self.assertEqual(Document(self.output).tables[0].cell(0, 0).text, "untouched")
        self.assertEqual(api.list_drawings(self.output)[0].width_pt, 110)

    def test_empty_source(self):
        d = Document()
        src = self.output.with_name("empty.docx")
        d.save(src)
        self.assertEqual(api.extract_dwgs(src, self.output.parent), [])
        api.fit_drawings(src, self.output)
        self.assertEqual(src.read_bytes(), self.output.read_bytes())

    def test_corrupt(self):
        src = self.output.with_name("bad.docx")
        src.write_bytes(b"nonzip")
        with self.assertRaises(api.DocumentError):
            api.list_drawings(src)
        with self.assertRaises(api.PreviewError):
            api.create_docx(src, self.output)
        self.assertFalse(self.output.exists())

    def test_linked_object_skipped(self):
        data = parts(self.doc)
        data["word/document.xml"] = data["word/document.xml"].replace(
            b'Type="Embed"', b'Type="Link"'
        )
        with zipfile.ZipFile(self.output, "w") as f:
            for k, v in data.items():
                f.writestr(k, v)
        self.assertEqual(api.list_drawings(self.output), [])

    def test_external_target_rejected(self):
        data = parts(self.doc)
        part = "word/_rels/document.xml.rels"
        data[part] = data[part].replace(
            b'Target="embeddings/', b'TargetMode="External" Target="embeddings/'
        )
        with zipfile.ZipFile(self.output, "w") as f:
            for k, v in data.items():
                f.writestr(k, v)
        with self.assertRaises(api.DocumentError):
            api.list_drawings(self.output)

    def test_renderer_error_leaves_no_file(self):
        with patch("dwg_docx.insert.preview", side_effect=api.PreviewError("missing glyph")):
            with self.assertRaises(api.PreviewError):
                api.create_docx(self.src, self.output)
        self.assertFalse(self.output.exists())
