"""Isolated offline DWG preview adapter. No lookup by filename, no references, no Office/AutoCAD."""

import collections
import hashlib
import math
import os
import time
import warnings
from pathlib import Path

# Private rendering subprocess. Enumerate only packaged fonts and the selected files.
if os.environ.get("DWG_DOCX_CHILD") != "1":
    raise ImportError("Use the isolated preview API")
os.environ["MPL_IGNORE_SYSTEM_FONTS"] = "1"
os.environ["MPLCONFIGDIR"] = str(Path(os.environ["MPLCONFIGDIR"]) / "isolated")
import numpy as np
from matplotlib import rcParams
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from ..errors import PreviewError
from ._model import Model, read_model
from ._plot import DPI, Linework
from ._validation import validate
from ._visibility import inspect_labels, review_sheet

rcParams.update(
    {
        "text.parse_math": False,
        "lines.scale_dashes": False,
        "lines.dash_capstyle": "butt",
        "path.simplify": False,
        "font.family": "SimHei",
        "axes.unicode_minus": False,
    }
)

from ._annotations import db, draw_dim, multileader, render_text


def _metadata(detailed: bool) -> dict:
    # Routine creation needs counts for acceptance, not copies of all coordinates and glyphs.
    meta = dict(
        detailed=detailed,
        alerts=set(),
        expanded=collections.Counter(),
        insert_count=0,
        spline_count=0,
        label_paths=[],
        blue=0,
        latin_labels=0,
        hidden_attributes=0,
    )
    if detailed:
        meta.update(
            fallback=collections.Counter(),
            texts=[],
            dimensions=[],
            ellipses=[],
            styles=[],
            fills=[],
            instances=[],
            block_circles=[],
            block_paths=[],
            splines=[],
            solids=[],
            arrows=[],
            widths=collections.Counter(),
        )
    return meta


def _annotation(ax, entity, model: Model, meta: dict) -> None:
    data, kind = entity.dxf, entity.dxftype
    try:
        if kind == "DIMENSION":
            record = dict(data, _handle=getattr(entity, "handle", None))
            draw_dim(ax, record, model.labels, meta, model.parts, model.definitions)
        elif kind == "MULTILEADER":
            multileader(ax, data, meta, model.textstyles, model.arrow_names)
        else:
            font = model.textstyles.get(data.get("style_handle"), "")
            render_text(ax, dict(data, _font=font), meta, kind)
    except PreviewError as exc:
        location = f"{kind} handle={getattr(entity, 'handle', None)}"
        raise PreviewError(
            f"{location}. {exc}", code=exc.code, details=(location, *exc.details)
        ) from exc


def _fit_canvas(fig, ax, meta) -> float:
    """Pad the preview without stretching the model. Return pixels per drawing unit."""
    x, y, w, h = map(float, ax.dataLim.bounds)
    if not np.isfinite([x, y, w, h]).all() or max(w, h) <= 0:
        raise PreviewError("No usable model extents", code="invalid-extents")
    meta["bounds"] = [x, y, w, h]
    unit = 3000 / (max(w, h) * 1.024)
    W, H = [max(128, min(3000, round(s * unit + 3000 * (1 - 1 / 1.024)))) for s in [w, h]]
    # Only add whitespace, never stretch or remove model extents.
    W = max(W, H)
    H = max(H, math.ceil(W / 2))
    fig.set_size_inches((W + 0.001) / DPI, (H + 0.001) / DPI)
    cx = x + w / 2
    cy = y + h / 2
    ax.set_xlim(cx - W / 2 / unit, cx + W / 2 / unit)
    ax.set_ylim(cy - H / 2 / unit, cy + H / 2 / unit)
    ax.set_aspect("equal", adjustable="box")
    return unit


def _paint(ax, model: Model, meta: dict) -> Linework:
    lines = Linework(ax, model, meta)
    for entity in model.entities:
        data, kind = entity.dxf, entity.dxftype
        if data.get("invisible") or (kind == "ATTRIB" and data.get("attribute_flags", 0) & 1):
            continue
        if kind in ("TEXT", "MTEXT", "ATTRIB", "DIMENSION", "MULTILEADER"):
            _annotation(ax, entity, model, meta)
        else:
            lines.add(entity)
    lines.finish_geometry()
    return lines


def render(src: str | Path, target: str | Path, *, detailed: bool = True, review=None) -> dict:
    """Internal entry point. The worker disables geometry traces for normal calls."""
    db.begin()
    start = time.perf_counter()
    meta = _metadata(detailed)
    model = read_model(str(src), meta)
    fig = Figure(figsize=(10, 10), dpi=DPI, facecolor="white")
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    with warnings.catch_warnings(record=True) as warns:
        warnings.simplefilter("once")
        lines = _paint(ax, model, meta)
        unit = _fit_canvas(fig, ax, meta)
        lines.apply_styles(unit)
        canvas.print_png(target)
        labels = [] if review is not None else None
        inspect_labels(meta, ax.transData.get_affine(), canvas, labels)
        if detailed:
            meta["map"] = ax.transData.get_affine().get_matrix().tolist()
        meta["warnings"] = sorted(set(str(w.message)[:160] for w in warns))
        fig.clear()
    meta["dt"] = round((time.perf_counter() - start) * 1000, 1)
    validate(target, model.doc, meta, db)
    if labels and not meta["reject"]:
        review_sheet(labels, review)
    meta["output"] = hashlib.sha256(Path(target).read_bytes()).hexdigest()
    return meta
