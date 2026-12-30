"""Read the stored, formatted dimension label. Never infer units from geometry."""

import math
import re
from dataclasses import dataclass

_CODES = {"d": "°", "p": "±", "c": "⌀"}
_NUMBER = re.compile(r"[+\-−]?(?:\d+(?:[.,]\d*)?|[.,]\d+)")
_SYMBOL_VALUE = re.compile(
    r"[A-Za-z⌀Ø∅Φφ]\s*=\s*" + _NUMBER.pattern + r"\s*(?:mm|cm|m|in|ft|°|毫米|厘米|米)?"
)
_SIMPLE = re.compile(r"""[Rr⌀Ø∅±+\-−0-9., '"°\[\]cminft]+""", re.I)
_GROUP = re.compile(r"([^{}]*)\{\\H(\d+(?:\.\d+)?)([xX]?);([^{}]*)\}([^{}]*)")
_STACK = re.compile(r"\\S([^;^#/]+)([\^#/])([^;^#/]+);")


@dataclass(frozen=True)
class Label:
    prefix: str
    upper: str = ""
    lower: str = ""
    suffix: str = ""
    height: float = 0
    separator: str = ""
    alignment: int = 1

    @property
    def text(self):
        return self.prefix + self.upper + self.separator + self.lower + self.suffix


def centered_gap(row, segments):
    """Width of the actual break in a dimension line through a centered text anchor."""
    if row["attachment_point"] != 5:
        return None
    x, y = row["text_midpoint"][:2]
    angle = math.radians(row["text_rotation"])
    c, s = math.cos(angle), math.sin(angle)
    eps = row["char_height"] * 0.005
    left = right = math.inf
    for start, end in segments:
        x0, y0 = start[0] - x, start[1] - y
        x1, y1 = end[0] - x, end[1] - y
        if max(abs(y0 * c - x0 * s), abs(y1 * c - x1 * s)) > eps:
            continue
        low, high = sorted((x0 * c + y0 * s, x1 * c + y1 * s))
        if high < -eps:
            left = min(left, -high)
        elif low > eps:
            right = min(right, low)
        else:
            return None
    if not math.isfinite(left + right):
        return None
    return 2 * min(left, right)


def _inline_label(group: re.Match, height: float, alignment: int) -> Label | None:
    prefix, number, relative, content, suffix = group.groups()
    size = float(number) * (height if relative else 1)
    if not 0 < size <= 10 * height:
        return None
    if stack := _STACK.fullmatch(content):
        upper, sep, lower = (s.strip() for s in stack.groups())
        if not _NUMBER.fullmatch(upper) or not _NUMBER.fullmatch(lower):
            return None
    elif content.startswith("±") and _NUMBER.fullmatch(content[1:]):
        upper, sep, lower = content, "", ""
    else:
        return None
    return Label(prefix, upper, lower, suffix, size, sep, alignment)


def parse_label(value: str, literal: str, height: float) -> Label | None:
    """Allow a single inline height/stack or a plain label with common CAD symbols."""
    if not isinstance(value, str) or not value.strip() or "<>" in value:
        return None
    value = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m[1], 16)), value)
    value = re.sub(r"%%([dpc])", lambda m: _CODES[m[1].lower()], value, flags=re.I).strip()
    alignment = 1
    if match := re.match(r"\\A([012]);", value):
        alignment = int(match[1])
        value = value[match.end() :]
    if value.startswith("{") and value.endswith("}") and value.count("{") == 1:
        if not value.startswith(r"{\H"):
            value = value[1:-1]
    group = _GROUP.fullmatch(value)
    label = _inline_label(group, height, alignment) if group else Label(value)
    if label is None:
        return None
    return _validate_label(label, literal)


def _validate_label(label: Label, literal: str) -> Label | None:
    """Respect explicit overrides and require a numeric value for placeholders."""
    text = label.text
    if not text.strip() or any(c in text for c in ("\\", "{", "}", "%%", "<>", "%<")):
        return None
    if not text.isprintable() or text.strip() == "?":
        return None
    if literal and "<>" not in literal:
        return label if literal == text.strip() else None
    if not literal or literal == "<>":
        numeric = label.prefix + label.upper + label.lower + label.suffix
    elif literal.count("<>") == 1:
        left, right = literal.split("<>")
        if not text.startswith(left) or not text.endswith(right):
            return None
        if label.separator:
            # A stacked tolerance's separator is formatting, not a numeric character.
            # Only remove affixes outside the stack. Never strip digits from a tolerance.
            if not label.prefix.startswith(left) or not label.suffix.endswith(right):
                return None
            numeric = (
                label.prefix.removeprefix(left)
                + label.upper
                + label.lower
                + label.suffix.removesuffix(right)
            )
        else:
            numeric = text[len(left) : len(text) - len(right)]
    else:
        return None
    if not _SIMPLE.fullmatch(numeric) or not any(c.isdigit() for c in numeric):
        return None
    return label


def usable_raw_label(text, candidates) -> bool:
    """Without a verified MTEXT, avoid interpreting constraint expressions as readings."""
    if not text or "<>" in text:
        return False
    if "=" not in text:
        return True
    # A competing or misplaced MTEXT leaves the intended reading uncertain.
    return not candidates and _SYMBOL_VALUE.fullmatch(text.strip()) is not None


def stored_label(row, candidates):
    """Require an unambiguous in-plane label local to this dimension's text anchor."""
    if row.get("anonymous_block_handle") is None or len(candidates) != 1:
        return None
    _, value, pos, normal, direction, _, height, attachment, *_ = candidates[0]
    if not (
        0 < height < math.inf
        and attachment in range(1, 10)
        and math.dist(pos[:2], row["text_midpoint"][:2]) <= height
        and normal[2] > 0.9999
        and 0.99 < math.hypot(*direction[:2]) < 1.01
    ):
        return None
    label = parse_label(value, str(row.get("text") or "").strip(), height)
    if label is None:
        return None
    return label, dict(
        text=label.text,
        text_rotation=math.degrees(math.atan2(direction[1], direction[0])),
        text_midpoint=pos,
        char_height=height,
        attachment_point=attachment,
    )
