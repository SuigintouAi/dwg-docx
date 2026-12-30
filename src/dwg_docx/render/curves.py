"""Planar paths in drawing coordinates; no document or preview input."""

import math
import re
from collections import defaultdict

import numpy as np


class Unsupported(ValueError):
    pass


def _clamp_ends(matrix, rhs, points, step, tangents):
    # Solve for second derivatives. An unspecified end keeps its natural row.
    start, end = tangents
    if start is not None:
        s = step[0]
        matrix[0, :2] = [2 * s, s]
        rhs[0] = 6 * ((points[1] - points[0]) / s - start)
    if end is not None:
        s = step[-1]
        matrix[-1, -2:] = [s, 2 * s]
        rhs[-1] = 6 * (end - (points[-1] - points[-2]) / s)


def cubicfit(points, n=32, method="chord", *, tangents=(None, None)):
    p = np.asarray(points, float)[:, :2]
    if not 3 <= len(p) <= 512 or not np.isfinite(p).all():
        raise Unsupported("fit-input")
    step = np.linalg.norm(np.diff(p, axis=0), axis=1)
    if np.min(step) < 1e-10:
        raise Unsupported("repeated-fit")
    if method == "uniform":
        step[:] = 1
    if method == "centripetal":
        step = step**0.5
    A = np.eye(len(p))
    rhs = np.zeros_like(p)
    for i in range(1, len(p) - 1):
        u, v = step[i - 1 : i + 1]
        A[i, i - 1 : i + 2] = [u, 2 * (u + v), v]
        rhs[i] = 6 * ((p[i + 1] - p[i]) / v - (p[i] - p[i - 1]) / u)
    _clamp_ends(A, rhs, p, step, tangents)
    M = np.linalg.solve(A, rhs)
    t = np.arange(n)[:, None] / n
    pieces = []
    for i, s in enumerate(step):
        pieces.append(
            (1 - t) * p[i]
            + t * p[i + 1]
            + s * s / 6 * (((1 - t) ** 3 - (1 - t)) * M[i] + (t**3 - t) * M[i + 1])
        )
    return np.vstack([*pieces, p[-1]])


def deboor(points, knots, degree=3, n=48):
    p = np.asarray(points, float)[:, :2]
    T = np.asarray(knots, float)
    if (
        len(T) != len(p) + degree + 1
        or len(p) <= degree
        or np.any(np.diff(T) < 0)
        or not np.isfinite(T).all()
    ):
        raise Unsupported("knot-sequence")
    slices = []
    for span in range(degree, len(p)):
        if T[span + 1] <= T[span]:
            continue
        ts = np.linspace(T[span], T[span + 1], n + 1)[:, None]
        d = [p[span - degree + j].copy() for j in range(degree + 1)]
        for r in range(1, degree + 1):
            for j in range(degree, r - 1, -1):
                i = span - degree + j
                den = T[i + degree + 1 - r] - T[i]
                if den <= 0:
                    raise Unsupported("knot-multiplicity")
                a = (ts - T[i]) / den
                d[j] = (1 - a) * d[j - 1] + a * d[j]
        slices.append(d[degree] if not slices else d[degree][1:])
    if not slices:
        raise Unsupported("empty-knot-range")
    return np.vstack(slices)


def two_point_fit(a, record):
    """Uniform cubic with two fit points and both stored derivatives on [0, 1]."""
    if not record or record.get("knot_parameter") != 2:
        raise Unsupported("fit-input")
    tangents = [record.get("start_tangent"), record.get("end_tangent")]
    if any(t is None for t in tangents):
        raise Unsupported("fit-input")
    pts = np.asarray(a["fit_points"], float)
    vec = np.asarray(tangents, float)
    if (
        not np.array_equal(pts, record.get("fit_points"))
        or not np.isfinite([pts, vec]).all()
        or np.any(np.linalg.norm(vec[:, :2], axis=1) < 1e-10)
        or np.ptp(pts[:, 2]) > 1e-8
        or np.any(np.abs(vec[:, 2]) > 1e-8)
    ):
        raise Unsupported("fit-input")
    p, q = pts[:, :2]
    u, v = vec[:, :2]
    t = np.linspace(0, 1, 193)[:, None]
    return p + t * (1 - t) ** 2 * u + (3 - 2 * t) * t**2 * (q - p) - (1 - t) * t**2 * v


