"""Synthetic decoded entities unsupported by the public DWG fixture writer."""

import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from dwg_docx.render._engine import (
    Figure,
    FigureCanvasAgg,
    _metadata,
    draw_dim,
    multileader,
    render,
)
from dwg_docx.render._plot import Linework, fill


def trace_check():
    """Compare ordinary worker output and diagnostics on the same synthetic nested geometry."""
    import ezdwg

    source = Path("trace.dwg")
    doc = ezdwg.new("AC1032")
    block = doc.blocks.new("part")
    block.add_line((0, 0), (10, 8))
    block.add_text("Test", (3, 1), height=1)
    doc.modelspace().add_blockref("part", (1, 2))
    doc.save(source)
    detailed = render(source, "trace.png", detailed=True)
    normal = render(source, "ordinary.png", detailed=False)
    keys = ("pixels", "output", "reject", "alerts", "font_used", "font_changes")
    trace = {"texts", "block_paths", "instances", "wire", "map"}
    return {
        "same": all(normal[k] == detailed[k] for k in keys),
        "rejected": normal["reject"],
        "paths": len(detailed["block_paths"]),
        "texts": len(detailed["texts"]),
        "ordinary_trace": sorted(trace.intersection(normal)),
    }


def tolerance_check(narrow=False):
    fig = Figure(figsize=(4, 2), dpi=100, facecolor="white")
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    meta = dict(alerts=set(), arrows=[], dimensions=[])
    row = dict(text="<>", anonymous_block_handle=22, text_midpoint=(5, 2.5, 0))
    cache = {
        22: [
            (
                1,
                r"\A1;10{\H0.5;\S+0.2^-0.1;}",
                (5, 2.5, 0),
                (0, 0, 1),
                (1, 0, 0),
                0,
                1,
                5,
                1,
                (),
                22,
            )
        ]
    }
    line = SimpleNamespace(dxftype="LINE", dxf=dict(start=(0, 0, 0), end=(10, 0, 0)))
    note = SimpleNamespace(dxftype="MTEXT", dxf={"_font": "arial.ttf"})
    if narrow:
        line.dxf.update(start=(0, 2.5), end=(4.25, 2.5))
        other = SimpleNamespace(dxftype="LINE", dxf=dict(start=(5.75, 2.5), end=(10, 2.5)))
        group = [line, other, note]
    else:
        group = [line, note]
    draw_dim(ax, row, cache, meta, {22: group}, {})
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    canvas.draw()
    black = np.asarray(canvas.buffer_rgba())[:, :, 0] < 180
    return dict(
        value=meta["dimensions"][0]["effective"],
        box=meta["dimensions"][0]["label_bounds"],
        alerts=sorted(meta["alerts"]),
        upper=int(black[65:98, 210:].sum()),
        lower=int(black[102:135, 210:].sum()),
    )


def check():
    fig = Figure(figsize=(5, 5), dpi=120, facecolor="white")
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    meta = dict(alerts=set(), texts=[], fallback=Counter(), latin_labels=0)
    paths = [
        dict(closed=True, points=[(a, a), (b, a), (b, b), (a, b)]) for a, b in [(0, 10), (3, 7)]
    ]
    family = dict(angle=45, offset=(-0.5, 0.5), base=(0, 0), dashes=[])
    fill(ax, dict(paths=paths, pattern_lines=[family]), meta)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    canvas.draw()
    mask = np.asarray(canvas.buffer_rgba())[:, :, 0] < 235
    inside = int(mask[210:390, 210:390].sum())
    outside = int(mask[30:150, 30:150].sum())
    ax.clear()
    ax.set_axis_off()
    # ezdwg's DWG writer cannot encode HATCH. Feed the decoded solid and hole
    # through the ordinary (no trace) worker path and inspect the rendered pixels.
    normal = _metadata(False)
    normal["types"] = Counter(HATCH=1)
    entity = SimpleNamespace(dxftype="HATCH", dxf=dict(solid_fill=True, paths=paths))
    Linework(ax, None, normal).add(entity)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    canvas.draw()
    raster = np.asarray(canvas.buffer_rgba())
    solid = dict(
        alerts=sorted(normal["alerts"]),
        hole=int(raster[300, 300, 0]),
        interior=int(raster[120, 120, 0]),
        traced="fills" in normal,
    )
    ax.clear()
    ax.set_axis_off()
    branch = dict(
        has_last_point=True,
        last_point=(4, 4),
        has_dogleg=True,
        dogleg_length=0.5,
        dogleg_vector=(1, 0),
        lines=[dict(points=[(1, 2)])],
    )
    for y, branches in [(4, [branch]), (9, [])]:
        note = dict(
            text=r"Label\Pnext",
            attachment=1,
            location=(5, y, 0),
            style_handle=1,
            color=(0, 0xC3000005),
        )
        ctx = dict(text=note, text_height=0.7, arrow_size=0.25, leaders=branches)
        entity = dict(context=ctx, content_type=2, dogleg_enabled=True, leader_line_type=1)
        multileader(ax, entity, meta, {1: "arial.ttf"}, {})
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    canvas.draw()
    pixels = np.asarray(canvas.buffer_rgba())
    blue = (pixels[:, :, 2] > 220) & (pixels[:, :, 0] < 50)
    return dict(
        trace=trace_check(),
        solid=solid,
        tolerance=tolerance_check(),
        narrow=tolerance_check(True),
        inside=inside,
        outside=outside,
        notes=[t["lines"] for t in meta["texts"]],
        ink=[int(blue[:300, 300:].sum()), int(blue[300:, 300:].sum())],
        leader=ax.lines[0].get_xydata().tolist(),
        alerts=sorted(meta["alerts"]),
    )


if __name__ == "__main__":
    print(json.dumps(check()))
