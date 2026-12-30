"""Fonts, visible text, leaders and dimension glyphs for the isolated renderer."""

import collections
import functools
import json
import math
import os
import re
from pathlib import Path as FilePath

import numpy as np
from matplotlib import font_manager as fm
from matplotlib import rc_context, rcParams
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D

from . import _adapter
from ._adapter import ink
from ._plot import LW, solid
from ._visibility import Label
from .curves import Unsupported, expand, sample_arc
from .dimensions import centered_gap, stored_label, usable_raw_label
from .fonts import Candidates

if os.environ.get("DWG_DOCX_CHILD") != "1":
    raise ImportError("Use the isolated preview API")

mapping = FilePath("font-map.json")
db = Candidates(
    custom=os.environ.get("DWG_DOCX_FONTS") or None,
    overrides=json.loads(mapping.read_text("utf8")) if mapping.is_file() else None,
)
os.environ.pop("MPL_IGNORE_SYSTEM_FONTS", None)
for file in db.files[:6]:
    if file is not None:
        fm.fontManager.addfont(str(file))
if db.faces[2] is None:
    rcParams["font.family"] = "DejaVu Sans"
props = db.props
glyph = db.index


@functools.lru_cache(maxsize=4096)
def linepath(t, choice):
    # Separate runs use verified font files, so a missing SimSun glyph cannot silently become tofu.
    runs = []
    for c in t:
        j = glyph(c, choice)
        if runs and j == runs[-1][0]:
            runs[-1][1] += c
        else:
            runs.append([j, c])
    x = 0.0
    paths0 = []
    for j, s in runs:
        if s.strip():
            paths0.append(TextPath((x, 0), s, prop=props[j], size=1, usetex=False))
        x += advance(s, j)
    return Path.make_compound_path(*paths0) if paths0 else None


@functools.lru_cache(maxsize=4096)
def advance(t, j):
    from matplotlib.textpath import TextToPath

    return (
        TextToPath().get_text_width_height_descent(t, props[j], ismath=False)[0]
        / props[j].get_size_in_points()
    )


def _review_style(q, name, meta):
    if name.casefold().endswith(".shx"):
        meta["alerts"].add("review-shx")
    if q.get("style_handle") in meta.get("bigfonts", {}):
        meta["alerts"].add("review-bigfont")


def _text_font(q, text, meta):
    font = q.get("_font", "")
    latin = False
    raw = q.get("raw_text", "") or ""
    if not re.search(r"\\[fF]", raw):
        if font in ("microsoft yahei.ttf", "msyh.ttc"):
            latin = "yahei"
        elif font == "arial.ttf":
            latin = True
    else:
        font = _inline_font(raw, font, meta)
    choice = db.select(font, latin)
    if choice.index is None and choice.name not in (
        "simsun",
        "宋体",
        "arial.ttf",
        "simsun.ttf",
        "microsoft yahei.ttf",
        "msyh.ttc",
    ):
        meta["alerts"].add("unknown-font")
    _review_style(q, font, meta)
    if latin is True and re.search("[A-Za-z0-9]", text):
        meta["latin_labels"] += 1
    for c in text:
        if c.isspace():
            continue
        j = glyph(c, choice)
        if j and "fallback" in meta:
            meta["fallback"][c + " " + db.names[j]] += 1
    return choice


def _inline_font(raw, default, meta):
    """Only a single leading directive can safely apply to a whole label."""
    names = re.findall(r"\\[fF]([^;|]+)(?:\|[^;]*)?;", raw)
    if (
        len(names) == 1
        and raw.lstrip("{ ").startswith(("\\f", "\\F"))
        and "}" not in raw.rstrip("} ")
    ):
        return names[0]
    meta["alerts"].add("review-font-runs")
    return default


def _text_scale(q, kind, latin, text, height, meta):
    tracking = re.search(r"\\T([.0-9]+);", q.get("raw_text", "") or "")
    stretch = float(tracking[1]) if tracking else 1.0
    if not 0.5 <= stretch <= 2:
        stretch = 1.0
    size = height * (1.39 if latin and text.isascii() else 1.25 if kind == "MTEXT" else 1.4)
    sx = size * stretch
    # Width is local to the glyphs, before rotation and any INSERT transform.
    if kind in ("ATTRIB", "TEXT"):
        sx *= q.get("width", 1.0)
        if q.get("text_generation_flag") or q.get("oblique"):
            meta["alerts"].add("review-text-style")

    return size, sx, stretch


