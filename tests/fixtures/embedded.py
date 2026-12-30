"""A body and a table drawing for reader tests, without rendering or native storage."""

import io
import struct
import zlib

import olefile
from lxml import etree as E
from PIL import Image

from dwg_docx._template import OFFICE, R, V, W, blank
from dwg_docx.package import Package

# Synthetic header-shaped payloads for byte comparisons. No CAD decoder is involved.
PAYLOADS = (b"AC1027" + bytes(5) + b"A" * 245, b"AC1032" + bytes(5) + b"B" * 245)

# Windows reference CFB with a 256-byte zero-filled Contents stream. To reproduce:
# b = bytearray(build_ole_bin(bytes(256), CID))
# root = 512 * (1 + struct.unpack_from("<I", b, 48)[0])
# b[root + 100 : root + 116] = bytes(16)  # clear root times
# print(zlib.compress(b, 9).hex())
_TEMPLATE = bytes.fromhex(
    "78dabb705ef0c1c28d520f19d0801d0333c3bfff9c0c6c48628c500c06020c0c4c50febfffffffc3"
    "84ff8f822105fe02f13f243c0a46160862c807c21206050657863c205dc450c9400a10636085e779"
    "5079e0be2799e1e8823d2e6b0e074cd359faf210363dcc40dcc0082b53fc1972185219c8055cc052"
    "08d93fc4ea1381bbc59f2189218bc113e8fb346048900a8418981819a17e22d67e907a58b9ea0cb4"
    "1314eea960b2981cfb49f63f1303a22087e57b90fb598098152a360a4606002603260e064a003338"
    "dd8c82a109003263e257"
)


def storage(payload):
    stream = io.BytesIO(zlib.decompress(_TEMPLATE))
    with olefile.OleFileIO(stream, write_mode=True, raise_defects=olefile.DEFECT_INCORRECT) as doc:
        doc.write_stream("Contents", payload)
    return stream.getvalue()


def small_wmf():
    # Placeable header, 2:1 bounding box, METAHEADER and META_EOF.
    header = struct.pack("<IHhhhhHI", 0x9AC6CDD7, 0, 0, 0, 200, 100, 1440, 0)
    checksum = 0
    for word in struct.unpack("<10H", header):
        checksum ^= word
    return header + struct.pack("<HHHHIHIHIH", checksum, 1, 9, 0x300, 12, 0, 3, 0, 3, 0)


def _paragraph(package, number, blob, preview, extension):
    drawing_id = package.attach(
        "embeddings/oleObject",
        ".bin",
        "oleObject",
        "application/vnd.openxmlformats-officedocument.oleObject",
        blob,
    )
    image_id = package.attach(
        "media/image", "." + extension, "image", "image/" + extension, preview
    )
    return E.fromstring(
        f'<w:p xmlns:w="{W}" xmlns:o="{OFFICE}" xmlns:r="{R}" xmlns:v="{V}">'
        f'<w:r><w:object><v:shape id="s{number}" style="width:300pt;height:200pt">'
        f'<v:imagedata r:id="{image_id}"/></v:shape>'
        f'<o:OLEObject Type="Embed" ProgID="AutoCAD.Drawing.19" ShapeID="s{number}" '
        f'ObjectID="_{number}" r:id="{drawing_id}"/></w:object></w:r></w:p>'
    )


def pair():
    """Return a mutable synthetic package with different payloads and preview ratios."""
    package = Package(blank())
    png = io.BytesIO()
    Image.new("RGB", (30, 20), "white").save(png, "PNG")
    package.body.insert(0, _paragraph(package, 1, storage(PAYLOADS[0]), png.getvalue(), "png"))
    table = E.Element(f"{{{W}}}tbl")
    cell = E.SubElement(E.SubElement(table, f"{{{W}}}tr"), f"{{{W}}}tc")
    cell.append(_paragraph(package, 2, storage(PAYLOADS[1]), small_wmf(), "wmf"))
    package.body.insert(1, table)
    return package
