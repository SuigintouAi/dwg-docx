"""Run after installing dwg-docx. Use a new output path."""

import argparse

from dwg_docx import fit_drawings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document")
    parser.add_argument("output")
    parser.add_argument("--width", type=float, default=420)
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    print(fit_drawings(args.document, args.output, max_width_pt=args.width, index=args.index))


if __name__ == "__main__":
    main()
