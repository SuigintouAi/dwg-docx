"""Public, synthetic documents. Compare package members and the surrounding XML."""

import copy
import os
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from docx import Document
from fixtures.embedded import small_wmf
from fixtures.synthetic import circle
from lxml import etree as E

import dwg_docx as api
from dwg_docx._template import MC, OFFICE, PR, R, V, W
from dwg_docx.package import MAIN, RELS, TYPES

NS = dict(w=W, o=OFFICE, v=V, r=R, mc=MC)
RID = "{" + R + "}id"
PNG = "word/media/image1.png"
OLE = "word/embeddings/oleObject1.bin"


def members(doc):
    with zipfile.ZipFile(doc) as z:
        return {key: z.read(key) for key in z.namelist()}


def save(path, parts):
    with zipfile.ZipFile(path, "x") as z:
        for key, data in parts.items():
            z.writestr(key, data)
    return path


def alternate(node):
    """Represent one logical run in two viewer-dependent branches."""
    parent = node.getparent()
    container = E.SubElement(parent, f"{{{MC}}}AlternateContent", nsmap={"mc": MC})
    E.SubElement(container, f"{{{MC}}}Choice", Requires="w").append(node)
    E.SubElement(container, f"{{{MC}}}Fallback").append(copy.deepcopy(node))


class DocumentBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        base = Path(tmp.name)
        cls.src = circle(base / "sample.dwg")
        cls.one, cls.pair = base / "one.docx", base / "pair.docx"
        api.create_docx(cls.src, cls.one)
        api.insert_dwg(cls.one, cls.src, cls.pair)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.out = self.folder / "out.docx"

    def assert_rejected(self, path):
        original = path.read_bytes()
        for func, args in (
            (api.list_drawings, ()),
            (api.extract_dwgs, (self.folder / "dwgs",)),
            (api.insert_dwg, (self.src, self.out)),
            (api.fit_drawings, (self.out,)),
        ):
            with self.subTest(operation=func.__name__), self.assertRaises(api.DocumentError):
                func(path, *args)
            self.assertFalse(self.out.exists())
            self.assertFalse((self.folder / "dwgs").exists())
        self.assertEqual(path.read_bytes(), original)

    def assert_insert_preserved(self, previous, current):
        self.assertEqual({k for k in previous if previous[k] != current[k]}, {MAIN, RELS, TYPES})
        self.assertEqual(len(current.keys() - previous.keys()), 2)
        for key in (RELS, TYPES):
            before, after = E.fromstring(previous[key]), E.fromstring(current[key])
            self.assertEqual(len(after), len(before) + 2)
            self.assertEqual(
                [E.tostring(n) for n in before], [E.tostring(n) for n in after[: len(before)]]
            )

    def test_physical_cell_among_multiple_tables_and_header(self):
        doc = Document()
        doc.sections[0].header.paragraphs[0].text = "preserve header"
        doc.sections[0].footer.paragraphs[0].text = "preserve footer"
        doc.add_table(1, 1).cell(0, 0).add_table(1, 1).cell(0, 0).text = "nested"
        table = doc.add_table(1, 3)
        table.cell(0, 0).merge(table.cell(0, 1)).text = "two columns"
        cell = table.cell(0, 2)
        cell.text = "before drawing"
        cell.add_paragraph().alignment = 2
        path = self.folder / "base.docx"
        doc.save(path)
        original = path.read_bytes()
        before = members(path)
        api.insert_dwg(path, self.src, self.out, target=api.TableCell(1, 0, 1, 1))
        after = members(self.out)
        self.assert_insert_preserved(before, after)
        tree = E.fromstring(after[MAIN])
        p = tree.findall("w:body/w:tbl", NS)[1].findall("w:tr/w:tc", NS)[1].findall("w:p", NS)[1]
        self.assertIsNotNone(p.find("w:r/w:object/o:OLEObject", NS))
        p.remove(p.find("w:r", NS))
        self.assertEqual(E.tostring(tree), E.tostring(E.fromstring(before[MAIN])))
        self.assertEqual(path.read_bytes(), original)

    def test_merge_start_and_continuation(self):
        doc = Document()
        table = doc.add_table(2, 1)
        table.cell(0, 0).merge(table.cell(1, 0))
        path = self.folder / "merged.docx"
        doc.save(path)
        with self.assertRaises(api.LocationError):
            api.insert_dwg(path, self.src, self.out, target=api.TableCell(0, 1, 0))
        self.assertFalse(self.out.exists())
        api.insert_dwg(path, self.src, self.out, target=api.TableCell(0, 0, 0))
        self.assertIn("OLEObject", Document(self.out).tables[0].cell(0, 0)._tc.xml)

    def test_existing_drawing_moves_down_without_other_changes(self):
        parts = members(self.one)
        root = E.fromstring(parts[MAIN])
        first = E.Element(f"{{{W}}}p")
        E.SubElement(first, f"{{{W}}}pPr")
        root.find("w:body", NS).insert(0, first)
        path = save(self.folder / "before.docx", {**parts, MAIN: E.tostring(root)})
        (original,) = api.list_drawings(path)
        result = api.insert_dwg(path, self.src, self.out, target=api.Paragraph(0))
        new, old = api.list_drawings(self.out)
        self.assertEqual(new.object_id, result.object_id)
        self.assertEqual(old, replace(original, index=1))

    def test_reserved_targets_include_all_parts_but_not_external_links(self):
        parts = members(self.one)
        for part, target in (
            ("word/_rels/header1.xml.rels", "media/im%61ge2.png#bookmark"),
            ("word/_rels/footer1.xml.rels", "/word/embeddings/oleObject2.bin"),
            ("word/charts/_rels/chart1.xml.rels", "../media/image3.png"),
            ("word/_rels/footnotes.xml.rels", "media/IMAGE4.png"),
            ("_rels/.rels", "word/media/image5.png"),
        ):
            root = (
                E.fromstring(parts[part]) if part in parts else E.Element(f"{{{PR}}}Relationships")
            )
            kind = "/oleObject" if target.endswith(".bin") else "/image"
            E.SubElement(root, f"{{{PR}}}Relationship", Id="local", Target=target, Type=R + kind)
            E.SubElement(
                root, f"{{{PR}}}Relationship", Id="bookmark", Target="#a", Type=R + "/hyperlink"
            )
            E.SubElement(
                root,
                f"{{{PR}}}Relationship",
                Id="link",
                Target="/word/media/image6.png",
                TargetMode="External",
                Type=R + "/image",
            )
            parts[part] = E.tostring(root)
        src = save(self.folder / "other.docx", parts)
        original = src.read_bytes()
        api.insert_dwg(src, self.src, self.out)
        after = members(self.out)
        self.assert_insert_preserved(parts, after)
        self.assertEqual(
            after.keys() - parts.keys(), {"word/media/image6.png", "word/embeddings/oleObject3.bin"}
        )
        self.assertEqual(src.read_bytes(), original)

    def test_reserved_targets_require_readable_relationships(self):
        for i, damaged in enumerate((b"<broken", b"<unknown/>")):
            parts = members(self.one)
            parts["word/_rels/header1.xml.rels"] = damaged
            source = save(self.folder / f"{i}.docx", parts)
            with self.assertRaises(api.DocumentError) as ctx:
                api.insert_dwg(source, self.src, self.out)
            self.assertEqual(ctx.exception.source, source)
            self.assertFalse(self.out.exists())
            self.assertEqual(len(api.list_drawings(source)), 1)

    def test_non_cad_object_unusual_relationships_and_reserved_names(self):
        parts = members(self.pair)
        root, rels = E.fromstring(parts[MAIN]), E.fromstring(parts[RELS])
        root.find(".//o:OLEObject", NS).set("ProgID", "Other.Object.1")
        parts[OLE] = b"opaque non-CAD payload"
        for rel in rels:
            old = rel.get("Id")
            rel.set("Id", "custom_" + old)
            rel.set("Target", "/word/" + rel.get("Target"))
            for node in root.iter():
                if node.get(RID) == old:
                    node.set(RID, rel.get("Id"))
        # Neither a dangling reference nor an existing unused target may be repurposed.
        E.SubElement(root.find("w:body/w:p", NS), f"{{{W}}}hyperlink", {RID: "rId1"})
        E.SubElement(
            rels,
            f"{{{PR}}}Relationship",
            Id="reserved",
            Type=R + "/image",
            Target="media/image3.png",
        )
        parts[MAIN], parts[RELS] = E.tostring(root), E.tostring(rels)
        path = save(self.folder / "mixed.docx", parts)
        (old,) = api.list_drawings(path)
        api.insert_dwg(path, self.src, self.out)
        after = members(self.out)
        self.assert_insert_preserved(parts, after)
        self.assertNotIn("word/media/image3.png", after)
        self.assertNotIn("rId1", [rel.get("Id") for rel in E.fromstring(after[RELS])])
        body = E.fromstring(after[MAIN]).find("w:body", NS)
        self.assertEqual(body[-1].tag, f"{{{W}}}sectPr")
        body.remove(body[-2])
        self.assertEqual(E.tostring(body), E.tostring(root.find("w:body", NS)))
        self.assertEqual(api.list_drawings(self.out)[0], old)
        fitted = self.folder / "fit.docx"
        self.assertEqual(
            api.fit_drawings(self.out, fitted, index=1, max_width_pt=100).changed, (1,)
        )
        resized = members(fitted)
        self.assertEqual({k for k in after if after[k] != resized[k]}, {MAIN})
        self.assertEqual(api.list_drawings(fitted)[0], old)
        self.assertEqual(
            E.tostring(E.fromstring(resized[MAIN]).find("w:body/w:p", NS)),
            E.tostring(root.find("w:body/w:p", NS)),
        )

    def test_ambiguous_compatibility_branches(self):
        for index, tag in enumerate(("w:r", "o:OLEObject", "v:shape")):
            with self.subTest(tag=tag):
                parts = members(self.one)
                tree = E.fromstring(parts[MAIN])
                alternate(tree.find(".//" + tag, NS))
                parts[MAIN] = E.tostring(tree)
                self.assert_rejected(save(self.folder / f"branch{index}.docx", parts))

    def test_unrelated_choice_and_bookmark_link_are_preserved(self):
        parts = members(self.one)
        tree, rels = E.fromstring(parts[MAIN]), E.fromstring(parts[RELS])
        paragraph = tree.find("w:body/w:p", NS)
        link = E.SubElement(paragraph, f"{{{W}}}hyperlink", {RID: "jump"})
        run = E.SubElement(link, f"{{{W}}}r")
        E.SubElement(run, f"{{{W}}}t").text = "keep this text"
        alternate(run)
        E.SubElement(
            rels, f"{{{PR}}}Relationship", Id="jump", Type=R + "/hyperlink", Target="#bookmark"
        )
        parts[MAIN] = b"<!--before-->" + E.tostring(tree) + b"<!--after-->"
        parts[RELS] = E.tostring(rels)
        path = save(self.folder / "unrelated.docx", parts)
        api.insert_dwg(path, self.src, self.out)
        after = members(self.out)
        self.assert_insert_preserved(parts, after)
        root = E.fromstring(after[MAIN])
        self.assertEqual(root.getprevious().text, "before")
        self.assertEqual(root.getnext().text, "after")
        self.assertEqual(E.tostring(root.find("w:body/w:p", NS)), E.tostring(paragraph))
        self.assertEqual(len(api.list_drawings(self.out)), 2)

    def test_conflicting_shape_id_and_multiple_shapes(self):
        for mode in ("mismatch", "multiple"):
            parts = members(self.one)
            tree = E.fromstring(parts[MAIN])
            shape = tree.find(".//v:shape", NS)
            if mode == "mismatch":
                shape.set("id", "unrelated")
            else:
                shape.getparent().append(copy.deepcopy(shape))
            parts[MAIN] = E.tostring(tree)
            self.assert_rejected(save(self.folder / f"{mode}.docx", parts))

    def test_incompatible_picture_definition(self):
        parts = members(self.one)
        tree = E.fromstring(parts[MAIN])
        tree.find(".//v:shapetype", NS).set(f"{{{OFFICE}}}spt", "1")
        path = save(self.folder / "wrong-type.docx", {**parts, MAIN: E.tostring(tree)})
        with self.assertRaises(api.DocumentError):
            api.insert_dwg(path, self.src, self.out)
        self.assertFalse(self.out.exists())

    def test_misdirected_main_part(self):
        parts = members(self.one)
        parts["_rels/.rels"] = parts["_rels/.rels"].replace(b"word/document.xml", b"other.xml")
        self.assert_rejected(save(self.folder / "wrong-root.docx", parts))

    def test_wmf_aspect_ratio_and_non_target_png(self):
        parts = members(self.pair)
        parts.pop(PNG)
        parts["word/media/returned.wmf"] = small_wmf()
        for name in (RELS, TYPES):
            parts[name] = parts[name].replace(b"image1.png", b"returned.wmf")
        parts[TYPES] = parts[TYPES].replace(b"image/png", b"image/x-wmf", 1)
        path = save(self.folder / "mixed-preview.docx", parts)
        first, second = api.list_drawings(path)
        self.assertEqual((first.preview_format, second.preview_format), ("wmf", "png"))
        api.fit_drawings(path, self.out, index=0, max_width_pt=100)
        a, b = api.list_drawings(self.out)
        self.assertEqual(a, replace(first, width_pt=100, height_pt=50))
        self.assertEqual(b, second)
        after = members(self.out)
        self.assertEqual({k for k in parts if parts[k] != after[k]}, {MAIN})

    def test_recover_only_dwg_on_preview_failure(self):
        for problem in ("missing", "truncated", "bad_crc", "external", "empty", "no_image"):
            with self.subTest(problem=problem):
                parts = members(self.one)
                if problem == "missing":
                    parts.pop(PNG)
                elif problem == "truncated":
                    parts[PNG] = parts[PNG][:-2]
                elif problem == "bad_crc":
                    raw = bytearray(parts[PNG])
                    raw[-16] ^= 1
                    parts[PNG] = bytes(raw)
                elif problem == "external":
                    tree = E.fromstring(parts[RELS])
                    next(r for r in tree if r.get("Type") == R + "/image").set(
                        "TargetMode", "External"
                    )
                    parts[RELS] = E.tostring(tree)
                elif problem == "empty":
                    parts[PNG] = b""
                else:
                    tree = E.fromstring(parts[MAIN])
                    image = tree.find(".//v:imagedata", NS)
                    image.getparent().remove(image)
                    parts[MAIN] = E.tostring(tree)
                path = save(self.folder / f"{problem}.docx", parts)
                with self.assertWarnsRegex(api.PreviewWarning, "index 0"):
                    (recovered,) = api.extract_dwgs(path, self.folder / problem)
                self.assertEqual(recovered.read_bytes(), self.src.read_bytes())
                with self.assertRaises(api.DocumentError):
                    api.fit_drawings(path, self.out)
                with self.assertRaises(api.DocumentError):
                    api.insert_dwg(path, self.src, self.out)
                self.assertFalse(self.out.exists())

    def test_never_recover_bad_storage_or_external_dwg(self):
        for problem, error in (("ole", api.StorageError), ("external", api.DocumentError)):
            parts = members(self.one)
            parts.pop(PNG)
            if problem == "ole":
                parts[OLE] = b"broken"
            else:
                parts[RELS] = parts[RELS].replace(
                    b'Target="embeddings/', b'TargetMode="External" Target="embeddings/'
                )
            path = save(self.folder / f"{problem}.docx", parts)
            with self.assertRaises(error):
                api.extract_dwgs(path, self.folder / "dwgs")
            self.assertFalse((self.folder / "dwgs").exists())

    def test_one_damaged_preview_preserves_batch_order(self):
        parts = members(self.pair)
        parts.pop("word/media/image2.png")
        path = save(self.folder / "second.docx", parts)
        output = self.folder / "dwgs"
        with self.assertWarnsRegex(api.PreviewWarning, "index 1"):
            paths = api.extract_dwgs(path, output)
        self.assertEqual(paths, [output / "drawing-001.dwg", output / "drawing-002.dwg"])
        self.assertEqual([p.read_bytes() for p in paths], [self.src.read_bytes()] * 2)
        with self.assertRaises(api.DocumentError):
            api.fit_drawings(path, self.out, index=0, max_width_pt=100)
        self.assertFalse(self.out.exists())

    def test_interrupted_batch_reports_committed_paths(self):
        folder = self.folder / "dwgs"
        first, second = folder / "drawing-001.dwg", folder / "drawing-002.dwg"
        sync = os.fsync
        calls = []

        def fail_second(fd):
            calls.append(fd)
            if len(calls) == 2:
                raise PermissionError("simulated write failure")
            sync(fd)

        with patch("os.fsync", side_effect=fail_second), self.assertRaises(PermissionError) as ctx:
            api.extract_dwgs(self.pair, folder)
        self.assertEqual(ctx.exception.completed_paths, (first,))
        self.assertEqual(ctx.exception.failed_index, 1)
        self.assertEqual(ctx.exception.failed_path, second)
        self.assertEqual(list(folder.iterdir()), [first])
        self.assertEqual(first.read_bytes(), self.src.read_bytes())
        with self.assertRaises(FileExistsError) as conflict:
            api.extract_dwgs(self.pair, folder)
        self.assertEqual(conflict.exception.completed_paths, ())
        self.assertEqual(conflict.exception.failed_path, first)
        self.assertEqual(list(folder.iterdir()), [first])
