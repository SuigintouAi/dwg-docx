"""Reproduce the bundled face offline using a pinned Noto Sans CJK SC Regular OTF."""

import argparse
import hashlib
import io
from pathlib import Path

import fontTools
from fontTools import subset
from fontTools.ttLib import TTFont

SOURCE = "2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b"
FAMILY = "DWG Docx Fallback SC"
POSTSCRIPT = "DwgDocxFallbackSC-Regular"
EXTRA = (
    "²³⁴·Øø–—℉↔∋≅∅−▽㎏㎜㎝㎞㎟㎠㎡㎥㎫㎾"
    "備內圓圖壓徑數標檢氣測溫滲焠熱爐紙線縫總處視覽設註說軸鋼鍋鐵鑄長門閥電預"
)


def charset():
    """Keep GB2312 including its non-Han symbols, printable ASCII and explicit extras."""
    points = set(range(32, 127)) | set(map(ord, EXTRA))
    for row in (*range(0xA1, 0xAA), *range(0xB0, 0xF8)):
        for col in range(0xA1, 0xFF):
            points.update(map(ord, bytes([row, col]).decode("gb2312", "ignore")))
    return points


def rename(font):
    names = font["name"]
    for i in (1, 3, 4, 6, 16, 17):
        names.removeNames(nameID=i)
    for i, text in {1: FAMILY, 3: POSTSCRIPT + "-1", 4: FAMILY, 6: POSTSCRIPT}.items():
        names.setName(text, i, 3, 1, 0x409)
    cff = font["CFF "].cff
    top = cff[0]
    old = cff.fontNames[0]
    cff.fontNames[0] = POSTSCRIPT
    top.FullName = top.FamilyName = FAMILY
    for fd in top.FDArray:
        fd.FontName = fd.FontName.replace(old, POSTSCRIPT)


def build(data):
    if fontTools.__version__ != "4.69.1" or hashlib.sha256(data).hexdigest() != SOURCE:
        raise ValueError("Expected fontTools 4.69.1 and the original Sans2.004 font")
    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    options = subset.Options()
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    selection = subset.Subsetter(options)
    points = charset()
    selection.populate(unicodes=points)
    selection.subset(font)
    rename(font)
    stream = io.BytesIO()
    font.save(stream)
    result = TTFont(io.BytesIO(stream.getvalue()))
    if set(result.getBestCmap()) != points or result["name"].getDebugName(1) != FAMILY:
        raise ValueError("Unexpected coverage or family")
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path, help="New file, or an identical file to verify")
    args = parser.parse_args()
    data = build(args.source.read_bytes())
    if args.destination.exists():
        if args.destination.read_bytes() != data:
            raise ValueError("Different output already exists")
    else:
        with args.destination.open("xb") as out:
            out.write(data)
    print(hashlib.sha256(data).hexdigest(), len(data), len(charset()))


if __name__ == "__main__":
    main()
