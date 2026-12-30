"""Invalid inputs, file budgets, renderer diagnostics and competing publishers."""

import hashlib
import json
import struct
import subprocess
import tempfile
import threading
import unittest
import warnings
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import ezdwg
from fixtures.synthetic import circle

import dwg_docx as api
from dwg_docx import _limits
from dwg_docx._writer import select_writer
from dwg_docx.package import RELS, publish


class ReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = tempfile.TemporaryDirectory()
        cls.addClassCleanup(base.cleanup)
        root = Path(base.name)
        cls.src = circle(root / "drawing.dwg")
        cls.doc = root / "drawing.docx"
        cls.pair = root / "pair.docx"
        api.create_docx(cls.src, cls.doc)
        api.insert_dwg(cls.doc, cls.src, cls.pair)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.out = self.folder / "out.docx"

    def variant(self, name, payload):
        dest = self.folder / "variant.docx"
        with zipfile.ZipFile(self.pair) as src, zipfile.ZipFile(dest, "x") as dst:
            self.assertIn(name, src.namelist())
            for key in src.namelist():
                dst.writestr(key, payload if key == name else src.read(key))
        return dest

    def test_subpixel_warning_can_stop_both_operations_before_writing(self):
        before = self.doc.read_bytes()
        meta = {"alerts": ["review-subpixel-dimension"]}
        with warnings.catch_warnings(), patch("dwg_docx.insert.preview", return_value=(b"", meta)):
            warnings.simplefilter("error", api.PreviewWarning)
            with self.assertRaisesRegex(api.PreviewWarning, "one pixel"):
                api.create_docx(self.src, self.out)
            with self.assertRaises(api.PreviewWarning):
                api.insert_dwg(self.doc, self.src, self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.doc.read_bytes(), before)

    def test_default_subpixel_notice_keeps_the_drawing_and_original_preview(self):
        (item,) = api.list_drawings(self.doc)
        codes = ["review-no-ink-dimension", "review-small-dimension", "review-subpixel-dimension"]
        meta = dict(
            alerts=codes,
            pixels=list(struct.unpack(">II", item.preview[16:24])),
            font_used=[],
            font_changes=[],
        )
        with patch("dwg_docx.insert.preview", return_value=(item.preview, meta)):
            with self.assertWarns(api.PreviewWarning):
                result = api.create_docx(self.src, self.out)
        self.assertEqual(result.warnings, tuple(codes))
        (saved,) = api.list_drawings(self.out)
        self.assertEqual(saved.preview, item.preview)
        self.assertEqual(saved.data, self.src.read_bytes())

    def test_invalid_signature_payload_and_version(self):
        samples = [
            (b"", "invalid-dwg"),
            (b"AC1032", "invalid-dwg"),
            (b"AC1032" + bytes(4096), "invalid-dwg"),
            (b"AC1027" + b"X" * 512, "invalid-dwg"),
            (b"AC1021" + self.src.read_bytes()[6:], "unsupported-version"),
        ]
        for i, (payload, code) in enumerate(samples):
            path = self.folder / f"bad{i}.dwg"
            path.write_bytes(payload)
            with self.subTest(code=code), patch("subprocess.run") as run:
                with self.assertRaises(api.PreviewError) as ctx:
                    api.insert_dwg(self.doc, path, self.out)
                self.assertEqual(ctx.exception.code, code)
                self.assertEqual(ctx.exception.source, path)
                run.assert_not_called()
                self.assertEqual(path.read_bytes(), payload)
                self.assertFalse(self.out.exists())

    def test_model_decoder_fails_in_worker(self):
        bad = self.folder / "broken.dwg"
        bad.write_bytes(b"AC1032" + bytes(5) + b"X" * 4096)
        with self.assertRaises(api.PreviewError) as ctx:
            api.create_docx(bad, self.out)
        self.assertEqual(ctx.exception.code, "dwg-decode")
        self.assertEqual(ctx.exception.source, bad)
        self.assertFalse(self.out.exists())

    def test_empty_model(self):
        empty = self.folder / "empty.dwg"
        ezdwg.new("AC1032").save(empty)
        with self.assertRaises(api.PreviewError) as ctx:
            api.create_docx(empty, self.out)
        self.assertEqual(ctx.exception.code, "empty-model")
        self.assertFalse(self.out.exists())

    def test_missing_glyph_reports_input_entity_and_codepoint(self):
        model = ezdwg.new("AC1032")
        model.modelspace().add_text("sample\u0378", (1, 1, 0))
        path = self.folder / "label.dwg"
        model.save(path)
        with self.assertRaises(api.PreviewError) as ctx:
            api.insert_dwg(self.doc, path, self.out)
        err = ctx.exception
        self.assertEqual((err.source, err.code), (path, "missing-glyph"))
        self.assertIn("U+0378", err.details)
        self.assertIn("TEXT handle=", str(err))
        self.assertNotIn("sample", str(err))
        self.assertFalse(self.out.exists())

    def test_unreadable_custom_font_warns_without_blocking_geometry(self):
        font = self.folder / "simsun.ttc"
        font.write_bytes(b"invalid font")
        result = api.create_docx(self.src, self.out, font_dir=self.folder)
        self.assertIn("font-unreadable:simsun.ttc", result.warnings)
        self.assertEqual(font.read_bytes(), b"invalid font")
        self.assertEqual(api.list_drawings(self.out)[0].data, self.src.read_bytes())

    def test_native_font_directory_errors(self):
        for path, expected in (
            (self.folder / "missing", FileNotFoundError),
            (self.src, NotADirectoryError),
        ):
            with self.assertRaises(expected):
                api.create_docx(self.src, self.out, font_dir=path)
            self.assertFalse(self.out.exists())

    def test_child_timeout_and_abnormal_exit(self):
        for outcome, code in (
            (subprocess.TimeoutExpired(["child"], 120), "renderer-timeout"),
            (subprocess.CompletedProcess([], 7, stderr=b"private trace"), "renderer-exit"),
        ):
            with self.subTest(code=code), patch("subprocess.run", side_effect=[outcome]) as child:
                with self.assertRaises(api.PreviewError) as ctx:
                    api.create_docx(self.src, self.out)
                self.assertEqual(ctx.exception.code, code)
                self.assertNotIn("private trace", str(ctx.exception))
                self.assertFalse(child.call_args.kwargs["cwd"].exists())
                self.assertFalse(self.out.exists())

    def test_rejection_bad_renderer_metadata_and_checksum(self):
        png = api.list_drawings(self.doc)[0].preview
        meta = dict(
            reject=False,
            pixels=[1, 1],
            alerts=[],
            font_used=[],
            font_changes=[],
            output=hashlib.sha256(png).hexdigest(),
        )
        for data, code in (
            (None, "renderer-result"),
            ("{", "renderer-result"),
            (json.dumps({"error": True}), "renderer-result"),
            (json.dumps(meta), "renderer-result"),
            (json.dumps(dict(meta, pixels=[0, 0])), "renderer-result"),
            (json.dumps(dict(meta, output="wrong")), "renderer-checksum"),
            (json.dumps(dict(meta, reject=True, alerts=["touch-edge"])), "preview-rejected"),
        ):

            def child(*args, cwd, **kwargs):
                if data is not None:
                    (cwd / "result.json").write_text(data, encoding="utf8")
                (cwd / "image.png").write_bytes(png)
                return subprocess.CompletedProcess(args, 0)

            with self.subTest(code=code), patch("subprocess.run", side_effect=child):
                with self.assertRaises(api.PreviewError) as ctx:
                    api.create_docx(self.src, self.out)
                self.assertEqual(ctx.exception.code, code)
                if code == "preview-rejected":
                    self.assertEqual(ctx.exception.details, ("touch-edge",))
                self.assertFalse(self.out.exists())

    def test_unresolved_dimension_stops_both_writes(self):
        def child(*args, cwd, **kwargs):
            rejection = {"reject": True, "alerts": ["unresolved-dimension"]}
            (cwd / "result.json").write_text(json.dumps(rejection), encoding="utf8")
            return subprocess.CompletedProcess(args, 0)

        before = self.doc.read_bytes()
        for write, inputs in ((api.create_docx, ()), (api.insert_dwg, (self.doc,))):
            with self.subTest(write=write.__name__), patch("subprocess.run", side_effect=child):
                with self.assertRaises(api.PreviewError) as ctx:
                    write(*inputs, self.src, self.out)
                self.assertEqual(ctx.exception.code, "preview-rejected")
                self.assertEqual(ctx.exception.details, ("unresolved-dimension",))
                self.assertEqual(ctx.exception.source, self.src)
                self.assertFalse(self.out.exists())
                self.assertEqual(self.doc.read_bytes(), before)

    def test_invalid_second_dwg_is_not_a_preview_warning(self):
        bad = select_writer()(b"AC1032" + bytes(506))
        src = self.variant("word/embeddings/oleObject2.bin", bad)
        with self.assertRaises(api.StorageError) as ctx:
            api.extract_dwgs(src, self.folder / "recovered")
        err = ctx.exception
        self.assertEqual((err.code, err.source, err.index), ("invalid-dwg", src, 1))
        self.assertFalse((self.folder / "recovered").exists())

    def test_external_second_dwg_is_never_followed(self):
        with zipfile.ZipFile(self.pair) as archive:
            rels = archive.read(RELS).replace(
                b'Target="embeddings/oleObject2.bin"',
                b'TargetMode="External" Target="https://example.invalid/unused.bin"',
            )
        src = self.variant(RELS, rels)
        with self.assertRaises(api.DocumentError) as ctx:
            api.extract_dwgs(src, self.folder / "recovered")
        self.assertEqual((ctx.exception.code, ctx.exception.index), ("external-target", 1))
        self.assertFalse((self.folder / "recovered").exists())

    def test_document_limit_all_readers(self):
        size = self.doc.stat().st_size
        with patch.object(_limits, "DOCX_BYTES", size):
            self.assertEqual(len(api.list_drawings(self.doc)), 1)
        with patch.object(_limits, "DOCX_BYTES", size - 1), patch("zipfile.ZipFile") as archive:
            for func, args in (
                (api.list_drawings, ()),
                (api.extract_dwgs, (self.folder / "recovered",)),
                (api.fit_drawings, (self.out,)),
                (api.insert_dwg, (self.src, self.out)),
            ):
                with self.assertRaises(api.DocumentError) as ctx:
                    func(self.doc, *args)
                self.assertEqual(
                    (ctx.exception.code, ctx.exception.source), ("docx-too-large", self.doc)
                )
            archive.assert_not_called()
        self.assertFalse(self.out.exists())
        self.assertFalse((self.folder / "recovered").exists())

    def test_single_dwg_limit_before_render_and_ole_read(self):
        size = self.src.stat().st_size
        with patch.object(_limits, "DWG_BYTES", size):
            self.assertEqual(_limits.read_drawing(self.src), self.src.read_bytes())
            self.assertEqual(len(api.list_drawings(self.doc)), 1)
        with patch.object(_limits, "DWG_BYTES", size - 1):
            with patch("subprocess.run") as child, self.assertRaises(api.PreviewError) as ctx:
                api.create_docx(self.src, self.out)
            self.assertEqual(ctx.exception.code, "dwg-too-large")
            child.assert_not_called()
            with (
                patch("olefile.OleFileIO.openstream") as opened,
                self.assertRaises(api.StorageError) as ctx,
            ):
                api.list_drawings(self.doc)
            self.assertEqual((ctx.exception.code, ctx.exception.index), ("dwg-too-large", 0))
            opened.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_combined_budget_includes_repeated_references(self):
        with zipfile.ZipFile(self.pair) as archive:
            rels = archive.read(RELS).replace(b"oleObject2.bin", b"oleObject1.bin")
        src = self.variant(RELS, rels)
        size = self.src.stat().st_size * 2
        with patch.object(_limits, "TOTAL_DWG_BYTES", size):
            self.assertEqual(len(api.list_drawings(src)), 2)
        with (
            patch.object(_limits, "TOTAL_DWG_BYTES", size - 1),
            self.assertRaises(api.StorageError) as ctx,
        ):
            api.extract_dwgs(src, self.folder / "recovered")
        self.assertEqual((ctx.exception.code, ctx.exception.index), ("dwg-total-too-large", 1))
        self.assertFalse((self.folder / "recovered").exists())

    def test_zip_member_and_unpacked_limits_before_decompression(self):
        with zipfile.ZipFile(self.doc) as z:
            count = len(z.infolist())
            total = sum(info.file_size for info in z.infolist())
        with (
            patch.object(_limits, "ZIP_MEMBERS", count),
            patch.object(_limits, "UNPACKED_BYTES", total),
        ):
            self.assertEqual(len(api.list_drawings(self.doc)), 1)
        for setting, limit, code in (
            ("ZIP_MEMBERS", count - 1, "too-many-parts"),
            ("UNPACKED_BYTES", total - 1, "unpacked-too-large"),
        ):
            with patch.object(_limits, setting, limit), patch("zipfile.ZipFile.read") as read:
                with self.assertRaises(api.DocumentError) as ctx:
                    api.list_drawings(self.doc)
                self.assertEqual(ctx.exception.code, code)
                read.assert_not_called()

    def test_new_parts_can_exceed_output_budget(self):
        with zipfile.ZipFile(self.doc) as z:
            count = len(z.infolist())
        with (
            patch.object(_limits, "ZIP_MEMBERS", count),
            self.assertRaises(api.DocumentError) as ctx,
        ):
            api.insert_dwg(self.doc, self.src, self.out)
        self.assertEqual(ctx.exception.code, "too-many-parts")
        self.assertFalse(self.out.exists())

    def test_competing_fit_writers_have_one_complete_winner(self):
        barrier = threading.Barrier(2, timeout=15)
        original = self.doc.read_bytes()

        def synchronized(path, data):
            barrier.wait()
            publish(path, data)

        def compete(width):
            try:
                api.fit_drawings(self.doc, self.out, max_width_pt=width)
                return width
            except FileExistsError as exc:
                self.assertEqual(Path(exc.filename), self.out)
                return None

        with (
            patch("dwg_docx.sizing.publish", side_effect=synchronized),
            ThreadPoolExecutor(2) as pool,
        ):
            results = list(pool.map(compete, [120, 180]))
        self.assertEqual(results.count(None), 1)
        (item,) = api.list_drawings(self.out)
        self.assertEqual(item.width_pt, next(n for n in results if n is not None))
        self.assertEqual(item.data, self.src.read_bytes())
        self.assertEqual(list(self.folder.iterdir()), [self.out])
        self.assertEqual(self.doc.read_bytes(), original)

    def test_competing_extractions_preserve_winner_and_progress(self):
        barrier = threading.Barrier(2, timeout=15)
        first = self.folder / "drawing-001.dwg"

        def synchronized(path, data):
            if path == first:
                barrier.wait()
            publish(path, data)

        def compete(_):
            try:
                return api.extract_dwgs(self.pair, self.folder)
            except FileExistsError as exc:
                self.assertEqual(
                    (exc.completed_paths, exc.failed_index, exc.failed_path), ((), 0, first)
                )
                return None

        with (
            patch("dwg_docx.extract.publish", side_effect=synchronized),
            ThreadPoolExecutor(2) as pool,
        ):
            results = list(pool.map(compete, range(2)))
        self.assertEqual(results.count(None), 1)
        winner = next(paths for paths in results if paths)
        self.assertEqual(sorted(self.folder.iterdir()), winner)
        self.assertEqual([f.read_bytes() for f in winner], [self.src.read_bytes()] * 2)

    def test_second_path_claimed_after_preflight(self):
        first = self.folder / "drawing-001.dwg"
        second = self.folder / "drawing-002.dwg"

        def race(path, data):
            if path == second:
                with second.open("xb") as f:
                    f.write(b"other writer")
            publish(path, data)

        with (
            patch("dwg_docx.extract.publish", side_effect=race),
            self.assertRaises(FileExistsError) as ctx,
        ):
            api.extract_dwgs(self.pair, self.folder)
        err = ctx.exception
        self.assertEqual(
            (err.completed_paths, err.failed_index, err.failed_path), ((first,), 1, second)
        )
        self.assertEqual(first.read_bytes(), self.src.read_bytes())
        self.assertEqual(second.read_bytes(), b"other writer")
        self.assertEqual(sorted(self.folder.iterdir()), [first, second])
