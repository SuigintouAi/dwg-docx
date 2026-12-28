"""Run after installing dwg-docx. Use a new output path."""

import argparse

from dwg_docx import extract_dwgs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document")
    parser.add_argument("output_dir")
    args = parser.parse_args()
    print(extract_dwgs(args.document, args.output_dir))


if __name__ == "__main__":
    main()
