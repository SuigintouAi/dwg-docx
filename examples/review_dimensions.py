"""Generate a separate local dimension review PNG using the matching source distribution."""

import argparse
from pathlib import Path

from dwg_docx._limits import read_drawing
from dwg_docx.package import output_path, publish
from dwg_docx.render import preview


def review(drawing, output, font_dir=None, font_map=None):
    """Use the same fonts as the report. This example uses version-specific internals."""
    dest = output_path(output)
    if dest.suffix.lower() != ".png":
        raise ValueError("Choose a new .png path")
    _, meta = preview(read_drawing(drawing), font_dir, font_map=font_map, _review=True)
    if "review_png" not in meta:
        return False
    publish(dest, meta["review_png"])
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font-dir", type=Path)
    args = parser.parse_args()
    if review(args.drawing, args.output, args.font_dir):
        print("Saved enlarged dimension outlines. Verify each handle against the original DWG.")
    else:
        print("No small dimension labels flagged. No review file written.")
