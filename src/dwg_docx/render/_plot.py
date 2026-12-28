"""Planar fills and linework. Resolve dash lengths only after final canvas scaling."""

import collections
import math

import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path

from ._adapter import ink, paint
from ._model import Model
from .curves import Unsupported, dash_style, place, spline
from .pattern import hatch_segments

LW = 0.34
DPI = 300


def ellipse(ax, a, meta):
    center = np.array(a["center"])
    u = np.array(a["major_axis"])
    normal = np.array(a["extrusion"])
    v = np.cross(normal / np.linalg.norm(normal), u) * a["axis_ratio"]
    s, t = a["start_angle"], a["end_angle"]
    if t < s:
        t += math.tau
    theta = np.linspace(s, t, 129)
    points = center + np.outer(np.cos(theta), u) + np.outer(np.sin(theta), v)
    if "_matrix" in a:
        points = place(a["_matrix"], points)
    (artist,) = ax.plot(points[:, 0], points[:, 1], linewidth=LW, color=ink(ax, a))
    if "ellipses" in meta:
        meta["ellipses"].append(artist.get_xydata()[[0, -1]].tolist())


def _pattern(ax, a, meta):
    meta["alerts"].add("pattern-fill")
    if not np.allclose(a.get("extrusion", [0, 0, 1]), [0, 0, 1], atol=1e-6):
        raise Unsupported("hatch-plane")
    # The decoder already applies pattern rotation and scale to each definition line.
    strokes, dots = hatch_segments(a.get("_local_paths", a["paths"]), a.get("pattern_lines"))
    if "_matrix" in a:
        strokes, dots = place(a["_matrix"], strokes), place(a["_matrix"], dots)
    color = ink(ax, a)
    if len(strokes):
        ax.add_collection(
            LineCollection(strokes, linewidths=LW, colors=[color], zorder=1.5),
            autolim=False,
        )
    if len(dots):
        ax.plot(
            *dots.T,
            linestyle="none",
            marker=".",
            markersize=LW * 2,
            markeredgewidth=0,
            color=color,
            zorder=1.5,
        )
    if not len(strokes) and not len(dots):
        meta["alerts"].add("empty-pattern")
    if meta.get("detailed", True):
        meta.setdefault("patterns", []).append([len(strokes), len(dots)])


def fill(ax, a, meta):
    if not a.get("solid_fill"):
        _pattern(ax, a, meta)
        return
    polygons = []
    for path in a["paths"]:
        points = np.array([p[:2] for p in path.get("points", [])])
        if len(points) < 3 or not path.get("closed"):
            meta["alerts"].add("open-fill")
            continue
        polygons.append(points)
    loops = []
    for i, pts in enumerate(polygons):
        depth = sum(
            Path(other).contains_point(pts[0]) for j, other in enumerate(polygons) if i != j
        )
        x, y = pts.T
        if (np.dot(x, np.roll(y, -1)) < np.dot(y, np.roll(x, -1))) != (depth % 2 == 1):
            pts = pts[::-1]
        loops.append(Path(np.vstack([pts, pts[0]]), closed=True))
    if loops:
        ax.add_patch(
            PathPatch(
                Path.make_compound_path(*loops), facecolor=ink(ax, a), edgecolor="none", linewidth=0
            )
        )
    if "fills" in meta:
        meta["fills"].append(len(loops))


def weight(d):
    # Explicit positive lineweights are in hundredths of a millimetre. Boost for screen contrast.
    w = d.get("lineweight") or -3
    return min(2.8, max(0.24, 1.65 * w * 72 / 2540)) if w > 0 else LW


def solid(ax, a, m):
    if not np.allclose(a.get("extrusion", (0, 0, 1)), [0, 0, 1], atol=1e-6):
        raise Unsupported("solid-plane")
    p = np.array(a["points"])[:, :2]
    if len(p) == 4:
        p = p[[0, 1, 3, 2]]
    if len(p) < 3 or len(p) > 4:
        raise Unsupported("solid-vertices")
    ax.fill(*p.T, facecolor=ink(ax, a), edgecolor="none", linewidth=0)
    if "solids" in m:
        m["solids"].append(p.tolist())


def _points(entity, model, meta):
    data = entity.dxf
    if entity.dxftype != "SPLINE":
        return data.get("_xy")
    xy = spline(data, model.fits.get(entity.handle))
    if "_matrix" in data:
        xy = place(data["_matrix"], xy)
    meta["spline_count"] += 1
    if "splines" in meta:
        meta["splines"].append(dict(scenario=data["scenario"], points=xy.tolist()))
    return xy


def _line_style(data, model, alerts):
    name = str(data.get("linetype") or "BYLAYER").upper()
    if name == "BYLAYER":
        name = model.layers.get(data.get("layer_handle"), "CONTINUOUS")
    dash = model.dashes.get(name)
    if not dash and name not in ("CONTINUOUS", "BYBLOCK", "BYLAYER"):
        alerts.add("unresolved-style-" + name)
    return name, dash


