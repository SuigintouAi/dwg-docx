"""Run after installing dwg-docx. Use a new output path."""

import argparse

from dwg_docx import insert_dwg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document")
    parser.add_argument("drawing")
    parser.add_argument("output")
    args = parser.parse_args()
    print(insert_dwg(args.document, args.drawing, args.output))


if __name__ == "__main__":
    main()