def _wrap_lines(text, height, choice, size, stretch, limit) -> list[str]:
    def width(s):
        # Wrap on typographic advances at nominal CAD cap height, before drawing visible outlines.
        nominal = height / linepath("H", choice).get_extents().height
        if "\n" not in text and re.search(r"[\u4e00-\u9fff]", text):
            nominal = height * 1.39 if choice.latin is True else size
        return sum(advance(c, glyph(c, choice)) for c in s) * nominal * stretch

    pieces = []
    for line in text.splitlines():
        line = line.rstrip()
        if limit <= 0 or width(line) <= limit:
            pieces.append(line)
            continue
        parts = re.findall(r"\d+(?:\.\d+)?|[A-Za-z_]+|.", line)
        pending = ""
        for part in parts:
            if pending and width(pending + part) > limit:
                pieces.append(pending)
                pending = ""
            pending += part
        pieces.append(pending)
    return pieces


def _outlines(pieces, choice, sx, size, limit, att, meta):
    shift = []
    for i, s in enumerate(pieces):
        path = linepath(s, choice)
        if path is None:
            continue
        b = path.get_extents()
        if limit > 0 and b.width * sx > limit * 1.02:
            meta["alerts"].add("text-too-wide")
        anch = 0 if not att else [b.x0, (b.x0 + b.x1) / 2, b.x1][(att - 1) % 3]
        shift.append(
            Affine2D()
            .translate(-anch, 0)
            .scale(sx, size)
            .translate(0, -i * size * 1.19)
            .transform_path(path)
        )
    if not shift:
        return
    return Path.make_compound_path(*shift)


