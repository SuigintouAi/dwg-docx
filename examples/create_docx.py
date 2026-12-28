"""Run after installing dwg-docx. Use a new output path."""

import argparse

from dwg_docx import create_docx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing")
    parser.add_argument("output")
    args = parser.parse_args()
    print(create_docx(args.drawing, args.output))


if __name__ == "__main__":
    main()
