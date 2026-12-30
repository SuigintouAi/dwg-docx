"""The bundled writer is mandatory for writing and lazy for existing documents."""

import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fixtures.embedded import PAYLOADS, pair

import dwg_docx as api
from dwg_docx import _writer
from dwg_docx.extract import read_contents


class WriterSelection(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, DWG_DOCX_WRITER="auto"))
        self.load = self.enterContext(patch.object(_writer, "import_module"))
        self.ext = SimpleNamespace(API_VERSION=1, build_ole=Mock())
        self.load.return_value = self.ext

    def test_default_loads_only_the_internal_module(self):
        os.environ.pop("DWG_DOCX_WRITER")
        _writer.select_writer()
        self.load.assert_called_once_with("dwg_docx._native")

    def test_old_auto_and_rust_settings_use_the_bundled_writer(self):
        blob = _writer._SIGNATURE + bytes(504)
        self.ext.build_ole.return_value = blob
        for mode in ("auto", "rust"):
            with self.subTest(mode=mode):
                os.environ["DWG_DOCX_WRITER"] = mode
                self.load.reset_mock()
                self.assertEqual(_writer.select_writer()(b"data"), blob)
                self.load.assert_called_once_with("dwg_docx._native")

    def test_missing_module_never_uses_a_standalone_writer(self):
        with patch.dict(sys.modules, dwg_docx_writer=self.ext):
            self.load.side_effect = ModuleNotFoundError()
            with self.assertRaises(api.StorageError) as ctx:
                _writer.select_writer()
            self.assertEqual(ctx.exception.code, "writer-unavailable")
            self.load.assert_called_once_with("dwg_docx._native")
            self.ext.build_ole.assert_not_called()

    def test_unavailable_before_rendering(self):
        with tempfile.TemporaryDirectory() as t, patch("dwg_docx.insert.preview") as render:
            d = Path(t)
            src = d / "drawing.dwg"
            out = d / "result.docx"
            src.write_bytes(PAYLOADS[0])
            for error in (ImportError(), OSError()):
                self.load.side_effect = error
                with self.subTest(error=error), self.assertRaises(api.StorageError) as ctx:
                    api.create_docx(src, out)
                self.assertEqual(ctx.exception.code, "writer-unavailable")
                self.assertEqual(ctx.exception.source, src)
            self.assertFalse(out.exists())
            render.assert_not_called()

    def test_version_and_interface_mismatch(self):
        for backend in [
            None,
            SimpleNamespace(API_VERSION=1),
            SimpleNamespace(API_VERSION=2, build_ole=bytes),
        ]:
            self.load.return_value = backend
            with self.assertRaises(api.StorageError) as ctx:
                _writer.select_writer()
            self.assertEqual(ctx.exception.code, "writer-unavailable")

    def test_invalid_selection_does_not_load_the_writer(self):
        for mode in ("windows", "other", ""):
            os.environ["DWG_DOCX_WRITER"] = mode
            with self.assertRaises(api.StorageError) as ctx:
                _writer.select_writer()
            self.assertEqual(ctx.exception.code, "writer-unavailable")
        self.load.assert_not_called()

    def test_backend_failure_never_falls_back_or_writes_a_result(self):
        with (
            tempfile.TemporaryDirectory() as t,
            patch("dwg_docx.insert.preview", return_value=(b"", {"alerts": []})),
        ):
            d = Path(t)
            src, doc, dest = d / "draw.dwg", d / "in.docx", d / "out.docx"
            src.write_bytes(PAYLOADS[0])
            doc.write_bytes(pair().encode(added=True))
            original = doc.read_bytes()
            for result in (ValueError(), OSError(), b"bad", None):
                self.ext.build_ole.side_effect = [result]
                with self.assertRaises(api.StorageError) as ctx:
                    api.insert_dwg(doc, src, dest)
                self.assertEqual(ctx.exception.source, src)
                self.assertEqual(ctx.exception.code, "invalid-storage")
                self.assertEqual(doc.read_bytes(), original)
                self.assertFalse(dest.exists())

    def test_read_only_operations_do_not_consult_selection(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            doc = d / "input.docx"
            doc.write_bytes(pair().encode(added=True))
            os.environ["DWG_DOCX_WRITER"] = "unknown"
            self.assertEqual(tuple(r.data for r in api.list_drawings(doc)), PAYLOADS)
            api.fit_drawings(doc, d / "fit.docx", max_width_pt=72)
            self.assertEqual(len(api.extract_dwgs(doc, d / "out")), 2)
            self.load.assert_not_called()


class RustStorage(unittest.TestCase):
    def test_concurrent_round_trips(self):
        with patch.dict(os.environ, DWG_DOCX_WRITER="rust"):
            write = _writer.select_writer()
        inputs = [PAYLOADS[0] + bytes([i]) * (4096 + i) for i in range(16)]
        with ThreadPoolExecutor(4) as pool:
            for raw, blob in zip(inputs, pool.map(write, inputs), strict=True):
                self.assertEqual(read_contents(blob), raw)
