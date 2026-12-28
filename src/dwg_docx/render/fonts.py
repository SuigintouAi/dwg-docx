"""Discovery and glyph checks for the isolated renderer. No installation or system changes."""

import os
from pathlib import Path

from matplotlib import font_manager as fm
from matplotlib import ft2font, get_data_path

from ..errors import PreviewError

NAMES = (
    "simsun.ttc",
    "seguisym.ttf",
    "simhei.ttf",
    "cambria.ttc",
    "arial.ttf",
    "msyh.ttc",
    "DejaVuSans.ttf",
)


class Candidates:
    def __init__(self, system=None, custom=None, overrides=None):
        system = Path(system or Path(os.environ["SystemRoot"]) / "Fonts")
        paths = []
        self.faces = []
        self.props = []
        self.issues = {}
        self.unreadable_custom = set()
        self.subs = set()
        self.used = set()
        for i, name in enumerate(NAMES):
            p = system / name if i < 6 else Path(get_data_path()) / "fonts" / "ttf" / name
            if overrides and name in overrides:
                p = Path(overrides[name])
            opts = ([Path(custom) / name] if custom and i < 6 else []) + [p]
            face = prop = path = None
            for f in opts:
                try:
                    trial = ft2font.FT2Font(str(f))
                    trial_prop = fm.FontProperties(fname=str(f))
                except (OSError, RuntimeError, ValueError) as e:
                    self.issues[name] = type(e).__name__
                    if custom and f != p and f.exists():
                        self.unreadable_custom.add(name)
                    continue
                face, prop, path = trial, trial_prop, f
                self.issues.pop(name, None)
                break
            paths.append(path)
            self.faces.append(face)
            self.props.append(prop)
        self.files = paths

    def begin(self):
        self.subs.clear()
        self.used.clear()

    def index(self, c, latin=False):
        pref = 5 if latin == "yahei" else 4 if latin and ord(c) < 128 else 0
        for i in dict.fromkeys((pref, 0, 1, 2, 3, 4, 5, 6)):
            font = self.faces[i]
            if font is None or not font.get_char_index(ord(c)):
                continue
            self.used.add(NAMES[i])
            if (
                (i != pref and self.faces[pref] is None)
                or i == 6
                or (i not in (pref, 0, 1) and self.faces[1] is None and ord(c) > 127)
            ):
                prior = (
                    1
                    if i not in (pref, 0, 1)
                    and self.faces[1] is None
                    and self.faces[pref] is not None
                    else pref
                )
                self.subs.add(NAMES[prior] + "->" + NAMES[i])
            return i
        point = f"U+{ord(c):04X}"
        raise PreviewError(
            f"No candidate font covers {point}. Check font_dir and installed fonts.",
            code="missing-glyph",
            details=(point,),
        )

    def dimension(self, text, preferred):
        chars = {c for c in text + "H" if not c.isspace()}
        for i in dict.fromkeys((preferred, 0, 2, 4, 5, 3, 6)):
            font = self.faces[i]
            if font is None or not all(font.get_char_index(ord(c)) for c in chars):
                continue
            # ezdwg dimensions use a Matplotlib family name. Require resolution to the file we checked.
            family = font.family_name
            try:
                file = Path(
                    fm.findfont(fm.FontProperties(family=[family]), fallback_to_default=False)
                )
            except ValueError:
                continue
            if file.resolve() != self.files[i].resolve():
                continue
            self.used.add(NAMES[i])
            if i != preferred:
                self.subs.add(NAMES[preferred] + "->" + NAMES[i])
            return family
        raise PreviewError(
            "No single verified font can render this dimension. Check font_dir and installed fonts.",
            code="dimension-font",
            details=tuple(f"U+{ord(c):04X}" for c in sorted(chars)[:32]),
        )
