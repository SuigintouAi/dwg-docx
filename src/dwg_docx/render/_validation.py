"""Preview acceptance rules shared by ordinary rendering and detailed local checks."""

import hashlib
import re

import numpy as np
from PIL import Image

from ..errors import PreviewError

# Only these conditions make a generated PNG unusable. Review notices remain nonfatal.
_REJECT = (
    "touch-edge",
    "missing-glyph",
    "unresolved-dimension",
    "dimension-not-drawn",
    "open-fill",
    "sparse-output",
    "unresolved-block-extents",
    "empty-insert",
    "incomplete-splines",
)


def _inspect_image(target, meta):
    with Image.open(target) as im:
        px = np.asarray(im.convert("L"))
        iy, ix = np.where(px < 235)
        if not len(ix):
            raise PreviewError("Preview contains no visible geometry", code="blank-preview")
        left, t, r, b = map(int, (ix.min(), iy.min(), ix.max() + 1, iy.max() + 1))
        meta.update(
            pixels=list(im.size),
            ink=len(ix),
            ink_box=[left, t, r, b],
        )
        if meta["detailed"]:
            meta["wire"] = hashlib.sha256(im.tobytes()).hexdigest()
        if min(left, t, im.width - r, im.height - b) < 1:
            meta["alerts"].add("touch-edge")


def _check_glyphs(meta):
    if meta["warnings"]:
        for message in meta["warnings"]:
            missing = re.search(r"Glyph (\d+) .*missing from font", message)
            if missing:
                point = f"U+{int(missing[1]):04X}"
                raise PreviewError(
                    f"Rendered font is missing {point}. Check font_dir and installed fonts.",
                    code="missing-glyph",
                    details=(point,),
                )
        meta["alerts"].add("renderer-warning")


def _check_contents(doc, meta):
    w, h = meta["bounds"][2:]
    if meta["ink"] < 256:
        meta["alerts"].add("sparse-output")
    if "INSERT" in meta["types"]:
        hdr = doc.header_variables()
        if hdr.get("extmin") and hdr.get("extmax"):
            dx, dy = np.subtract(hdr["extmax"][:2], hdr["extmin"][:2])
            if 0 < max(dx, dy) < max(w, h) / 5 or (max(dx, dy) > max(w, h) * 5):
                meta["alerts"].add("unresolved-block-extents")
    if "INSERT" in meta["types"] and not meta["insert_count"]:
        meta["alerts"].add("empty-insert")
    if meta["types"]["SPLINE"] + meta["expanded"]["SPLINE"] != meta["spline_count"]:
        meta["alerts"].add("incomplete-splines")


def validate(target, doc, meta, db) -> None:
    _inspect_image(target, meta)
    _check_glyphs(meta)
    _check_contents(doc, meta)
    meta["reject"] = any(v.startswith(_REJECT) for v in meta["alerts"])
    meta["font_changes"] = sorted(db.subs)
    meta["font_used"] = sorted(db.used)
    if db.subs:
        meta["alerts"].add("font-substitution")
    meta["alerts"].update("font-unreadable:" + name for name in db.unreadable_custom)
    meta["alerts"] = sorted(meta["alerts"])
