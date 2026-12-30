"""Local font sources. DWG strings may select a name, never a filesystem path."""

import os
from collections.abc import Mapping
from pathlib import Path

from ..errors import PreviewError

EXTENSIONS = (".ttf", ".otf", ".ttc")


def key(value: str) -> str:
    return value.replace("\\", "/").rsplit("/", 1)[-1].strip().casefold()


def normalize_map(font_map):
    if font_map is None:
        return {}
    if not isinstance(font_map, Mapping):
        raise TypeError("font_map must map font names to local files")
    result = {}
    for name, path in font_map.items():
        if not isinstance(name, str) or not key(name) or key(name) != name.strip().casefold():
            raise ValueError("Use a font name without a directory in font_map")
        if key(name) in result:
            raise ValueError("Duplicate font_map key ignoring case")
        file = Path(path)
        if file.as_posix().startswith("//"):
            raise ValueError("Use a local font file")
        file = file.resolve(strict=True)
        if not file.is_file() or file.suffix.casefold() not in EXTENSIONS:
            raise ValueError("Expected a TTF, OTF or TTC file in font_map")
        result[key(name)] = str(file)
    return result


class Directory:
    """Index direct regular files once, leaving unused fonts unopened."""

    def __init__(self, folder):
        self.files = {}
        if folder:
            for file in Path(folder).iterdir():
                if file.suffix.casefold() not in EXTENSIONS:
                    continue
                if file.is_symlink() or not file.is_file():
                    continue
                for name in (file.name, file.stem):
                    self.files.setdefault(key(name), []).append(file)

    @classmethod
    def from_system(cls, roots):
        index = cls(None)
        for root in roots:
            for folder, _, filenames in os.walk(root):
                for filename in filenames:
                    file = Path(folder) / filename
                    if (
                        file.suffix.casefold() in EXTENSIONS
                        and not file.is_symlink()
                        and file.is_file()
                    ):
                        for name in (filename, file.stem):
                            index.files.setdefault(key(name), []).append(file)
        return index

    def match(self, name):
        paths = self.files.get(name, ())
        if len(paths) > 1:
            raise PreviewError(
                "Ambiguous font filename. Select a file with font_map.",
                code="font-ambiguous",
                details=(name,),
            )
        return paths[0] if paths else None
