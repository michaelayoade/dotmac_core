"""Signs of other writings, and forms that a fold or a reader could take for more."""

from itertools import combinations
from typing import Final

#: Signs that look like an ordinary one, or that a normal form turns into it.
_ALIKE: Final = {
    "a": "\u0430\u03b1\u00e0\u0101\u00aa\U0001d41a",
    "b": "\u042c\u0184",
    "c": "\u0441\u03f2",
    "d": "\u0501\u217e",
    "e": "\u0435\u212e\u00e9",
    "h": "\u04bb",
    "i": "\u0456\u0131\u2170",
    "l": "\u04cf\u217c",
    "o": "\u043e\u03bf0",
    "p": "\u0440",
    "r": "\u0433",
    "s": "\u0455\u017f",
    "t": "\u03c4",
    "v": "\u03bd\u2174",
    "x": "\u0445\u2179",
    "1": "\u00b9\u0661l",
    "7": "\u0667",
}
#: Signs that have nothing in common, and nothing at all.
_APART: Final = (
    "\u0430",
    "\u0431",
    "\U0001f600",
    "\U0001d41a",
    "\ufffd",
    "?",
    "\u00e4",
    "\u20ac",
    "",
)
#: Two texts of which the second could be read as the first.
READ_AS: Final = (
    ("a&b", "a&amp;b"),
    ("a<b", "a&lt;b"),
    ("ada", "&#97;da"),
    ("ada", "%61da"),
    ("ada", "\\u0061da"),
    ("ada", "\\x61da"),
    ("a b", "a+b"),
    ("a b", "a%20b"),
    ("ada", "=61da"),
    ("ada", "YWRh"),
    ("1/2", "\u00bd"),
    ("ffi", "\ufb03"),
)


def alike(base: str) -> tuple[str, ...]:
    """Give ``base`` with one of its signs written in another writing."""
    found: dict[str, None] = {}
    for at, one in enumerate(base):
        others = _ALIKE.get(one.lower(), "")
        if one.isascii() and one.isalnum():
            others += chr(ord(one) + 0xFEE0)
        for other in others:
            found[f"{base[:at]}{other}{base[at + 1 :]}"] = None
    return tuple(found)


def foreign_pairs(base: str) -> tuple[tuple[str, str], ...]:
    """Give two texts that differ from each other in one foreign sign, at each place."""
    found: dict[tuple[str, str], None] = {}
    for at in range(len(base)):
        for first, second in combinations(_APART, 2):
            one = f"{base[:at]}{first}{base[at + 1 :]}"
            two = f"{base[:at]}{second}{base[at + 1 :]}"
            found[(one, two)] = None
    return tuple(found)
