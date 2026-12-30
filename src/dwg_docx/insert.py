"""Build a native drawing object, keeping the input document untouched."""

import warnings
from collections.abc import Mapping
from dataclasses import replace

from lxml import etree as E

from ._limits import read_document, read_drawing
from ._template import MC, OFFICE, R, V, W, blank, picdef
from ._writer import select_writer
from .errors import DocumentError, LocationError, PreviewWarning, input_context
from .extract import drawings
from .models import File, InsertResult, Paragraph, TableCell
from .package import Package, fresh, output_path, publish
from .render import preview
from .sizing import bounds, fit, native


def _child(parent, name, index):
    nodes = parent.findall("{" + W + "}" + name)
    if type(index) is not int or not 0 <= index < len(nodes):
        raise LocationError(f"Missing {name} at XML index {index!r}")
    return nodes[index]


def _paragraph(body, target):
    if target is None:
        p = E.Element("{" + W + "}p")
        sections = body.findall("{" + W + "}sectPr")
        if not sections:
            body.append(p)
        elif len(sections) == 1 and not any(
            isinstance(n.tag, str) for n in sections[0].itersiblings()
        ):
            sections[0].addprevious(p)
        else:
            raise LocationError("Expected one final body section definition")
        props = E.SubElement(p, "{" + W + "}pPr")
        E.SubElement(props, "{" + W + "}jc", {"{" + W + "}val": "center"})
        return p
    if isinstance(target, Paragraph):
        p = _child(body, "p", target.index)
    elif isinstance(target, TableCell):
        table = _child(body, "tbl", target.table)
        row = _child(table, "tr", target.row)
        cell = _child(row, "tc", target.cell)
        # A gridSpan or a merge start owns its content. A continuation does not.
        for axis in ("vMerge", "hMerge"):
            merges = cell.findall(f"{{{W}}}tcPr/{{{W}}}{axis}")
            if merges and (len(merges) != 1 or merges[0].get("{" + W + "}val") != "restart"):
                raise LocationError(f"Cannot insert into a {axis} continuation or invalid merge")
        p = _child(cell, "p", target.paragraph)
    else:
        raise LocationError("Expected Paragraph, TableCell or None")
    if (
        len(p) > 1
        or (p.text or "").strip()
        or any(n.tag != "{" + W + "}pPr" or (n.tail or "").strip() for n in p)
    ):
        raise LocationError("Target must be an empty paragraph without runs or markers")
    return p


def _needs_picture_type(document):
    defs = [t for t in document.iter("{" + V + "}shapetype") if t.get("id") == "_x0000_t75"]
    for t in defs:
        if (
            t.get("coordsize") != "21600,21600"
            or t.get("path") != "m@4@5l@4@11@9@11@9@5xe"
            or t.get("{" + OFFICE + "}spt", "75") != "75"
            or any(a.tag == "{" + MC + "}AlternateContent" for a in t.iterancestors())
        ):
            raise DocumentError("Incompatible or conditional VML picture shape definition")
    return not defs


def _write(source, drawing, output, target, width, height, font_dir, font_map):
    dest = output_path(output)
    limits = bounds(width, height)
    package = Package(source)
    package.writable()
    before = drawings(package, previews="required")
    p = _paragraph(package.body, target)
    define_picture = _needs_picture_type(package.document)
    with input_context(drawing):
        data = read_drawing(drawing)
        write_storage = select_writer()
        png, meta = preview(data, font_dir, font_map=font_map)
        if "review-subpixel-dimension" in meta["alerts"]:
            warnings.warn(
                "Some dimension labels measure less than one pixel in the preview and may "
                "disappear. Review the original DWG before sharing.",
                PreviewWarning,
                stacklevel=3,
            )
        binary = write_storage(data)
    w, h = meta["pixels"]
    a, b = fit(w, h, limits)
    ex, ey = native(w, h)
    rb = package.attach(
        "embeddings/oleObject",
        ".bin",
        "oleObject",
        "application/vnd.openxmlformats-officedocument.oleObject",
        binary,
    )
    ri = package.attach("media/image", ".png", "image", "image/png", png)
    used = {
        val
        for node in package.document.iter()
        for name, val in node.attrib.items()
        if E.QName(name).localname in ("id", "ObjectID", "ShapeID", "spid")
    }
    sid = fresh("_x0000_i", used, 1025)
    oid = fresh("_", used, 1844090001)
    run = E.SubElement(p, "{" + W + "}r")
    ob = E.SubElement(
        run,
        "{" + W + "}object",
        {"{" + W + "}dxaOrig": str(ex), "{" + W + "}dyaOrig": str(ey)},
        nsmap={"o": OFFICE, "r": R, "v": V},
    )
    if define_picture:
        picdef(ob)
    shape = E.SubElement(
        ob,
        "{" + V + "}shape",
        {
            "id": sid,
            "type": "#_x0000_t75",
            "style": f"width:{a:.2f}pt;height:{b:.2f}pt",
            "{" + OFFICE + "}ole": "",
        },
    )
    E.SubElement(shape, "{" + V + "}imagedata", {"{" + R + "}id": ri, "{" + OFFICE + "}title": ""})
    E.SubElement(
        ob,
        "{" + OFFICE + "}OLEObject",
        {
            "Type": "Embed",
            "ProgID": "AutoCAD.Drawing",
            "ShapeID": sid,
            "DrawAspect": "Content",
            "ObjectID": oid,
            "{" + R + "}id": rb,
        },
    )
    result = package.encode(added=True)
    after = drawings(Package(result), previews="required")
    added = [obj for obj in after if obj.object_id == oid]
    if len(added) != 1 or added[0].data != data or added[0].preview != png:
        raise DocumentError("New object failed verification")

    previous = [q for q in after if q.object_id != oid]
    if before != [replace(q, index=i) for i, q in enumerate(previous)]:
        raise DocumentError("Insertion changed another drawing")
    publish(dest, result)
    notices = (*meta["alerts"], *meta["font_changes"])
    return InsertResult(dest, oid, a, b, notices, tuple(meta["font_used"]))


def create_docx(
    drawing: File,
    output: File,
    *,
    max_width_pt: float = 420,
    max_height_pt: float = 580,
    font_dir: File | None = None,
    font_map: Mapping[str, File] | None = None,
) -> InsertResult:
    """Create an A4 document from one local DWG. No template is needed."""
    return _write(blank(), drawing, output, None, max_width_pt, max_height_pt, font_dir, font_map)


def insert_dwg(
    document: File,
    drawing: File,
    output: File,
    *,
    target: Paragraph | TableCell | None = None,
    max_width_pt: float = 420,
    max_height_pt: float = 580,
    font_dir: File | None = None,
    font_map: Mapping[str, File] | None = None,
) -> InsertResult:
    """Insert at a specified empty paragraph, or append at the end of the main body."""
    with input_context(document):
        return _write(
            read_document(document),
            drawing,
            output,
            target,
            max_width_pt,
            max_height_pt,
            font_dir,
            font_map,
        )