def _direction(value):
    if value is None:
        return None
    try:
        vector = np.asarray(value, float)
    except (TypeError, ValueError) as exc:
        raise Unsupported("fit-tangent") from exc
    if vector.shape != (3,) or not np.isfinite(vector).all() or abs(vector[2]) > 1e-8:
        raise Unsupported("fit-tangent")
    length = math.hypot(*vector[:2])
    if length == 0:
        return None
    if not math.isfinite(length) or length < 1e-10:
        raise Unsupported("fit-tangent")
    return vector[:2] / length


def _fit_tangents(points, record):
    if not record:
        return None, None
    ends = _direction(record.get("start_tangent")), _direction(record.get("end_tangent"))
    if all(v is None for v in ends):
        return ends
    # DWG SPLINE fit data with chord-length knots. The raw directions are
    # in local drawing coordinates. Never borrow tangents from a different fit.
    # Flags 1 (fit points) and 8 (knot parameter), optionally 2 (CV frame).
    coords = np.asarray(points, float)
    if (
        record.get("knot_parameter") != 0
        or record.get("spline_flags1") not in (9, 11)
        or coords.ndim != 2
        or coords.shape[1] != 3
        or not np.array_equal(coords, record.get("fit_points"))
        or np.ptp(coords[:, 2]) > 1e-8
    ):
        raise Unsupported("fit-tangent")
    return ends


def spline(a, record=None):
    if a["degree"] != 3 or a["rational"] or a["periodic"] or a["closed"]:
        raise Unsupported("spline-form")
    if a["scenario"] == 1 and not a["weights"]:
        return deboor(a["control_points"], a["knots"])
    if a["scenario"] == 2:
        if len(a["fit_points"]) == 2:
            return two_point_fit(a, record)
        points = a["fit_points"]
        return cubicfit(points, tangents=_fit_tangents(points, record))
    raise Unsupported("spline-parameters")


def sample_arc(d, kind):
    t = 0 if kind == "CIRCLE" else math.radians(d["start_angle"])
    b = math.tau if kind == "CIRCLE" else math.radians(d["end_angle"])
    if b < t:
        b += math.tau
    theta = np.linspace(t, b, 193)
    return np.array(d["center"][:2]) + d["radius"] * np.column_stack((np.cos(theta), np.sin(theta)))


def place(m, p):
    return np.asarray(p, float)[..., :2] @ m[:2, :2].T + m[:2, 2]


def local(d, base):
    if not np.allclose(d["extrusion"], [0, 0, 1], atol=1e-6):
        raise Unsupported("insert-plane")
    theta = math.radians(d["rotation"])
    c, s = math.cos(theta), math.sin(theta)
    M = np.eye(3)
    M[:2, :2] = np.array([[c, -s], [s, c]]) @ np.diag([d["xscale"], d["yscale"]])
    M[:2, 2] = np.array(d["insert"][:2]) - M[:2, :2] @ np.array(base[:2])
    if not np.isfinite(M).all() or abs(np.linalg.det(M)) < 1e-12:
        raise Unsupported("invalid-transform")
    return M


def without_hidden_attributes(entities):
    """ATTRIB coordinates live in the parent space alongside the owning INSERT."""
    hidden = {e.handle for e in entities if e.dxftype == "INSERT" and e.dxf.get("invisible")}
    if not hidden:
        return entities
    return [e for e in entities if e.dxftype != "ATTRIB" or e.dxf.get("owner_handle") not in hidden]


def attribute_index(entities, links, defs, alerts):
    """Resolve by owner and tag, using the INSERT's attribute chain for exceptional cases."""
    actual, instances = _collect_attributes(entities, defs)
    matched = set()
    for ins in instances:
        handle = ins.handle
        values = actual.get(handle, {})
        chain = links.get(handle)
        fields = [
            e.dxf
            for e in defs.get(ins.dxf["name"], {}).get("entities", [])
            if e.dxftype == "ATTDEF"
        ]
        if not fields:
            continue
        tags = {f["tag"].casefold() for f in fields}
        if chain is not None and (len(chain) != len(values) or set(chain) != set(values.values())):
            raise Unsupported("block-attribute-link")
        for field in fields:
            tag = field["tag"].casefold()
            if _has_value(tag, field, values, tags, chain, alerts):
                matched.add((handle, tag))
    return matched


