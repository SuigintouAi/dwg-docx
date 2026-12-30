"""Quick post-install verification. No private fixtures, no interactive applications."""

import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import dwg_docx as lib


def main():
    if sys.prefix == sys.base_prefix:
        print("Tip: use a project-local virtual environment.")
    if any(n in sys.modules for n in ("matplotlib", "pythoncom", "win32com.client", "ezdwg")):
        raise RuntimeError("Unexpected heavy or desktop import on startup")
    if "dwg_docx._native" in sys.modules:
        raise RuntimeError("Writer loaded before writing")
    with tempfile.TemporaryDirectory(prefix="docx-") as temp:
        folder = Path(temp)
        import ezdwg

        drawing = ezdwg.new("AC1032")
        drawing.modelspace().add_circle((8, 8, 0), 4)
        src = folder / "example.dwg"
        drawing.save(src)
        doc = folder / "example.docx"
        result = lib.create_docx(src, doc)
        (item,) = lib.list_drawings(doc)
        (dest,) = lib.extract_dwgs(doc, folder / "recovered")
        if item.data != src.read_bytes() or dest.read_bytes() != item.data or not item.preview:
            raise RuntimeError("Round trip failed")
        if "dwg_docx.render._engine" in sys.modules or "win32com.client" in sys.modules:
            raise RuntimeError("Renderer or desktop client imported in caller")
        if "dwg_docx._native" not in sys.modules or "pythoncom" in sys.modules:
            raise RuntimeError("Expected only the bundled Rust writer")
        print("dwg-docx", version("dwg-docx"), "round trip OK", result.width_pt, result.height_pt)


if __name__ == "__main__":
    main()
