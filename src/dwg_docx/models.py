"""Value types exposed to callers. All locations use zero-based XML positions."""

from dataclasses import dataclass, field
from os import PathLike
from pathlib import Path

File = str | PathLike[str]


@dataclass(frozen=True)
class Paragraph:
    """A direct, empty paragraph in the main body."""

    index: int


@dataclass(frozen=True)
class TableCell:
    """Direct table, row, physical cell and empty paragraph within the cell."""

    table: int
    row: int
    cell: int
    paragraph: int = 0


@dataclass(frozen=True)
class Drawing:
    index: int
    prog_id: str
    object_id: str
    data: bytes = field(repr=False)
    preview: bytes | None = field(repr=False)
    preview_format: str | None
    width_pt: float | None
    height_pt: float | None


@dataclass(frozen=True)
class InsertResult:
    output: Path
    object_id: str
    width_pt: float
    height_pt: float
    warnings: tuple[str, ...]
    fonts: tuple[str, ...]


@dataclass(frozen=True)
class FitResult:
    output: Path
    changed: tuple[int, ...]