def _collect_attributes(entities, defs):
    actual = defaultdict(dict)
    instances = []
    pending = [entities]
    visited = set()
    while pending:
        group = pending.pop()
        for e in group:
            if e.dxftype == "INSERT" and not e.dxf.get("invisible"):
                instances.append(e)
                name = e.dxf["name"]
                if name in defs and name not in visited:
                    visited.add(name)
                    pending.append(without_hidden_attributes(defs[name]["entities"]))
            elif e.dxftype == "ATTRIB":
                owner = e.dxf.get("owner_handle")
                tag = e.dxf["tag"].casefold()
                if owner is None or not tag or tag in actual[owner]:
                    raise Unsupported("ambiguous-attribute")
                actual[owner][tag] = e.handle
    return actual, instances


def _has_value(tag, field, values, tags, chain, alerts) -> bool:
    """A definition can be suppressed only for this instance's own value."""
    if tag in values:
        return True
    if field.get("attribute_flags", 0) & 3:
        return False
    if chain == [] and not field.get("text"):
        alerts.add("review-empty-attribute")
        return True
    if not chain or not tag:
        return False
    aliases = [
        key
        for key in values
        if key not in tags and re.fullmatch(re.escape(tag) + r"_[0-9]{3}", key)
    ]
    if len(aliases) != 1:
        return False
    alerts.add("review-attribute-tag")
    return True


def _inherit_style(d, inherit):
    if inherit:
        if d.get("color_index") == 0 and d.get("true_color") is None:
            for key in ("resolved_color_index", "resolved_true_color"):
                d[key] = inherit.get(key)
        if d.get("linetype", "").upper() == "BYBLOCK":
            d["linetype"] = inherit.get("linetype", "CONTINUOUS")
        if d.get("lineweight") == -2:
            d["lineweight"] = inherit.get("lineweight", -3)


def _block_children(e, d, M, stack, defs, meta):
    name = d["name"]
    if name in stack or len(stack) >= 12:
        raise Unsupported("block-cycle-or-depth")
    if name not in defs or not defs[name]["entities"]:
        raise Unsupported("missing-block")
    row = defs[name]
    if row["xref"]:
        raise Unsupported("external-reference")
    mat = M @ local(d, row["base"])
    d["_instance"] = e.handle
    meta["insert_count"] = meta.get("insert_count", 0) + 1
    if "instances" in meta:
        meta["instances"].append(
            dict(
                name=name,
                depth=len(stack) + 1,
                matrix=mat.tolist(),
                angle=d["rotation"],
                mirror=bool(np.linalg.det(mat) < 0),
            )
        )
    return row["entities"], mat


def _place_hatch(d, M):
    d["_local_paths"] = d["paths"]
    d["_matrix"] = M
    d["paths"] = [dict(path, points=place(M, path["points"]).tolist()) for path in d["paths"]]


def _place_polyline(d, M):
    from ._adapter import polyline

    if d.get("curve_fit") or d.get("spline_fit") or d.get("is_3d_mesh"):
        raise Unsupported("block-polyline-fit")
    if len(d["points"]) < 2:
        raise Unsupported("block-polyline-points")
    d["_xy"] = place(M, polyline(d))


def _trace_path(kind, d, M, meta):
    if "block_paths" not in meta:
        return
    if kind == "CIRCLE":
        meta["block_circles"].append(place(M, d["center"]).tolist())
    meta["block_paths"].append(dict(kind=kind, p0=d["_xy"][0].tolist(), p1=d["_xy"][-1].tolist()))


def _require_planar(d):
    if not np.allclose(d.get("extrusion", [0, 0, 1]), [0, 0, 1], atol=1e-6):
        raise Unsupported("block-entity-plane")