def render_text(ax, q, meta, kind):
    text = str(q.get("text", "")).replace("\\P", "\n")
    if not text.strip():
        return
    choice = _text_font(q, text, meta)
    height = q.get("char_height") or q.get("height") or 1.0
    rotation = float(q.get("rotation", 0))
    att = q.get("attachment_point", 0)
    limit = float(q.get("rect_width") or 0)
    size, sx, stretch = _text_scale(q, kind, choice.latin, text, height, meta)
    pieces = _wrap_lines(text, height, choice, size, stretch, limit)
    p = _outlines(pieces, choice, sx, size, limit, att, meta)
    if p is None:
        return
    b = p.get_extents()
    ay = 0 if not att else [b.y1, (b.y1 + b.y0) / 2, b.y0][(att - 1) // 3]
    out = (
        Affine2D()
        .translate(0, -ay)
        .rotate_deg(rotation)
        .translate(*q["insert"][:2])
        .transform_path(p)
    )
    if "_matrix" in q:
        out = Affine2D(q["_matrix"]).transform_path(out)
    color = q.get("_color") or ink(ax, q)
    ax.add_patch(PathPatch(out, facecolor=color, edgecolor="none", linewidth=0, zorder=3))
    if "texts" in meta:
        meta["texts"].append(
            dict(text=text, lines=pieces, box=out.get_extents().extents.tolist(), angle=rotation)
        )


def multileader(ax, d, meta, styles, names):
    """Draw planar MText and the leader branches independently (a note may have no line)."""

    meta["alerts"].add("review-MULTILEADER")
    ctx = d.get("context") or {}
    text = ctx.get("text")
    if not text or d.get("content_type") != 2:
        raise Unsupported("multileader-content")
    if not np.allclose(text.get("normal", (0, 0, 1)), (0, 0, 1), atol=1e-6):
        raise Unsupported("multileader-plane")
    raw = text.get("text") or ""
    att = text.get("attachment", 1)
    if att not in range(1, 10) or not text.get("location") or not ctx.get("text_height"):
        raise Unsupported("multileader-placement")
    note = dict(
        text=_adapter.plain_text(raw),
        raw_text=raw,
        insert=text["location"],
        attachment_point=att,
        rotation=math.degrees(text.get("rotation", 0)),
        rect_width=text.get("width"),
        char_height=ctx["text_height"],
        style_handle=text.get("style_handle") or d.get("text_style_handle"),
        _font=styles.get(text.get("style_handle") or d.get("text_style_handle"), ""),
        _color=ink(ax, d, text.get("color")),
    )
    render_text(ax, note, meta, "MTEXT")
    if d.get("leader_line_type"):
        _leader_branches(ax, d, ctx, names)


def _leader_branches(ax, d, ctx, names):
    color = ink(ax, d, d.get("leader_color"))
    size = ctx.get("arrow_size") or d.get("arrow_size") or 0
    arrow = names.get(d.get("arrow_handle"), "").upper()
    for branch in ctx.get("leaders", ()):
        tail = []
        if branch.get("has_last_point"):
            last = np.array(branch["last_point"][:2])
            tail.append(last)
            if d.get("dogleg_enabled") and branch.get("has_dogleg"):
                vector = np.array(branch["dogleg_vector"][:2])
                tail.append(last + branch["dogleg_length"] * vector)
        for line in branch.get("lines", ()):
            points = [p[:2] for p in line["points"]] + tail
            if len(points) < 2:
                continue
            xy = np.asarray(points)
            ax.plot(*xy.T, color=color, lw=LW)
            _arrowhead(ax, xy, size, color, arrow, d.get("arrow_handle"))


def _arrowhead(ax, xy, size, color, arrow, handle):
    tip = xy[0]
    delta = xy[1] - tip
    length = np.linalg.norm(delta)
    if size <= 0 or length == 0:
        return
    if arrow == "_DOT":
        ax.add_patch(Circle(tip, size / 2, color=color, linewidth=0))
    elif not handle or arrow == "_CLOSEDFILLED":
        u = delta * (min(size, length) / length)
        v = np.array([-u[1], u[0]]) / 6
        ax.fill(*np.array([tip, tip + u + v, tip + u - v]).T, color=color, linewidth=0)


def _stacked_label(ax, label, row):
    """Lay out both tolerance values around their shared anchor in local text space."""
    cap = TextPath((0, 0), "H", size=1, usetex=False).get_extents().height
    height = row["char_height"]
    paths = []

    def glyphs(value, size):
        path = TextPath((0, 0), value, size=size / cap, usetex=False)
        b = path.get_extents()
        return Affine2D().translate(-b.x0, -b.y0).transform_path(path), b.width

    x = 0
    if label.prefix.strip():
        prefix, width = glyphs(label.prefix, height)
        paths.append(prefix)
        x = width + height * 0.12
    size = label.height
    if label.lower and label.separator in ("/", "#"):
        size *= 0.65
    top, width = glyphs(label.upper, size)
    if label.lower:
        bottom, other = glyphs(label.lower, size)
        span = max(width, other)
        center = height * label.alignment / 2 + (1 - label.alignment) * size * 1.15
        paths.append(Affine2D().translate(x, center + size * 0.15).transform_path(top))
        paths.append(Affine2D().translate(x, center - size * 1.15).transform_path(bottom))
        if label.separator in ("#", "/"):
            bar = Path.unit_rectangle()
            paths.append(
                Affine2D().scale(span, size * 0.06).translate(x, center).transform_path(bar)
            )
    else:
        span = width
        dy = (height - size) * label.alignment / 2
        paths.append(Affine2D().translate(x, dy).transform_path(top))
    if label.suffix.strip():
        suffix, _ = glyphs(label.suffix, height)
        paths.append(Affine2D().translate(x + span + height * 0.12, 0).transform_path(suffix))
    path = Path.make_compound_path(*paths)
    bounds = path.get_extents()
    i = row["attachment_point"] - 1
    x = bounds.x0 + (i % 3) * bounds.width / 2
    y = bounds.y1 - (i // 3) * bounds.height / 2
    transform = Affine2D().translate(-x, -y).rotate_deg(row["text_rotation"])
    transform.translate(*row["text_midpoint"][:2])
    ax.add_patch(PathPatch(transform.transform_path(path), facecolor="black", edgecolor="none"))


def _dimension_insert(ax, e, defs, meta):
    local_meta = dict(alerts=set())
    for child in expand(e, defs, local_meta):
        data = child.dxf
        if "_xy" in data:
            ax.plot(*data["_xy"].T, lw=LW, color="black")
        elif child.dxftype in ("SOLID", "TRACE"):
            solid(ax, data, meta)
        else:
            raise Unsupported("dimension-arrow-geometry")
    if local_meta["alerts"]:
        meta["alerts"].add("review-dimension-arrow")


def _fit_dimension_label(patch, row, group):
    gap = centered_gap(row, ((e.dxf["start"], e.dxf["end"]) for e in group if e.dxftype == "LINE"))
    if not gap:
        return 1.0
    x, y = row["text_midpoint"][:2]
    local = Affine2D().translate(-x, -y).rotate_deg(-row["text_rotation"])
    path = local.transform_path(patch.get_path())
    bounds = path.get_extents()
    width = 2 * max(abs(bounds.x0), abs(bounds.x1))
    if width <= gap:
        return 1.0
    # Fit the substituted glyphs inside the stored break. Keep the original height and anchor.
    scale = 0.94 * gap / width
    patch.set_path((Affine2D().scale(scale, 1) + local.inverted()).transform_path(path))
    return scale


def _dimension_record(q, cache, meta):
    row = dict(q)
    flag = "raw"
    label = None
    # Unowned model-space MTEXT is indexed under None, never a dimension's label.
    handle = row.get("anonymous_block_handle")
    candidates = cache.get(handle, ()) if handle is not None else ()
    match = stored_label(q, candidates)
    if match:
        label, fields = match
        row.update(fields)
        flag = "anonymous-mtext"
    if flag == "raw":
        meta["alerts"].add("dimension-needs-review")
        if not usable_raw_label(row.get("text"), candidates):
            row["text"] = "?"
            meta["alerts"].add("unresolved-dimension")
    if row.get("dimtype") == "ALIGNED":
        u, v = row["defpoint2"], row["defpoint3"]
        row["angle"] = math.degrees(math.atan2(v[1] - u[1], v[0] - u[0]))
    return row, label, flag


def _dimension_face(group, meta):
    for e in group:
        if e.dxftype == "MTEXT":
            face = e.dxf.get("_font", "")
            _review_style(e.dxf, face, meta)
            return face
    return ""


def _native_dimension(ax, group, row, defs, meta, label):
    arrowheads = []
    for e in group:
        if e.dxftype == "ARC":
            if e.dxf.get("extrusion", (0, 0, 1))[2] < 0.9999:
                raise Unsupported("dimension-arc-plane")
            ax.plot(*sample_arc(e.dxf, "ARC").T, lw=LW, color="black")
        elif e.dxftype == "INSERT":
            _dimension_insert(ax, e, defs, meta)
        elif e.dxftype == "SOLID":
            solid(ax, e.dxf, meta)
            arrowheads.append(list(e.dxf["points"][2][:2]))
        elif e.dxftype == "LINE":
            p1, p2 = e.dxf["start"], e.dxf["end"]
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], lw=LW, color="black")
    if "arrows" in meta:
        meta["arrows"].append(arrowheads)
        if row.get("dimtype") == "ALIGNED":
            meta.setdefault("aligned", []).append(arrowheads)
    face = _dimension_face(group, meta)
    pref = 0 if face == "simsun.ttf" else 4 if re.search("[a-z]", row["text"], re.I) else 2
    # The solid arrowheads are also patches; count only the actual dimension label.
    n = len(ax.patches)
    with rc_context({"font.family": db.dimension(row["text"], pref, face)}):
        if label.upper:
            _stacked_label(ax, label, row)
            meta["alerts"].add("review-dimension-stack")
        else:
            _adapter.draw_label(ax, row)
    return n


