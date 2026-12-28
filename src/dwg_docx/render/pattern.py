"""Clip decoded DWG hatch families in their own drawing plane, before block placement."""

import math

import numpy as np

from .curves import Unsupported

# Bound scan work as well as output: a dense pattern can yield millions of empty rows.
_MAX_TESTS = 4_000_000
_MAX_MARKS = 100_000


def _marks(start, end, dashes, budget):
    if not dashes:
        yield start, end
        return
    # Each row's phase starts at its own base point, not at the clipped outline.
    period = sum(abs(v) for v in dashes)
    if not math.isfinite(period) or period <= 0:
        raise Unsupported("hatch-dash-period")
    lo, hi = math.floor(start / period), math.floor(end / period)
    budget[0] -= (hi - lo + 1) * len(dashes)
    if budget[0] < 0:
        raise Unsupported("hatch-budget")
    for repeat in range(lo, hi + 1):
        pos = repeat * period
        for length in dashes:
            if length > 0 and pos < end and pos + length > start:
                yield max(pos, start), min(pos + length, end)
            elif length == 0 and start <= pos < end:
                yield pos, pos
            pos += abs(length)


def _boundaries(paths, families):
    polygons = []
    for path in paths:
        if not path.get("closed") or len(path.get("points", ())) < 3:
            raise Unsupported("open-hatch-boundary")
        points = np.asarray(path["points"], float)[:, :2]
        if not np.isfinite(points).all():
            raise Unsupported("hatch-coordinates")
        polygons.append(points)
    if not polygons or not families:
        raise Unsupported("missing-hatch-data")
    a = np.vstack(polygons)
    b = np.vstack([np.roll(p, -1, axis=0) for p in polygons])
    return a, b


def _family_rows(line, a, b, budget):
    """Yield boundary pairs and their local row origin, sharing one clipping budget."""
    base = np.asarray(line["base"][:2], float)
    offset = np.asarray(line["offset"][:2], float)
    angle = math.radians(line["angle"])
    dashes = line.get("dashes") or ()
    if not np.isfinite([*base, *offset, angle, *dashes]).all():
        raise Unsupported("hatch-parameters")
    u = np.array([math.cos(angle), math.sin(angle)])
    v = np.array([-u[1], u[0]])
    pitch = offset @ v
    if abs(pitch) <= 1e-12:
        raise Unsupported("hatch-spacing")
    # Measure normal distances in row units so negative offsets also work.
    y0, y1 = (p @ v / pitch for p in (a - base, b - base))
    first, last = math.ceil(y0.min()), math.floor(y0.max())
    budget[0] -= (1 + last - first) * len(a) + len(a)
    if budget[0] < 0:
        raise Unsupported("hatch-budget")
    for row in range(first, last + 1):
        origin = base + row * offset
        # Half-open intervals count a crossing vertex once and a tangent twice or zero.
        hit = (y0 > row) != (y1 > row)
        fraction = (row - y0[hit]) / (y1[hit] - y0[hit])
        xy = a[hit] + fraction[:, None] * (b[hit] - a[hit])
        coords = np.sort((xy - origin) @ u)
        if len(coords) % 2:
            raise Unsupported("hatch-intersections")
        yield coords.reshape(-1, 2), origin, u


def hatch_segments(paths, families):
    """Return clipped strokes and isolated dots. Holes obey the even-odd rule."""
    a, b = _boundaries(paths, families)
    strokes, dots = [], []
    budget = [_MAX_TESTS]
    for line in families:
        dashes = line.get("dashes") or ()
        for pairs, origin, u in _family_rows(line, a, b, budget):
            for start, end in pairs:
                if end <= start:
                    continue
                for left, right in _marks(start, end, dashes, budget):
                    if len(strokes) + len(dots) >= _MAX_MARKS:
                        raise Unsupported("hatch-budget")
                    if left == right:
                        dots.append(origin + left * u)
                    else:
                        strokes.append((origin + left * u, origin + right * u))
    return np.asarray(strokes).reshape(-1, 2, 2), np.asarray(dots).reshape(-1, 2)
