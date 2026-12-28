"""Produce an original sample drawing for the four examples."""

import sys
from pathlib import Path

import ezdwg


def main():
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "demo.dwg")
    if output.exists():
        raise FileExistsError(output)
    d = ezdwg.new("AC1032")
    m = d.modelspace()
    vertices = [(0, 0), (120, 0), (120, 60), (0, 60), (0, 0)]
    for a, b in zip(vertices, vertices[1:]):
        m.add_line((*a, 0), (*b, 0))
    for x in (20, 100):
        for y in (15, 45):
            m.add_circle((x, y, 0), 6)
    d.save(output)
    print(output)


if __name__ == "__main__":
    main()