def draw_dim(ax, q, cache, meta, parts, defs):
    row, label, flag = _dimension_record(q, cache, meta)
    n = len(ax.patches)
    group = parts.get(row.get("anonymous_block_handle"), [])
    shapes = collections.Counter(e.dxftype for e in group)
    native = (
        flag == "anonymous-mtext"
        and (shapes["LINE"] or shapes["ARC"])
        and shapes["MTEXT"] == 1
        and set(shapes) <= {"LINE", "POINT", "SOLID", "MTEXT", "ARC", "INSERT"}
    )
    if native:
        n = _native_dimension(ax, group, row, defs, meta, label)
    else:
        if label is not None and label.upper:
            raise Unsupported("dimension-stack-geometry")
        meta["alerts"].add("dimension-symbols")
        face = _dimension_face(group, meta)
        with rc_context({"font.family": db.dimension(row.get("text") or "?", 2, face)}):
            _adapter.draw_dimension(ax, row, LW * 0.65)
    width_scale = 1.0
    if len(ax.patches) == n:
        meta["alerts"].add("dimension-not-drawn")
    elif native:
        width_scale = _fit_dimension_label(ax.patches[-1], row, group)
        if width_scale < 1:
            meta["alerts"].add("review-dimension-width")
    if len(ax.patches) > n and "label_paths" in meta:
        angle = row.get("text_rotation")
        if angle is None:
            angle = row.get("angle") or 0
        meta["label_paths"].append(
            Label(q.get("_handle"), ax.patches[-1], angle, row.get("char_height"))
        )
    if "dimensions" not in meta:
        return
    meta["dimensions"].append(
        dict(
            source=q.get("text"),
            width_scale=width_scale,
            label_height=row["char_height"] if native else None,
            label_bounds=ax.patches[-1].get_path().get_extents().extents.tolist()
            if native and len(ax.patches) > n
            else None,
            effective=row.get("text"),
            angle=row.get("text_rotation"),
            mode=flag,
            block=row.get("anonymous_block_handle"),
            pos=row.get("text_midpoint"),
            drawn=len(ax.patches) > n,
        )
    )
