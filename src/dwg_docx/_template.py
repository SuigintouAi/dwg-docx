"""Minimal A4 document and VML picture shape used by the writer."""

import io
import zipfile

from lxml import etree as E

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
V = "urn:schemas-microsoft-com:vml"
OFFICE = "urn:schemas-microsoft-com:office:office"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
CID = "{0063BC47-A0C5-44BC-ACC3-50962CA5E9C2}"


def tag(ns, n):
    return "{" + ns + "}" + n


def blank():
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        )
        z.writestr(
            "_rels/.rels",
            f'<Relationships xmlns="{PR}"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>',
        )
        z.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="{W}" xmlns:r="{R}"><w:body><w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:left="1440" w:right="1440" w:top="1440" w:bottom="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>',
        )
    return f.getvalue()


def picdef(obj):
    t = E.SubElement(
        obj,
        tag(V, "shapetype"),
        {
            "id": "_x0000_t75",
            "coordsize": "21600,21600",
            tag(OFFICE, "spt"): "75",
            tag(OFFICE, "preferrelative"): "t",
            "path": "m@4@5l@4@11@9@11@9@5xe",
            "filled": "f",
            "stroked": "f",
        },
    )
    E.SubElement(t, tag(V, "stroke"), joinstyle="miter")
    fs = E.SubElement(t, tag(V, "formulas"))
    for q in (
        "if lineDrawn pixelLineWidth 0",
        "sum @0 1 0",
        "sum 0 0 @1",
        "prod @2 1 2",
        "prod @3 21600 pixelWidth",
        "prod @3 21600 pixelHeight",
        "sum @0 0 1",
        "prod @6 1 2",
        "prod @7 21600 pixelWidth",
        "sum @8 21600 0",
        "prod @7 21600 pixelHeight",
        "sum @10 21600 0",
    ):
        E.SubElement(fs, tag(V, "f"), eqn=q)
    E.SubElement(
        t,
        tag(V, "path"),
        {
            tag(OFFICE, "extrusionok"): "f",
            "gradientshapeok": "t",
            tag(OFFICE, "connecttype"): "rect",
        },
    )
    E.SubElement(t, tag(OFFICE, "lock"), {tag(V, "ext"): "edit", "aspectratio": "t"})
