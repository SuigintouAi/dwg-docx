"""Version-specific ezdwg access. Keep calls to private methods here."""

import collections

import ezdwg.raw as raw
import ezdwg.render as er

from ..errors import PreviewError


def plain_text(raw: str) -> str:
    from ezdwg.document import _decode_mtext_plain_text

    return _decode_mtext_plain_text(raw)


def draw_label(ax, row: dict) -> None:
    er._draw_text(
        ax,
        row["text_midpoint"],
        row["text"],
        row["char_height"],
        row["text_rotation"],
        color="black",
        attachment=row["attachment_point"],
    )


def draw_dimension(ax, row: dict, width: float) -> None:
    # ezdwg 0.24 treats '=' as a constraint and substitutes the measurement.
    # Explicit None also shadows common.actual_measurement in its field lookup.
    drawing = dict(row, actual_measurement=None)
    text = drawing["text"]
    if er._resolve_dimension_text(drawing, text) != text:
        raise PreviewError(
            "Cannot preserve the dimension label.",
            code="preview-rejected",
            details=("unresolved-dimension",),
        )
    er._draw_dimension(ax, drawing, width, color="black")


def ink(ax, d, packed=None):
    # MLEADER context colors use CMC method bytes. ByLayer/ByBlock use the resolved entity.
    color = er._resolve_dwg_color(d) or "black"
    if packed:
        index, value = packed
        method = (value >> 24) & 255
        if method == 0xC2:
            color = er._true_color_to_hex(value)
        elif method == 0xC3 or index:
            color = er._aci_to_hex(index or (value & 255)) or color
    return er._readable_color(ax, color)


class Subset:
    def __init__(self, rows):
        self.rows = rows

    def query(self, types):
        return self.rows


def paint(ax, es, lw):
    if es:
        er.plot_layout(
            Subset(es), ax=ax, show=False, auto_fit=False, line_width=lw, arc_segments=128
        )


def block_names(src: str) -> dict:
    return dict(raw.decode_block_header_names(src))


def block_records(src: str):
    return raw.decode_write_blocks(src)


def attribute_links(src: str) -> dict:
    return {r[0]: r[3] for r in raw.decode_insert_write_properties(src)}


def spline_records(src: str) -> dict:
    return {r["handle"]: r for r in raw.decode_write_splines(src)}


def text_styles(src: str, meta: dict) -> dict:
    styles = {}
    meta["bigfonts"] = {}
    for row in raw.decode_write_tables(src):
        if row["kind"] == "STYLE":
            handle = row["handle"]
            styles[handle] = str(row.get("font") or "").lower()
            if row.get("bigfont"):
                meta["bigfonts"][handle] = row["bigfont"]
    return styles


def layer_linetypes(src: str):
    return raw.decode_layer_linetypes(src)


def polyline(d):
    from ezdwg.render import _build_lwpolyline_path

    # Bulges describe circular arcs in block space. Sample before reflection/nonuniform scale.
    return _build_lwpolyline_path(
        d["points"], d.get("bulges"), closed=d.get("closed", False), arc_segments=128
    )


def dimension_tables(src, doc, textstyles, types):
    blocks = collections.defaultdict(list)
    parts = collections.defaultdict(list)
    if "DIMENSION" in types:
        for q in raw.decode_mtext_entities(src):
            blocks[q[-1]].append(q)
        for component in doc.entities().query():
            placement, handle = doc.entity_placement(component.handle)
            if placement == 0:
                if component.dxftype == "MTEXT":
                    component.dxf["_font"] = textstyles.get(component.dxf.get("style_handle"), "")
                parts[handle].append(component)
    return blocks, parts
