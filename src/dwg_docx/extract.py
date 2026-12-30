"""Read DWG Contents streams without instantiating any OLE server."""

import io
import math
import re
import struct
import warnings
from pathlib import Path
from typing import Literal

import olefile

from . import _limits
from ._template import MC, OFFICE, R, V, W
from .errors import DocumentError, PreviewWarning, StorageError, input_context
from .models import Drawing, File
from .package import Package, _CleanupWarning, output_path, publish


def entries(pkg):
    index = 0
    for ole in pkg.body.iter("{" + OFFICE + "}OLEObject"):
        if not re.fullmatch(r"AutoCAD\.Drawing(?:\.\d+)?", ole.get("ProgID", ""), re.I):
            continue
        if ole.get("Type", "").casefold() != "embed":
            continue
        ob = ole.getparent()
        with input_context(index=index):
            shape = _object_shape(ob, ole)
        yield ob, ole, shape
        index += 1


def _object_shape(ob, ole):
    # Choice and Fallback are alternatives. Counting both corrupts the public
    # index, and editing only one makes the result depend on the viewer.
    alternate = "{" + MC + "}AlternateContent"
    if (
        any(a.tag == alternate for a in ole.iterancestors())
        or ob.find(".//" + alternate) is not None
    ):
        raise DocumentError("AutoCAD objects in AlternateContent are unsupported")
    if ob.tag != "{" + W + "}object" or len(ob.findall(ole.tag)) != 1:
        raise DocumentError("Ambiguous AutoCAD object container")
    shapes = ob.findall("{" + V + "}shape")
    if len(shapes) > 1:
        raise DocumentError("Ambiguous AutoCAD object shape")
    shape = shapes[0] if shapes else None
    if shape is not None and ole.get("ShapeID") and shape.get("id") != ole.get("ShapeID"):
        raise DocumentError("AutoCAD ShapeID does not match its shape")
    return shape


def read_contents(blob, *, remaining=None):
    try:
        with olefile.OleFileIO(io.BytesIO(blob), raise_defects=olefile.DEFECT_INCORRECT) as st:
            # olefile materializes the whole stream in openstream().
            size = st.get_size("Contents")
            if size > _limits.DWG_BYTES:
                raise StorageError(
                    f"Embedded DWG exceeds {_limits.DWG_BYTES} bytes", code="dwg-too-large"
                )
            if remaining is not None and size > remaining:
                raise StorageError(
                    f"Combined DWGs exceed {_limits.TOTAL_DWG_BYTES} bytes",
                    code="dwg-total-too-large",
                )
            data = st.openstream("Contents").read()
    except StorageError:
        raise
    except Exception as e:
        raise StorageError("Unreadable AutoCAD Contents stream") from e
    if len(data) != size or not _limits.has_dwg_header(data):
        raise StorageError("Contents is not a recognized DWG stream", code="invalid-dwg")
    return data


def pt(style, axis):
    # Count declarations before checking units. A second value in inches is ambiguous too.
    fields = re.finditer(r"(?:^|;)\s*" + axis + r"\s*:\s*([^;]*)", style, re.I)
    field = next(fields, None)
    if field is None or next(fields, None) is not None:
        return None
    match = re.fullmatch(r"(\d+(?:\.\d+)?)pt\s*", field[1], re.I)
    if not match:
        return None
    value = float(match[1])
    return value if math.isfinite(value) else None


def _check_preview(data, kind):
    if not data:
        raise DocumentError("Empty preview")
    if kind == "png":
        # Check PNG structure and chunk checksums without decoding pixels.
        from PIL import Image

        if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
            raise DocumentError("Missing PNG end chunk")
        try:
            with Image.open(io.BytesIO(data), formats=("PNG",)) as image:
                image.verify()
        except (
            OSError,
            ValueError,
            SyntaxError,
            struct.error,
            Image.DecompressionBombError,
        ) as exc:
            raise DocumentError("Invalid PNG preview") from exc
    elif kind == "wmf":
        offset = 22 if data.startswith(b"\xd7\xcd\xc6\x9a") else 0
        if len(data) < offset + 18:
            raise DocumentError("Truncated WMF preview")
        file_type, words, _, total = struct.unpack_from("<HHHI", data, offset)
        if file_type not in (1, 2) or words != 9 or not 9 <= total <= (len(data) - offset) // 2:
            raise DocumentError("Invalid WMF preview header")
        if offset:
            left, top, right, bottom = struct.unpack_from("<hhhh", data, 6)
            if left == right or top == bottom:
                raise DocumentError("Invalid WMF bounds")


def _preview(pkg, shape, *, optional):
    images = shape.findall("{" + V + "}imagedata") if shape is not None else []
    if not images and optional:
        return None, None
    if len(images) != 1:
        raise DocumentError("Missing or ambiguous preview")
    target = pkg.target(images[0].get("{" + R + "}id"), "image")
    data = pkg.parts[target]
    kind = Path(target).suffix[1:].lower()
    _check_preview(data, kind)
    return data, kind


def drawings(pkg, *, previews: Literal["optional", "required", "recover"] = "optional"):
    result = []
    remaining = _limits.TOTAL_DWG_BYTES
    for index, (_, ole, shape) in enumerate(entries(pkg)):
        with input_context(index=index):
            part = pkg.target(ole.get("{" + R + "}id"), "oleObject")
            data = read_contents(pkg.parts[part], remaining=remaining)
            remaining -= len(data)
            try:
                preview, kind = _preview(pkg, shape, optional=previews == "optional")
            except DocumentError as exc:
                if previews != "recover":
                    raise
                warnings.warn(
                    f"Drawing index {index} has an unusable preview: {exc}",
                    PreviewWarning,
                    stacklevel=3,
                )
                preview = kind = None
        style = shape.get("style", "") if shape is not None else ""
        result.append(
            Drawing(
                index,
                ole.get("ProgID"),
                ole.get("ObjectID", ""),
                data,
                preview,
                kind,
                pt(style, "width"),
                pt(style, "height"),
            )
        )
    return result


def list_drawings(document: File) -> list[Drawing]:
    """Read in main-body order. Includes drawings inside tables, skips linked objects."""
    with input_context(document):
        return drawings(Package(_limits.read_document(document)))


def extract_dwgs(document: File, output_dir: File) -> list[Path]:
    """Extract verified Contents, warning on broken previews. Never overwrite files."""
    with input_context(document):
        items = drawings(Package(_limits.read_document(document)), previews="recover")
    folder = Path(output_dir)
    if not items:
        return []
    folder.mkdir(parents=True, exist_ok=True)
    paths = [(folder / f"drawing-{item.index + 1:03d}.dwg").absolute() for item in items]
    completed = []
    try:
        for index, path in enumerate(paths):
            output_path(path)
        for index, path in enumerate(paths):
            publish(path, items[index].data)
            completed.append(path)
    except _CleanupWarning as exc:
        # A warnings-as-errors policy interrupted the loop after a successful link.
        exc.completed_paths = (*completed, path)
        raise
    except OSError as exc:
        # Preserve native types such as FileExistsError and PermissionError.
        exc.completed_paths = tuple(completed)
        exc.failed_path = path
        exc.failed_index = index
        exc.add_note(f"DWG index {index} failed at {path}. Completed {len(completed)} files.")
        raise
    return completed