def _in_points(resolved):
    offset, pattern = resolved
    return offset * 72 / DPI, [v * 72 / DPI for v in pattern]


class Linework:
    """Collect one drawing's deferred artists in insertion order before sizing the axes."""

    def __init__(self, ax, model: Model, meta: dict):
        self.ax = ax
        self.model = model
        self.meta = meta
        self.base = collections.defaultdict(list)
        self.styled = []
        self.dense = meta["types"]["LINE"] + meta["expanded"]["LINE"] > 4096
        self.edges = []
        self.widths = []
        self.colors = []
        self.edge_specs = []

    def add(self, entity) -> None:
        data, kind = entity.dxf, entity.dxftype
        if kind == "HATCH":
            fill(self.ax, data, self.meta)
            self.base[LW].append(entity)
            return
        if kind in ("SOLID", "TRACE"):
            solid(self.ax, data, self.meta)
            return
        if kind == "MINSERT":
            raise Unsupported("array-block")
        width = weight(data)
        if "widths" in self.meta:
            self.meta["widths"][str(round(width, 4))] += 1
        xy = _points(entity, self.model, self.meta)
        if kind not in ("LINE", "ARC", "CIRCLE", "LWPOLYLINE", "POLYLINE_2D", "ELLIPSE", "SPLINE"):
            self.meta["alerts"].add("review-" + kind)
        name, dash = _line_style(data, self.model, self.meta["alerts"])
        if self.dense and kind == "LINE":
            if xy is None:
                xy = np.asarray([data["start"][:2], data["end"][:2]], float)
            self.edges.append(xy)
            self.widths.append(width)
            self.colors.append(ink(self.ax, data))
            self.edge_specs.append(
                (dash, self.model.linetype_scale * (data.get("linetype_scale") or 1.0))
            )
            return
        self._plot(entity, xy, width, name, dash)

    def _plot(self, entity, xy, width, name, dash):
        ax, meta = self.ax, self.meta
        data, kind = entity.dxf, entity.dxftype
        blue = data.get("resolved_color_index") == 5 and data.get("resolved_true_color") is None
        if not dash and kind != "ELLIPSE" and xy is None and not blue:
            self.base[width].append(entity)
            return
        n = len(ax.lines)
        if xy is not None:
            ax.plot(xy[:, 0], xy[:, 1], lw=width, color=ink(ax, data))
        elif kind == "ELLIPSE":
            ellipse(ax, data, meta)
        else:
            paint(ax, [entity], width)
        if blue:
            meta["blue"] += 1
            for obj in ax.lines[n:]:
                obj.set_color("#0000ff")
        if dash:
            if n == len(ax.lines):
                meta["alerts"].add("missing-style-" + name)
            for obj in ax.lines[n:]:
                factor = self.model.linetype_scale * (data.get("linetype_scale") or 1.0)
                self.styled.append((obj, name, dash, factor, kind))

    def finish_geometry(self) -> None:
        if self.edges:
            self.ax.update_datalim(np.asarray(self.edges).reshape(-1, 2))
        for width, entities in self.base.items():
            paint(self.ax, entities, width)

    def _plot_batch(self, unit):
        # One segment per source line. LineCollection cycles shorter lists of styles.
        styles = []
        counts = collections.Counter()
        for xy, (dash, factor) in zip(self.edges, self.edge_specs, strict=True):
            resolved = (
                dash_style(xy, dash, unit, factor, "LINE", self.meta["alerts"]) if dash else None
            )
            if resolved:
                styles.append(_in_points(resolved))
                counts["dashed"] += 1
            else:
                styles.append("solid")
                counts["solid"] += 1
        self.meta["batched_lines"] = counts
        self.ax.add_collection(
            LineCollection(
                self.edges,
                colors=self.colors,
                linewidths=self.widths,
                linestyles=styles,
                capstyle="butt" if counts["dashed"] else "projecting",
            ),
            autolim=False,
        )

    def apply_styles(self, unit: float) -> None:
        if self.edges:
            self._plot_batch(unit)
        for obj, name, dash, factor, kind in self.styled:
            resolved = dash_style(obj.get_xydata(), dash, unit, factor, kind, self.meta["alerts"])
            if resolved is None:
                continue
            obj.set_linestyle(_in_points(resolved))
            obj.set_dash_capstyle("butt")
            if "styles" in self.meta:
                self.meta["styles"].append(
                    dict(
                        name=name,
                        kind=kind,
                        px=resolved[1],
                        data=obj.get_xydata()[[0, -1]].tolist(),
                        dashed=obj.is_dashed(),
                    )
                )