def _transform_child(kind, d, M, meta):
    """Sample curves before applying the possibly reflected, non-uniform transform."""
    if kind in ("TEXT", "MTEXT", "ATTRIB", "ELLIPSE", "SPLINE"):
        d["_matrix"] = M
    elif kind == "HATCH":
        _place_hatch(d, M)
    elif kind in ("SOLID", "TRACE", "3DFACE"):
        if kind == "3DFACE" and np.ptp([p[2] for p in d["points"]]) > 1e-6:
            raise Unsupported("block-3d-face")
        d["points"] = [(*xy, 0.0) for xy in place(M, d["points"])]
    elif kind == "POINT":
        d["location"] = (*place(M, d["location"]), 0.0)
    elif kind in ("LWPOLYLINE", "POLYLINE_2D"):
        _place_polyline(d, M)
        if d.get("const_width") or any(a or b for a, b in d.get("widths") or ()):
            meta.setdefault("alerts", set()).add("review-polyline-width")
    elif kind in ("LINE", "CIRCLE", "ARC"):
        pts = sample_arc(d, kind) if kind != "LINE" else [d["start"], d["end"]]
        d["_xy"] = place(M, pts)
        _trace_path(kind, d, M, meta)
    else:
        raise Unsupported("block-child-" + kind)


def _skip_child(kind, d, meta, constraint_layer):
    if d.get("invisible"):
        return True
    # A constraint in the reserved layer without a dimension picture can be a
    # dynamic editing aid. Do not invent a printed dimension at the origin.
    if (
        kind == "DIMENSION"
        and constraint_layer is not None
        and d.get("layer_handle") == constraint_layer
        and d.get("anonymous_block_handle") is None
    ):
        meta.setdefault("alerts", set()).add("review-block-constraint")
        return True
    if kind in ("ATTDEF", "ATTRIB") and d.get("attribute_flags", 0) & 1:
        meta["hidden_attributes"] = meta.get("hidden_attributes", 0) + 1
        return True
    return False


def expand(root, defs, meta, attributes=None, constraint_layer=None):
    from types import SimpleNamespace

    out = []
    supplied = attributes or set()
    omitted = False

    def rec(e, M, stack, inherit):
        nonlocal omitted
        if len(out) > 100000:
            raise Unsupported("block-budget")
        d = dict(e.dxf)
        kind = e.dxftype
        if _skip_child(kind, d, meta, constraint_layer):
            omitted |= kind == "INSERT"
            return
        _inherit_style(d, inherit)
        if kind == "INSERT":
            children, mat = _block_children(e, d, M, stack, defs, meta)
            for child in without_hidden_attributes(children):
                rec(child, mat, stack + [d["name"]], d)
            return
        _require_planar(d)
        if kind == "ATTDEF":
            # Nonconstant definitions describe fields, not extra labels. ATTRIB positions are
            # already expressed in the INSERT's parent coordinates.
            if (inherit["_instance"], d["tag"].casefold()) in supplied:
                omitted = True
                return
            if not d.get("attribute_flags", 0) & 2:
                raise Unsupported("block-attribute-value")
            kind = "TEXT"
        _transform_child(kind, d, M, meta)
        out.append(SimpleNamespace(dxf=d, dxftype=kind, handle=e.handle))

    rec(root, np.eye(3), [], None)
    if not out and not omitted:
        raise Unsupported("empty-block")
    return out


def dash_style(xy, dash, unit, factor, kind, alerts):
    """Resolve a CAD dash pattern at final canvas scale, including its world-space phase."""
    if len(dash) % 2 or any((v < 0) != (i % 2 == 1) for i, v in enumerate(dash)):
        alerts.add("complex-linetype")
        return None
    length = np.linalg.norm(np.diff(xy, axis=0), axis=1).sum() * unit
    if length == 0:
        return None
    gap = min(abs(a) for a in dash[1::2])
    mult = max(unit * factor, 3.5 / gap)
    pattern = [max(abs(a) * mult, 1.2) for a in dash]
    if length < sum(pattern) * 1.6:
        pattern = [v * length / (1.6 * sum(pattern)) for v in pattern]
    if min(pattern) < 1:
        alerts.add("tiny-dash")
    offset = 0.0
    if kind == "LINE" and len(pattern) in (2, 4) and abs(pattern[1] - pattern[-1]) < 1e-6:
        direction = (xy[-1] - xy[0]) * unit / length
        offset = (np.dot(direction, xy[0]) * unit + pattern[0] * 0.5) % sum(pattern)
    return offset, pattern
