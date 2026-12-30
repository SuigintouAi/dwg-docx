"""Discover and verify local font faces inside a single drawing worker."""

import os
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from matplotlib import font_manager as fm
from matplotlib import ft2font, get_data_path

from ..errors import PreviewError
from ._font_sources import Directory, key

NAMES = (
    "simsun.ttc",
    "seguisym.ttf",
    "simhei.ttf",
    "cambria.ttc",
    "arial.ttf",
    "msyh.ttc",
    "DejaVuSans.ttf",
)
BUNDLED = Path(__file__).with_name("DwgDocxFallbackSC-Regular.otf")
CJK = (
    "notosanscjksc-regular.otf",
    "notosanscjk-regular.ttc",
    "notosanssc-regular.ttf",
    "sourcehansanssc-regular.otf",
    "sourcehansanscn-regular.otf",
    "wqy-zenhei.ttc",
)


def _system_fonts():
    if sys.platform == "win32":
        root = os.environ.get("SystemRoot")
        return Directory(Path(root) / "Fonts" if root and (Path(root) / "Fonts").is_dir() else None)
    paths = [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local/share/fonts",
    ]
    return Directory.from_system(paths)


@dataclass(frozen=True)
class Selection:
    name: str
    index: int | None
    latin: bool | str = False


class Candidates:
    def __init__(self, system=None, custom=None, overrides=None):
        self.custom = Directory(custom)
        self.system = _system_fonts() if system is None else Directory(system)
        self.overrides = {key(k): Path(v) for k, v in (overrides or {}).items()}
        self.faces = []
        self.props = []
        self.files = []
        self.names = []
        self.unreadable_custom = set()
        self.subs = set()
        self.used = set()
        self._matches = {}
        self._families = {}
        self._loaded = {}
        self._failed = set()
        self._bundled = None
        self._alternates = []
        self._remaining = iter(
            sorted(
                {file for paths in self.custom.files.values() for file in paths},
                key=lambda p: (p.name.casefold(), p.name),
            )
        )
        for name in NAMES[:-1]:
            local = self.custom.match(key(name)) if key(name) not in self.overrides else None
            self._append(local, self.system.match(key(name)), name)
        self._append(None, Path(get_data_path()) / "fonts" / "ttf" / NAMES[-1], NAMES[-1])
        self.fallback = list(range(len(NAMES)))
        for name in CJK:
            if name in self.overrides:
                continue
            index = self._lookup(name)
            if index is not None and index not in self.fallback:
                self.fallback.append(index)

    def _append(self, custom, system, name):
        for p in (custom, system):
            if not p:
                continue
            try:
                face = ft2font.FT2Font(str(p))
                prop = fm.FontProperties(fname=str(p))
            except (OSError, RuntimeError, ValueError):
                self._failed.add(p)
                if p == custom:
                    self.unreadable_custom.add(p.name)
                continue
            self.faces.append(face)
            self.props.append(prop)
            self.files.append(p)
            self.names.append(p.name)
            index = len(self.files) - 1
            self._loaded[p] = index
            return index
        self.faces.append(None)
        self.props.append(None)
        self.files.append(None)
        self.names.append(name)
        return None

    def _lookup(self, name):
        if not name:
            return None
        if name in self.overrides:
            path = self.overrides[name]
            if path in self._loaded:
                return self._loaded[path]
            index = self._append(path, None, name)
            if index is None:
                raise PreviewError(
                    "Cannot read a mapped font.", code="font-map-unreadable", details=(name,)
                )
            return index
        local = self.custom.match(name)
        if local in self._loaded:
            return self._loaded[local]
        # Windows uses script-specific defaults, e.g. Arial for Latin and SimSun
        # for Chinese. Treating a system file as a user override breaks that split.
        if local is None and sys.platform == "win32" and name not in CJK:
            return None
        # Resolve a local match without consulting a possibly ambiguous system name.
        system = None if local else self.system.match(name)
        if not local and not system:
            return None
        if not local and system in self._loaded:
            return self._loaded[system]
        index = self._append(local, system, name)
        if index is None and local:
            return self._alternative(self.system.match(name))
        return index

    def _alternative(self, file):
        if file is None or file in self._failed:
            return None
        if file in self._loaded:
            return self._loaded[file]
        return self._append(file, None, file.name)

    def select(self, source, latin=False):
        name = key(source)
        if name not in self._matches:
            self._matches[name] = self._lookup(name)
        return Selection(name, self._matches[name], latin)

    def begin(self):
        self.subs.clear()
        self.used.clear()

    def _record(self, i, choice, preferred):
        self.used.add(self.names[i])
        if choice.index is not None:
            if key(self.names[i]) != choice.name or i != choice.index:
                self.subs.add(choice.name + "->" + self.names[i])
        elif i != preferred:
            source = (
                choice.name if choice.name and self.faces[preferred] is None else NAMES[preferred]
            )
            self.subs.add(source + "->" + self.names[i])

    def _last_resort(self):
        """Consider other local faces on demand. Open the bundled font only on a miss."""
        yield from self._alternates
        for file in self._remaining:
            i = self._alternative(file)
            if i is not None and i not in self.fallback:
                self._alternates.append(i)
                yield i
        if self._bundled is None:
            self._bundled = self._append(None, BUNDLED, BUNDLED.name)
            if self._bundled is None:
                raise PreviewError("Cannot load the packaged font.", code="font-bundle-unreadable")
        yield self._bundled

    def _order(self, choice, preferences):
        if choice.index is not None:
            yield choice.index
            # A partial override should not hide the original face for other characters.
            if choice.name in self.overrides:
                local = self._alternative(self.custom.match(choice.name))
                if local is not None:
                    yield local
            if choice.name in self.overrides or choice.name in self.custom.files:
                original = self._alternative(self.system.match(choice.name))
                if original is not None:
                    yield original
        for i in dict.fromkeys((*preferences, *self.fallback)):
            if i is not None and self.faces[i] is not None:
                yield i
        if choice.index is None and choice.name and sys.platform == "win32":
            original = self._alternative(self.system.match(choice.name))
            if original is not None:
                yield original
        yield from self._last_resort()

    def index(self, c, choice):
        pref = 5 if choice.latin == "yahei" else 4 if choice.latin and ord(c) < 128 else 0
        for i in self._order(choice, (pref,)):
            if not self.faces[i].get_char_index(ord(c)):
                continue
            self.used.add(self.names[i])
            if choice.index is not None or self.faces[pref] is None or i >= 6:
                self._record(i, choice, pref)
            elif i not in (pref, 0, 1) and self.faces[1] is None and ord(c) > 127:
                self._record(i, choice, 1)
            return i
        point = f"U+{ord(c):04X}"
        raise PreviewError(
            f"No candidate font covers {point}. Check font_map, font_dir and installed fonts.",
            code="missing-glyph",
            details=(point,),
        )

    def _family(self, i):
        # ezdwg labels accept a family, not a filename. Bind a private alias to
        # the exact face, including when the same family is already registered.
        if i not in self._families:
            face = self.faces[i]
            alias = f"dwg-docx-face-{len(fm.fontManager.ttflist)}"
            entry = replace(fm.ttfFontProperty(face), name=alias)
            fm.fontManager.ttflist.append(entry)
            file = Path(fm.findfont(fm.FontProperties(family=[alias]), fallback_to_default=False))
            if file.resolve() != self.files[i].resolve():
                raise PreviewError("Dimension font mismatch", code="dimension-font")
            self._families[i] = alias
        return self._families[i]

    def dimension(self, text, preferred, source=""):
        """Give TextPath an ordered set of verified faces for one anchored label."""
        choice = self.select(source)
        # ezdwg measures the capital H before laying out the complete path.
        remaining = {c for c in text + "H" if not c.isspace()}
        preferences = (preferred, 0, 2, 4, 5, 3, 6, 1)
        # Keep the previous layout when an existing default can draw the whole
        # label. A requested face still gets first choice even for partial coverage.
        if choice.index is None:
            for i in dict.fromkeys((*preferences, *self.fallback)):
                face = self.faces[i]
                if face is not None and all(face.get_char_index(ord(c)) for c in remaining):
                    self._record(i, choice, preferred)
                    return [self._family(i)]
        families = []
        for i in self._order(choice, preferences):
            covered = {c for c in remaining if self.faces[i].get_char_index(ord(c))}
            if not covered:
                continue
            families.append(self._family(i))
            self._record(i, choice, preferred)
            remaining -= covered
            if not remaining:
                return families
        raise PreviewError(
            "No available fonts cover this dimension. Check font_map and font_dir.",
            code="dimension-font",
            details=tuple(f"U+{ord(c):04X}" for c in sorted(remaining)[:32]),
        )
