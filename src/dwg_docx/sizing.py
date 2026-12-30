"""Scale from the actual returned preview. No editing of DWG or presentation bytes."""

import math
import re
import struct
from dataclasses import replace

from ._limits import read_document
from ._template import W
from .errors import DocumentError, LocationError, input_context
from .extract import drawings, entries
from .models import File, FitResult
from .package import Package, output_path, publish


def bounds(width, height):
    if not all(
        isinstance(n, (int, float))
        and not isinstance(n, bool)
        and math.isfinite(n)
        and 0 < n <= 1584
        for n in (width, height)
    ):
        raise ValueError("Dimensions in points must be positive and at most 1584")
    return width, height


def fit(w, h, limits):
    # VML is written in hundredths of a point. Quantize the box *before*
    # scaling so both axes still use the same factor.
    def bounded(limit):
        rounded = round(limit, 2)
        return rounded if rounded <= limit else round(rounded - 0.01, 2)

    factor = min(bounded(limits[0]) / w, bounded(limits[1]) / h)
    dims = round(w * factor, 2), round(h * factor, 2)
    if min(dims) <= 0:
        raise ValueError("Display size rounds to zero")
    return dims


def _fit_existing(w, h, current, limits):
    # The shorter axis may have rounded down on a previous fit. Either axis
    # could have been the exact constraint. Never relax either new limit.
    a, b = current
    if (
        a <= limits[0]
        and b <= limits[1]
        and current == (round(a, 2), round(b, 2))
        and (round(h * (a / w), 2) == b or round(w * (b / h), 2) == a)
    ):
        return current
    return fit(w, h, (min(limits[0], a), min(limits[1], b)))


def native(w, h):
    if not 1 <= w / h <= 2:
        raise DocumentError("Unexpected preview aspect ratio")
    return (31680, round(31680 * h / w))


def _preview_extent(ob, data: bytes) -> tuple[int, int]:
    """Prefer the current image dimensions, falling back to Word's stored extent."""
    if data.startswith(b"\xd7\xcd\xc6\x9a") and len(data) >= 22:
        left, top, right, bottom = struct.unpack_from("<hhhh", data, 6)
        w, h = abs(right - left), abs(bottom - top)
    elif data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        w, h = struct.unpack_from(">II", data, 16)
    else:
        try:
            w, h = (int(ob.get("{" + W + "}" + key, "0")) for key in ("dxaOrig", "dyaOrig"))
        except ValueError as e:
            raise DocumentError("Invalid original extent") from e
    if min(w, h) <= 0:
        raise DocumentError("No usable preview aspect ratio")
    return w, h


def _resize(ob, shape, item, limits):
    if shape is None or not item.width_pt or not item.height_pt:
        raise DocumentError("Expected exactly one positive width and height in points")
    w, h = _preview_extent(ob, item.preview or b"")
    current = item.width_pt, item.height_pt
    dims = _fit_existing(w, h, current, limits)
    if dims == current:
        return item
    style = shape.get("style")
    for axis, value in zip(("width", "height"), dims, strict=True):
        pattern = r"((?:^|;)\s*" + axis + r"\s*:\s*)\d+(?:\.\d+)?pt(?=\s*(?:;|$))"
        style, n = re.subn(pattern, lambda m: m[1] + f"{value:.2f}pt", style, flags=re.I)
        if n != 1:
            raise DocumentError("Ambiguous dimensions")
    shape.set("style", style)
    return replace(item, width_pt=dims[0], height_pt=dims[1])


def fit_drawings(
    document: File,
    output: File,
    *,
    max_width_pt: float = 420,
    max_height_pt: float = 580,
    index: int | None = None,
) -> FitResult:
    """Shrink to a bounding box, respecting the returned WMF. Use index to target one object."""
    limits = bounds(max_width_pt, max_height_pt)
    dest = output_path(output)
    with input_context(document):
        src = read_document(document)
        pkg = Package(src)
        pkg.writable()
        items = drawings(pkg, previews="required")
        if index is not None and (type(index) is not int or not 0 <= index < len(items)):
            raise LocationError("Drawing index out of range")
        changed = []
        for i, (ob, _, shape) in enumerate(entries(pkg)):
            if index is not None and i != index:
                continue
            with input_context(index=i):
                resized = _resize(ob, shape, items[i], limits)
            if resized != items[i]:
                items[i] = resized
                changed.append(i)
        result = pkg.encode() if changed else src
        restored = drawings(Package(result), previews="required")
        if restored != items:
            raise DocumentError("Resize verification failed")
    publish(dest, result)
    return FitResult(dest, tuple(changed))
