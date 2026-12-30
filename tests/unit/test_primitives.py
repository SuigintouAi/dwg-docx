"""Synthetic fixtures, independent of site data or desktop apps."""

import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import olefile
from lxml import etree as E

from dwg_docx._template import CID, W, blank
from dwg_docx._writer import select_writer
from dwg_docx.errors import DocumentError, LocationError, StorageError
from dwg_docx.extract import pt, read_contents
from dwg_docx.insert import _paragraph
from dwg_docx.models import Paragraph, TableCell
from dwg_docx.package import Package, fresh, publish, xml
from dwg_docx.sizing import _fit_existing, bounds, fit, native


class StorageTests(unittest.TestCase):
    def test_marker_streams(self):
        raw = b"AC1032" + bytes(range(256)) * 2
        with patch("tempfile.NamedTemporaryFile", side_effect=AssertionError):
            blob = select_writer()(raw)
        with olefile.OleFileIO(io.BytesIO(blob)) as cf:
            self.assertEqual(cf.openstream("Contents").read(), raw)
            self.assertEqual(cf.openstream("\x01Ole").read(), bytes([1, 0, 0, 2, 8]) + bytes(15))
            self.assertEqual(cf.openstream("\x03ObjInfo").read(), bytes([0, 0, 3, 0, 4, 0]))
            self.assertEqual(cf.root.clsid.upper(), CID.strip("{}"))

    def test_compound_sector_sizes(self):
        for n in (256, 4095, 4096, 4097, 65536):
            with self.subTest(length=n):
                raw = b"AC1027" + bytes(5) + b"Z" * (n - 11)
                self.assertEqual(read_contents(select_writer()(raw)), raw)

    def test_empty_storage_input_is_refused(self):
        with self.assertRaises(StorageError):
            select_writer()(b"")

    def test_reject_non_storage(self):
        with self.assertRaises(StorageError):
            read_contents(b"not cfb")

    def test_reject_non_drawing(self):
        with self.assertRaises(StorageError):
            read_contents(select_writer()(b"!" * 1024))


class LayoutTests(unittest.TestCase):
    def test_repeat_fit_for_landscape_portrait_and_fractional_bounds(self):
        for w, h in ((3000, 1763), (1763, 3000), (11, 31), (99, 5), (200, 100), (1, 1)):
            for limits in ((200, 200), (99.999, 200.006), (420, 580), (75.03, 67.777)):
                with self.subTest(w=w, h=h, limits=limits):
                    current = (280.64, 230.43)
                    first = _fit_existing(w, h, current, limits)
                    for value, old, bound in zip(first, current, limits, strict=True):
                        self.assertLessEqual(value, min(old, bound))
                    self.assertEqual(_fit_existing(w, h, first, limits), first)
        self.assertEqual(_fit_existing(1, 1, (201, 200), (420, 580)), (200, 200))

    def test_fractional_bounds_do_not_round_up_past_limits(self):
        self.assertEqual(fit(1, 1, (100.006, 120)), (100.0, 100.0))
        self.assertEqual(fit(1, 1, (120, 100.006)), (100.0, 100.0))
        with self.assertRaises(ValueError):
            fit(1, 1, (0.009, 200))

    def test_run_bookmark_and_malformed_paragraphs_are_not_empty(self):
        for content in (
            "<w:r/>",
            "<w:r><w:t/></w:r>",
            "<w:bookmarkStart/>",
            "<w:bookmarkEnd/>",
            "<w:pPr/><w:pPr/>",
            "<w:pPr/>tail",
            "<w:hyperlink/>",
        ):
            with self.subTest(content=content):
                body = E.fromstring(f'<w:body xmlns:w="{W}"><w:p>{content}</w:p></w:body>')
                with self.assertRaises(LocationError):
                    _paragraph(body, Paragraph(0))

    def test_legacy_horizontal_and_vertical_merges(self):
        for axis in ("vMerge", "hMerge"):
            for value in ("continue", "unknown", None, "restart"):
                with self.subTest(axis=axis, value=value):
                    body = E.fromstring(
                        f'<w:body xmlns:w="{W}"><w:tbl><w:tr><w:tc><w:tcPr><w:{axis}/>'
                        "</w:tcPr><w:p/></w:tc></w:tr></w:tbl></w:body>"
                    )
                    if value:
                        body.find(f".//{{{W}}}{axis}").set(f"{{{W}}}val", value)
                    if value == "restart":
                        self.assertIs(
                            _paragraph(body, TableCell(0, 0, 0)), body.find(f".//{{{W}}}p")
                        )
                    else:
                        with self.assertRaises(LocationError):
                            _paragraph(body, TableCell(0, 0, 0))

    def test_ambiguous_body_end_is_not_an_append_location(self):
        for extra in ("p", "sectPr"):
            body = Package(blank()).body
            E.SubElement(body, f"{{{W}}}{extra}")
            with self.assertRaises(LocationError):
                _paragraph(body, None)

    def test_display_size(self):
        self.assertEqual(fit(30600, 15144, (420, 580)), (420, 207.86))
        self.assertEqual(fit(30600, 15144, (420, 187)), (377.85, 187))

    def test_size_declarations(self):
        self.assertEqual(native(3000, 2084), (31680, 22007))
        self.assertEqual(native(3000, 1500), (31680, 15840))
        self.assertEqual(native(3000, 3000), (31680, 31680))
        with self.assertRaises(DocumentError):
            native(3000, 1499)

    def test_invalid_limits(self):
        for n in (float("nan"), 0, -1, True, float("inf"), 2000):
            with self.assertRaises(ValueError):
                bounds(n, 130)

    def test_style(self):
        self.assertEqual(pt("height:4pt; width: 12.25pt;", "width"), 12.25)
        self.assertIsNone(pt("min-width:500pt", "width"))

    def test_blank_locations_only(self):
        p = Package(blank())
        for target in (TableCell(0, 1, 0), Paragraph(-1), Paragraph(0), 1):
            with self.assertRaises(LocationError):
                _paragraph(p.body, target)


class PackageTests(unittest.TestCase):
    def test_first_available(self):
        self.assertEqual(fresh("rId", {"rId1", "rId3"}), "rId2")

    def test_duplicate_part_rejected(self):
        data = io.BytesIO(blank())
        with zipfile.ZipFile(data, "a") as z:
            z.writestr("WORD/document.xml", b"")
        with self.assertRaises(DocumentError):
            Package(data.getvalue())

    def test_dtd_rejected(self):
        with self.assertRaises(DocumentError):
            xml(b"<!DOCTYPE test><test/>")

    def test_malformed_xml(self):
        with self.assertRaises(DocumentError):
            xml(b"<test>")

    def test_signed_doc(self):
        doc = Package(blank())
        doc.parts["_xmlsignatures/sig1.xml"] = b"signed"
        with self.assertRaises(DocumentError):
            doc.encode()

    def test_missing_reference(self):
        with self.assertRaises(DocumentError):
            Package(blank()).target("rId1", "image")

    def test_conflicting_output(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "existing.docx"
            path.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                publish(path, b"replacement")
            self.assertEqual(path.read_bytes(), b"original")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_failed_publish_does_not_leave_temp(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "output.docx"
            with patch("os.fsync", side_effect=OSError("full disk")):
                with self.assertRaises(OSError):
                    publish(path, b"partial")
            self.assertFalse(list(path.parent.iterdir()))
