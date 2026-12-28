"""Assemble model-space entities and lookups before allocating the drawing canvas."""

import collections
from dataclasses import dataclass
from typing import Any

import ezdwg

from ..errors import PreviewError
from . import _adapter
from .curves import Unsupported, attribute_index, expand


def extract_blocks(doc, src):
    names = _adapter.block_names(src)
    blocks = {}
    owner = {}
    for row in _adapter.block_records(src):
        name = names.get(row["handle"], row["name"])
        if "SPACE" in name.upper() and name.startswith("*"):
            continue
        if name in blocks:
            raise Unsupported("duplicate-block-name")
        blocks[name] = dict(
            base=row["base_point"], xref=row.get("xref") or row.get("overlay"), entities=[]
        )
        owner[row["handle"]] = name
    for ent in doc.entities().query():
        loc, parent = doc.entity_placement(ent.handle)
        if loc == 0 and parent in owner:
            blocks[owner[parent]]["entities"].append(ent)
    return blocks


def _expand_inserts(entities, doc, defs, meta, src):
    if not meta["types"].get("INSERT"):
        return entities
    links = {}
    if any(e.dxftype == "ATTDEF" for b in defs.values() for e in b["entities"]):
        links = _adapter.attribute_links(src)
    attributes = attribute_index(entities, links, defs, meta["alerts"])
    constraint_layer = doc.layers().get("*ADSK_CONSTRAINTS", {}).get("handle")
    out = []
    for e in entities:
        if e.dxftype != "INSERT":
            out.append(e)
            continue
        children = expand(e, defs, meta, attributes, constraint_layer)
        out.extend(children)
        meta["expanded"].update(z.dxftype for z in children)
    return out


@dataclass(slots=True)
class Model:
    """Decoded model space and lookup tables for one drawing."""

    doc: Any
    entities: list
    definitions: dict
    fits: dict
    textstyles: dict
    arrow_names: dict
    dashes: dict
    layers: dict
    linetype_scale: float
    labels: dict
    parts: dict


def read_model(src: str, meta: dict) -> Model:
    try:
        doc = ezdwg.read(src)
        if doc.conversion:
            raise Unsupported("conversion")
        entities = list(doc.modelspace().query())
    except Unsupported:
        raise
    except Exception as exc:
        raise PreviewError(
            "Cannot decode the DWG model space. Check the source drawing.", code="dwg-decode"
        ) from exc
    meta["types"] = collections.Counter(e.dxftype for e in entities)
    if not entities:
        raise PreviewError("DWG model space is empty", code="empty-model")
    defs = {}
    if "INSERT" in meta["types"] or "DIMENSION" in meta["types"]:
        try:
            defs = extract_blocks(doc, src)
        except Exception as ex:
            raise Unsupported("block-index") from ex
    entities = _expand_inserts(entities, doc, defs, meta, src)
    fits = {}
    if any(e.dxftype == "SPLINE" and len(e.dxf.get("fit_points", ())) == 2 for e in entities):
        fits = _adapter.spline_records(src)
    textstyles = _adapter.text_styles(src)
    if meta["detailed"]:
        meta["textstyles"] = textstyles
    arrow_names = _adapter.block_names(src) if "MULTILEADER" in meta["types"] else {}
    linetypes = doc.linetypes()
    dashes = {k.upper(): v["dashes"] for k, v in linetypes.items()}
    table = {v["handle"]: k.upper() for k, v in linetypes.items()}
    layer = {a: table.get(b, "UNKNOWN") for a, b in _adapter.layer_linetypes(src)}
    lts = doc.header_variables().get("ltscale") or 1.0
    labels, parts = _adapter.dimension_tables(src, doc, textstyles, meta["types"])
    return Model(
        doc=doc,
        entities=entities,
        definitions=defs,
        fits=fits,
        textstyles=textstyles,
        arrow_names=arrow_names,
        dashes=dashes,
        layers=layer,
        linetype_scale=lts,
        labels=labels,
        parts=parts,
    )
