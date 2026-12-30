"""Exercise existing objects without a DWG decoder, renderer, desktop or native writer."""

import errno
import io
import os
import tempfile
import threading
import unittest
import warnings
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from fixtures.embedded import PAYLOADS, pair, storage
from lxml import etree as E
from PIL import Image

import dwg_docx as api
from dwg_docx._template import W
from dwg_docx.extract import entries
from dwg_docx.package import MAIN


def parts(path):
    with zipfile.ZipFile(path) as package:
        return {key: package.read(key) for key in package.namelist()}


class PortableTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="图纸 ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.doc = self.root / "源 报告.docx"
        self.out = self.root / "另存.docx"
        self.folder = self.root / "回提"
        self.package = pair()
        self.save()

    def save(self):
        self.doc.write_bytes(self.package.encode(added=True))

    def require_hard_links(self):
        # Windows normally publishes via rename. Some Windows sandboxes forbid
        # exercising the other branch even for files created by this test.
        if os.name == "nt":
            probe = self.root / "link"
            try:
                os.link(self.doc, probe)
            except PermissionError:
                self.skipTest("Windows temporary directory denies hard links")
            probe.unlink()

    def test_body_and_cell_order_and_bytes(self):
        original = self.doc.read_bytes()
        first, second = api.list_drawings(self.doc)
        self.assertEqual((first.index, second.index), (0, 1))
        self.assertEqual((first.object_id, second.object_id), ("_1", "_2"))
        self.assertEqual((first.preview_format, second.preview_format), ("png", "wmf"))
        self.assertEqual((first.data, second.data), PAYLOADS)
        paths = api.extract_dwgs(self.doc, self.folder)
        self.assertEqual([path.name for path in paths], ["drawing-001.dwg", "drawing-002.dwg"])
        self.assertEqual(tuple(path.read_bytes() for path in paths), PAYLOADS)
        self.assertEqual(self.doc.read_bytes(), original)

    def test_only_target_box_changes_and_second_fit_is_idempotent(self):
        original = self.doc.read_bytes()
        before = parts(self.doc)
        first, second = api.list_drawings(self.doc)
        for index, height in [(0, 80), (1, 60)]:
            with self.subTest(index=index):
                dest = self.root / f"fit-{index}.docx"
                result = api.fit_drawings(self.doc, dest, index=index, max_width_pt=120)
                self.assertEqual(result.changed, (index,))
                expected = [first, second]
                expected[index] = replace(expected[index], width_pt=120, height_pt=height)
                self.assertEqual(api.list_drawings(dest), expected)
                after = parts(dest)
                self.assertEqual(set(before), set(after))
                self.assertEqual({k for k in before if before[k] != after[k]}, {MAIN})
                again = self.root / f"again-{index}.docx"
                self.assertFalse(
                    api.fit_drawings(dest, again, index=index, max_width_pt=120).changed
                )
                self.assertEqual(again.read_bytes(), dest.read_bytes())
        self.assertEqual(self.doc.read_bytes(), original)

    def test_bad_preview_allows_recovery_only(self):
        for ext, index in [("png", 0), ("wmf", 1)]:
            with self.subTest(ext=ext):
                self.package = pair()
                key = next(k for k in self.package.parts if k.endswith("." + ext))
                self.package.parts[key] = b"broken"
                self.save()
                with self.assertRaises(api.DocumentError) as ctx:
                    api.list_drawings(self.doc)
                self.assertEqual(ctx.exception.index, index)
                with self.assertRaises(api.DocumentError):
                    api.fit_drawings(self.doc, self.out)
                self.assertFalse(self.out.exists())
                with self.assertWarnsRegex(api.PreviewWarning, f"index {index}"):
                    files = api.extract_dwgs(self.doc, self.folder / ext)
                self.assertEqual(tuple(p.read_bytes() for p in files), PAYLOADS)

    def test_target_dimensions_must_be_unique_even_without_resizing(self):
        shape = next(entries(self.package))[2]
        for n, extra in enumerate(
            ("width:300pt", "WIDTH : 10in", "width:640pt", "Height:90%", "height:")
        ):
            with self.subTest(extra=extra):
                shape.set("style", "width:300pt;height:200pt;" + extra)
                self.save()
                original = self.doc.read_bytes()
                for limit in (420, 120):
                    with self.assertRaises(api.DocumentError) as ctx:
                        dest = self.root / f"invalid-{n}-{limit}.docx"
                        api.fit_drawings(self.doc, dest, index=0, max_width_pt=limit)
                    self.assertEqual((ctx.exception.source, ctx.exception.index), (self.doc, 0))
                    self.assertFalse(dest.exists())
                first, _ = api.list_drawings(self.doc)
                self.assertIsNone(
                    first.width_pt if extra.lower().startswith("width") else first.height_pt
                )
                other = self.root / f"other-{n}.docx"
                api.fit_drawings(self.doc, other, index=1, max_width_pt=120)
                self.assertEqual(api.list_drawings(other)[0], first)
                self.assertIn(shape.get("style").encode(), parts(other)[MAIN])
                files = api.extract_dwgs(self.doc, self.folder / str(n))
                self.assertEqual(tuple(f.read_bytes() for f in files), PAYLOADS)
                self.assertEqual(self.doc.read_bytes(), original)

    def test_fit_reports_second_invalid_style_without_writing_first(self):
        shape = list(entries(self.package))[1][2]
        for style in ("height:200pt", "width:0pt;height:3pt", "width:7cm;height:2pt"):
            with self.subTest(style=style):
                shape.set("style", style)
                self.save()
                original = self.doc.read_bytes()
                with self.assertRaises(api.DocumentError) as ctx:
                    api.fit_drawings(self.doc, self.out, max_width_pt=120)
                self.assertEqual((ctx.exception.source, ctx.exception.index), (self.doc, 1))
                self.assertFalse(self.out.exists())
                self.assertEqual(self.doc.read_bytes(), original)

    def test_second_broken_container_has_source_and_index(self):
        list(entries(self.package))[1][1].set("ShapeID", "unmatched")
        self.save()
        for method, args in (
            (api.list_drawings, ()),
            (api.extract_dwgs, (self.folder,)),
            (api.fit_drawings, (self.out,)),
        ):
            with self.subTest(method=method), self.assertRaises(api.DocumentError) as ctx:
                method(self.doc, *args)
            self.assertEqual((ctx.exception.source, ctx.exception.index), (self.doc, 1))
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.out.exists())

    def test_revisions_preserve_stored_order_and_non_target_object(self):
        for revision in ("del", "ins", "moveFrom", "moveTo"):
            with self.subTest(revision=revision):
                self.package = pair()
                run = next(entries(self.package))[0].getparent()
                E.SubElement(run.getparent(), f"{{{W}}}{revision}").append(run)
                self.save()
                first, second = api.list_drawings(self.doc)
                dest = self.root / f"{revision}.docx"
                result = api.fit_drawings(self.doc, dest, index=1, max_width_pt=120)
                self.assertEqual(result.changed, (1,))
                new_first, new_second = api.list_drawings(dest)
                self.assertEqual(new_first, first)
                self.assertEqual(new_second, replace(second, width_pt=120, height_pt=60))
                self.assertIsNotNone(E.fromstring(parts(dest)[MAIN]).find(f".//{{{W}}}{revision}"))
                files = api.extract_dwgs(dest, self.folder / revision)
                self.assertEqual(tuple(f.read_bytes() for f in files), PAYLOADS)

    def test_quantized_ratio_stabilizes_without_exceeding_fresh_limit(self):
        shape = next(entries(self.package))[2]
        shape.set("style", "min-width:7pt; WIDTH : 300PT ;height:200pt;rotation:0")
        image = io.BytesIO()
        Image.new("1", (3000, 1763)).save(image, "PNG")
        self.package.parts["word/media/image1.png"] = image.getvalue()
        self.save()
        options = dict(index=0, max_width_pt=200)
        api.fit_drawings(self.doc, self.out, **options)
        first = api.list_drawings(self.out)[0]
        self.assertEqual((first.width_pt, first.height_pt), (200, 117.53))
        self.assertIn(
            b"min-width:7pt; WIDTH : 200.00pt ;height:117.53pt;rotation:0", parts(self.out)[MAIN]
        )
        again = self.root / "again.docx"
        self.assertEqual(api.fit_drawings(self.out, again, **options).changed, ())
        self.assertEqual(self.out.read_bytes(), again.read_bytes())
        smaller = self.root / "smaller.docx"
        api.fit_drawings(again, smaller, index=0, max_width_pt=199.999)
        self.assertLessEqual(api.list_drawings(smaller)[0].width_pt, 199.999)

    def test_corrupt_second_storage_aborts_before_any_output(self):
        for blob in (b"broken", storage(bytes(256))):
            self.package.parts["word/embeddings/oleObject2.bin"] = blob
            self.save()
            with self.assertRaises(api.StorageError) as ctx:
                api.extract_dwgs(self.doc, self.folder)
            self.assertEqual(ctx.exception.index, 1)
            self.assertFalse(self.folder.exists())

    def test_external_storage_is_never_followed(self):
        rel = next(r for r in self.package.rels if r.get("Type").endswith("/oleObject"))
        rel.set("TargetMode", "External")
        self.save()
        with self.assertRaises(api.DocumentError) as ctx:
            api.extract_dwgs(self.doc, self.folder)
        self.assertEqual(ctx.exception.code, "external-target")
        self.assertFalse(self.folder.exists())

    def test_existing_second_destination_blocks_first(self):
        self.folder.mkdir()
        occupied = self.folder / "drawing-002.dwg"
        occupied.write_bytes(b"prior")
        with self.assertRaises(FileExistsError) as ctx:
            api.extract_dwgs(self.doc, self.folder)
        self.assertEqual(ctx.exception.completed_paths, ())
        self.assertEqual(ctx.exception.failed_index, 1)
        self.assertEqual(list(self.folder.iterdir()), [occupied])
        self.assertEqual(occupied.read_bytes(), b"prior")

    def test_cleanup_error_after_link_tracks_commit_even_in_strict_mode(self):
        self.require_hard_links()
        with patch("dwg_docx.package.os", wraps=os) as system:
            system.name = "posix"
            with patch.object(Path, "unlink", side_effect=PermissionError("cleanup")):
                with self.assertWarns(RuntimeWarning) as notice:
                    paths = api.extract_dwgs(self.doc, self.folder)
                self.assertEqual(tuple(f.read_bytes() for f in paths), PAYLOADS)
                self.assertTrue(notice.warning.temporary_path.samefile(paths[0]))
                strict = self.root / "strict"
                with warnings.catch_warnings(), self.assertRaises(RuntimeWarning) as ctx:
                    warnings.simplefilter("error", RuntimeWarning)
                    api.extract_dwgs(self.doc, strict)
                first = strict / "drawing-001.dwg"
                self.assertEqual(ctx.exception.completed_paths, (first,))
                self.assertEqual(first.read_bytes(), PAYLOADS[0])
                self.assertTrue(ctx.exception.temporary_path.samefile(first))
                self.assertFalse((strict / "drawing-002.dwg").exists())

    def test_cleanup_warning_on_second_link_reports_both_outputs(self):
        self.require_hard_links()
        unlink = Path.unlink
        calls = []

        def cleanup(tmp, **kwargs):
            calls.append(tmp)
            if len(calls) == 2:
                raise PermissionError("cleanup")
            unlink(tmp, **kwargs)

        with (
            patch("dwg_docx.package.os", wraps=os) as system,
            patch.object(Path, "unlink", cleanup),
            warnings.catch_warnings(),
            self.assertRaises(RuntimeWarning) as ctx,
        ):
            system.name = "posix"
            warnings.simplefilter("error", RuntimeWarning)
            api.extract_dwgs(self.doc, self.folder)
        paths = ctx.exception.completed_paths
        self.assertEqual(tuple(path.read_bytes() for path in paths), PAYLOADS)
        self.assertFalse(calls[0].exists())
        self.assertTrue(ctx.exception.temporary_path.samefile(paths[1]))

    def test_cleanup_error_before_commit_preserves_sync_failure(self):
        failure = OSError(errno.ENOSPC, "sync")
        with (
            patch("dwg_docx.package.os.fsync", side_effect=failure),
            patch.object(Path, "unlink", side_effect=PermissionError("cleanup")),
            self.assertRaises(OSError) as ctx,
        ):
            api.fit_drawings(self.doc, self.out)
        self.assertIs(ctx.exception, failure)
        self.assertIn("cleanup", failure.__notes__[0])
        self.assertFalse(self.out.exists())

    def test_cleanup_failure_cannot_hide_write_error_or_competitor(self):
        for primary in (FileExistsError("winner"), OSError(errno.ENOSPC, "disk")):
            with (
                self.subTest(primary=primary),
                patch("dwg_docx.package.os", wraps=os) as system,
                patch.object(Path, "unlink", side_effect=PermissionError("cleanup")),
            ):
                system.name = "posix"
                system.link.side_effect = primary
                with self.assertRaises(type(primary)) as ctx:
                    api.extract_dwgs(self.doc, self.folder)
                exc = ctx.exception
                if not isinstance(primary, FileExistsError):
                    self.assertIs(exc, primary)
                self.assertEqual((exc.completed_paths, exc.failed_index), ((), 0))
                self.assertEqual(exc.failed_path, self.folder / "drawing-001.dwg")
                self.assertTrue(any("cleanup" in note.lower() for note in exc.__notes__))
                self.assertFalse(exc.failed_path.exists())

    def test_unavailable_hard_links_do_not_fall_back_to_overwriting(self):
        with patch("dwg_docx.package.os", wraps=os) as system:
            system.name = "posix"
            system.link.side_effect = OSError(errno.ENOTSUP, "Hard links unavailable")
            with self.assertRaises(OSError) as ctx:
                api.fit_drawings(self.doc, self.out, max_width_pt=80)
            self.assertEqual(ctx.exception.errno, errno.ENOTSUP)
            system.rename.assert_not_called()
            system.replace.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [self.doc])

    def test_link_failure_preserves_first_file_and_cleans_temporary_file(self):
        self.require_hard_links()

        def link(src, dest):
            if dest.name == "drawing-002.dwg":
                raise PermissionError(errno.EPERM, "Hard links prohibited")
            os.link(src, dest)

        with patch("dwg_docx.package.os", wraps=os) as system:
            system.name = "posix"
            system.link.side_effect = link
            with self.assertRaises(PermissionError) as ctx:
                api.extract_dwgs(self.doc, self.folder)
        first = self.folder / "drawing-001.dwg"
        err = ctx.exception
        self.assertEqual((err.completed_paths, err.failed_index), ((first,), 1))
        self.assertEqual(err.failed_path, self.folder / "drawing-002.dwg")
        self.assertEqual(first.read_bytes(), PAYLOADS[0])
        self.assertEqual(list(self.folder.iterdir()), [first])

    def test_competing_hard_links_publish_one_complete_document(self):
        self.require_hard_links()
        barrier = threading.Barrier(2, timeout=15)

        def compete(width):
            try:
                api.fit_drawings(self.doc, self.out, max_width_pt=width)
            except FileExistsError:
                return None
            return width

        def link(src, dest):
            barrier.wait()
            os.link(src, dest)

        # Exercise the POSIX branch with real hard links, also on a Windows NTFS checkout.
        with patch("dwg_docx.package.os", wraps=os) as system:
            system.name = "posix"
            system.link.side_effect = link
            with ThreadPoolExecutor(2) as pool:
                results = list(pool.map(compete, [90, 120]))
        self.assertEqual(results.count(None), 1)
        winner = next(w for w in results if w is not None)
        drawings = api.list_drawings(self.out)
        self.assertEqual([d.width_pt for d in drawings], [winner, winner])
        self.assertEqual(tuple(d.data for d in drawings), PAYLOADS)
        self.assertEqual(set(self.root.iterdir()), {self.doc, self.out})

    def check_writer_unavailable(self):
        drawing = self.root / "input.dwg"
        drawing.write_bytes(PAYLOADS[0])
        with patch("dwg_docx.insert.preview") as renderer:
            for func, args in [(api.create_docx, ()), (api.insert_dwg, (self.doc,))]:
                with (
                    self.subTest(operation=func.__name__),
                    self.assertRaises(api.StorageError) as ctx,
                ):
                    func(*args, drawing, self.out)
                self.assertEqual(ctx.exception.code, "writer-unavailable")
                self.assertEqual(ctx.exception.source, drawing)
                self.assertFalse(self.out.exists())
            renderer.assert_not_called()

    def test_missing_extension_fails_before_rendering(self):
        with patch("dwg_docx._writer.import_module", side_effect=ImportError):
            self.check_writer_unavailable()

    def test_removed_backend_fails_before_rendering(self):
        with (
            patch.dict(os.environ, DWG_DOCX_WRITER="windows"),
            patch("dwg_docx._writer.import_module") as loader,
        ):
            self.check_writer_unavailable()
            loader.assert_not_called()
