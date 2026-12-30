"""Check actual dimension outlines at the final scale without moving or rescaling the drawing."""

import hashlib
import math
from dataclasses import dataclass

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw, ImageFont

from ..errors import PreviewError

SMALL_PX = 6
MAX_REVIEW = 64


@dataclass(frozen=True, slots=True)
class Label:
    handle: int | None
    artist: PathPatch
    angle: float
    nominal: float | None


def _mask(path, transform, width, height):
    renderer = RendererAgg(width, height, 72)
    gc = renderer.new_gc()
    gc.set_linewidth(0)
    renderer.draw_path(gc, path, transform, (0, 0, 0, 1))
    return np.asarray(renderer.buffer_rgba())[:, :, 3].copy()


def _unchanged_without(canvas, labels):
    """One additional draw at most. Compare the entire group against the saved PNG raster."""
    before = hashlib.sha256(canvas.buffer_rgba()).digest()
    try:
        for label in labels:
            label.artist.set_visible(False)
        canvas.draw()
        return hashlib.sha256(canvas.buffer_rgba()).digest() == before
    finally:
        for label in labels:
            label.artist.set_visible(True)


def measure(label, transform):
    """Measure across the text baseline, including vertical and slanted dimensions."""
    scale = math.hypot(*transform.get_matrix()[:2, 0])
    local = Affine2D().rotate_deg(-label.angle).transform_path(label.artist.get_path())
    bounds = local.get_extents()
    height, width = bounds.height * scale, bounds.width * scale
    if not np.isfinite([height, width]).all() or min(height, width) <= 0:
        return {"dimension-not-drawn"}, 0.0
    flags = set()
    if height < SMALL_PX or (label.nominal and label.nominal * scale < SMALL_PX):
        flags.add("review-small-dimension")
    if min(height, width) < 1:
        flags.update(("review-small-dimension", "review-subpixel-dimension"))
    return flags, float(height)


def inspect_labels(meta, transform, canvas, review=None):
    """Keep paths inside the worker. Regular runs return only distinct warning codes."""
    tiny = []
    labels = meta.pop("label_paths")
    for label in labels:
        flags, height = measure(label, transform)
        if not flags:
            continue
        meta["alerts"].update(flags)
        if "review-subpixel-dimension" in flags:
            tiny.append(label)
        if meta["detailed"]:
            meta.setdefault("dimension_checks", []).append(
                dict(handle=label.handle, height_px=height, flags=sorted(flags))
            )
        if review is not None and "dimension-not-drawn" not in flags:
            if len(review) >= MAX_REVIEW:
                raise PreviewError(
                    "More than 64 labels need review.", code="dimension-review-limit"
                )
            review.append((label, height))
    if tiny and _unchanged_without(canvas, tiny):
        meta["alerts"].add("review-no-ink-dimension")


def review_sheet(labels, target):
    """Optional separate proof of the actual glyph paths, never a replacement preview."""
    cols = min(2, len(labels))
    sheet = Image.new("RGB", (480 * cols, 52 + 208 * math.ceil(len(labels) / cols)), "white")
    pen = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    pen.text((16, 16), "Dimension review   /   Enlarged outlines, not to scale", "#163844", font)
    for i, (label, height) in enumerate(labels):
        x, y = 480 * (i % cols), 52 + 208 * (i // cols)
        box = label.artist.get_path().get_extents()
        factor = min(436 / box.width, 140 / box.height)
        center = (box.x0 + box.width / 2, box.y0 + box.height / 2)
        fit = Affine2D().translate(-center[0], -center[1]).scale(factor).translate(224, 76)
        mask = Image.fromarray(_mask(label.artist.get_path(), fit, 448, 152))
        if mask.getbbox() is None:
            raise PreviewError("Cannot draw a review outline.", code="dimension-review-empty")
        sheet.paste((0, 0, 0), (x + 16, y + 40, x + 464, y + 192), mask)
        handle = f"{label.handle:X}" if label.handle is not None else "unknown"
        pen.line((x + 16, y, x + 464, y), "#b5c8cc")
        pen.text((x + 16, y + 10), f"Handle {handle}    /    {height:.3g} px", "#285866", font)
    sheet.save(target, format="PNG")
