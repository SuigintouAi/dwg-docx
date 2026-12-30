"""No installed fonts, network or user data required."""

import os
import shutil
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import ezdwg
import numpy as np
from matplotlib import get_data_path
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

import dwg_docx as api
from dwg_docx.render import preview
from dwg_docx.render._font_sources import Directory, normalize_map
from dwg_docx.render.fonts import BUNDLED, Candidates

FONTS = Path(get_data_path()) / "fonts" / "ttf"
SANS = FONTS / "DejaVuSans.ttf"
MONO = FONTS / "DejaVuSansMono.ttf"


class FontTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="font 试验 ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.empty = self.folder / "empty"
        self.empty.mkdir()

    def drawing(self, text="A12 ± 45°"):
        path = self.folder / "text.dwg"
        doc = ezdwg.new("AC1032")
        doc.text_styles["Standard"]["font"] = "TestFont.ttf"
        model = doc.modelspace()
        model.add_line((0, 0), (40, 15))
        model.add_text(text, (1, 1), height=2)
        doc.save(path)
        return path

    def test_no_system_root_and_no_system_fonts(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SystemRoot", None)
            db = Candidates(system=self.empty)
            choice = db.select("missing.shx")
            for c in "A1⌀Φ±°≤≥−²":
                self.assertEqual(db.names[db.index(c, choice)], "DejaVuSans.ttf")
            self.assertIn("missing.shx->DejaVuSans.ttf", db.subs)

    def test_name_lookup_never_follows_drawing_paths(self):
        folder = self.folder / "nested"
        folder.mkdir()
        shutil.copy(SANS, folder / "Outside.ttf")
        db = Candidates(system=self.empty, custom=self.folder)
        self.assertIsNone(db.select(str(folder / "Outside.ttf")).index)
        self.assertIsNone(db.select(r"..\nested\Outside.ttf").index)
        self.assertEqual(db.select("../Outside.ttf").name, "outside.ttf")

    def test_directory_exact_name_or_unique_stem(self):
        p = self.folder / "TestFont.TTF"
        shutil.copy(SANS, p)
        db = Candidates(system=self.empty, custom=self.folder)
        for name in ["testfont.ttf", "TestFont", r"CAD\TESTFONT.TTF"]:
            self.assertEqual(db.files[db.select(name).index], p)

    def test_duplicate_stem_requires_mapping(self):
        shutil.copy(SANS, self.folder / "Extra.ttf")
        shutil.copy(MONO, self.folder / "extra.otf")
        db = Candidates(system=self.empty, custom=self.folder, overrides={"EXTRA": MONO})
        self.assertEqual(db.files[db.select("extra").index], MONO)
        with self.assertRaises(api.PreviewError) as err:
            Directory(self.folder).match("extra")
        self.assertEqual(err.exception.code, "font-ambiguous")

    @unittest.skipUnless(sys.platform == "linux", "Case-sensitive directory and symlinks")
    def test_ambiguous_case_and_external_symlink(self):
        (self.folder / "link.ttf").symlink_to(SANS)
        self.assertIsNone(Directory(self.folder).match("link.ttf"))
        shutil.copy(SANS, self.folder / "same.ttf")
        shutil.copy(MONO, self.folder / "SAME.TTF")
        with self.assertRaises(api.PreviewError):
            Directory(self.folder).match("same.ttf")

    def test_invalid_font_map(self):
        for value in [{"": SANS}, {"a": MONO, "A": SANS}, {"../a": MONO}, {"a": self.empty}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_map(value)
        with self.assertRaises(FileNotFoundError):
            normalize_map({"a": self.folder / "missing.ttf"})

    def test_unreadable_explicit_file_is_not_silently_ignored(self):
        bad = self.folder / "wrong.ttf"
        bad.write_bytes(b"bad")
        with self.assertRaises(api.PreviewError) as err:
            preview(self.drawing().read_bytes(), font_map={"testfont.ttf": bad})
        self.assertEqual(err.exception.code, "font-map-unreadable")
        self.assertNotIn(str(self.folder), str(err.exception))

    def test_bundled_font_is_lazy_and_last(self):
        db = Candidates(system=self.empty)
        choice = db.select("unknown.shx")
        for c in "DWG 12 ±0.5 ⌀":
            db.index(c, choice)
        self.assertNotIn(BUNDLED, db.files)
        for c in "直径耦合剂磁轭铬钼钢桁榫钛铌锆":
            self.assertEqual(db.files[db.index(c, choice)], BUNDLED)
        self.assertEqual(db.files.count(BUNDLED), 1)
        self.assertEqual(db.files[db.index("H", choice)], SANS)
        self.assertIn("unknown.shx->" + BUNDLED.name, db.subs)

    def test_custom_directory_can_supply_a_missing_glyph_before_bundle(self):
        custom = self.folder / "Local.otf"
        shutil.copyfile(BUNDLED, custom)
        db = Candidates(system=self.empty, custom=self.folder, overrides={"latin": MONO})
        choice = db.select("latin")
        self.assertEqual(db.files[db.index("X", choice)], MONO)
        self.assertEqual(db.files[db.index("径", choice)], custom)
        self.assertNotIn(BUNDLED, db.files)
        self.assertEqual(db.files[db.select("local").index], custom)

    def test_dimension_uses_exact_outlines_and_uncovered_codepoints(self):
        db = Candidates(system=self.empty)
        names = db.dimension("直径⌀32 ±0.2", 2)
        self.assertEqual(db.used, {SANS.name, BUNDLED.name})
        self.assertEqual(len(names), 2)
        # Inspect the outlines produced by the same TextPath family list as the renderer.
        for char, path in [("直", BUNDLED), ("径", BUNDLED), ("⌀", SANS), ("3", SANS)]:
            wanted = TextPath((0, 0), char, size=1, prop=FontProperties(fname=str(path)))
            actual = TextPath((0, 0), char, size=1, prop=FontProperties(family=names))
            np.testing.assert_array_equal(actual.codes, wanted.codes)
            np.testing.assert_allclose(actual.vertices, wanted.vertices)
        with self.assertRaises(api.PreviewError) as caught:
            db.dimension("直径⌀32\u0378", 2)
        self.assertEqual(caught.exception.details, ("U+0378",))

    def test_mixed_text_roundtrips_with_explicit_partial_mapping(self):
        src = self.drawing("直径⌀32 ±0.2")
        output = self.folder / "mixed.docx"
        result = api.create_docx(src, output, font_map={"testfont.ttf": BUNDLED})
        self.assertIn(BUNDLED.name, result.fonts)
        self.assertGreaterEqual(len(result.fonts), 2)
        self.assertIn("font-substitution", result.warnings)
        (drawing,) = api.list_drawings(output)
        self.assertEqual(drawing.data, src.read_bytes())

    def test_partial_override_uses_same_name_before_the_packaged_fallback(self):
        system = self.folder / "system"
        system.mkdir()
        custom = self.folder / "preferred.otf"
        original = system / custom.name
        shutil.copyfile(SANS, custom)
        shutil.copyfile(BUNDLED, original)
        db = Candidates(system=system, custom=self.folder, overrides={custom.name: MONO})
        choice = db.select(custom.name)
        self.assertEqual(db.files[db.index("H", choice)], MONO)
        self.assertEqual(db.files[db.index("焊", choice)], original)
        self.assertNotIn(BUNDLED, db.files)
        self.assertEqual(db.files[db.index("H", choice)], MONO)

    def test_unavailable_bundle_does_not_affect_covered_text(self):
        db = Candidates(system=self.empty)
        choice = db.select("")
        with patch("dwg_docx.render.fonts.BUNDLED", self.empty / "missing.otf"):
            self.assertEqual(db.files[db.index("A", choice)], SANS)
            with self.assertRaises(api.PreviewError) as error:
                db.index("径", choice)
            self.assertEqual(error.exception.code, "font-bundle-unreadable")

    def test_dimension_checks_coverage(self):
        db = Candidates(system=self.empty, overrides={"txt": MONO})
        db.dimension("12±0.2", 2, "txt")
        self.assertEqual(db.used, {MONO.name})
        with self.assertRaises(api.PreviewError) as err:
            db.dimension("12\u0378", 2, "txt")
        self.assertEqual(err.exception.code, "dimension-font")
        self.assertEqual(err.exception.details, ("U+0378",))

    def test_unknown_glyph_is_rejected_in_worker(self):
        with self.assertRaises(api.PreviewError) as err:
            preview(self.drawing("A\u0378").read_bytes(), font_map={"TestFont.ttf": SANS})
        self.assertEqual(err.exception.code, "missing-glyph")
        self.assertIn("U+0378", err.exception.details)

    def test_concurrent_workers_keep_separate_fonts(self):
        data = self.drawing().read_bytes()
        folders = [self.folder / "one", self.folder / "two"]
        for directory, font in zip(folders, [SANS, MONO], strict=True):
            directory.mkdir()
            shutil.copy(font, directory / "TESTFONT.TTF")
        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = pool.map(lambda d: preview(data, font_dir=d), folders)
        self.assertNotEqual(left[0], right[0])
        for _, meta in (left, right):
            self.assertEqual(meta["font_used"], ["TESTFONT.TTF"])
        image, meta = preview(data, font_dir=folders[0], font_map={"testfont.ttf": MONO})
        self.assertEqual(image, right[0])
        self.assertIn("testfont.ttf->DejaVuSansMono.ttf", meta["font_changes"])
        self.assertIn("font-substitution", meta["alerts"])

    def test_font_map_affects_only_preview_in_both_operations(self):
        src = self.drawing()
        doc = self.folder / "one.docx"
        new = self.folder / "two.docx"
        first = api.create_docx(src, doc, font_map={"TestFont.ttf": SANS})
        second = api.insert_dwg(doc, src, new, font_map={"TestFont.ttf": MONO})
        self.assertEqual(first.fonts, (SANS.name,))
        self.assertEqual(second.fonts, (MONO.name,))
        a, b = api.list_drawings(new)
        self.assertEqual(a, api.list_drawings(doc)[0])
        self.assertNotEqual(a.preview, b.preview)
        self.assertEqual(a.data, b.data)
        self.assertEqual(b.data, src.read_bytes())
