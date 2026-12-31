"""Every near form of a text and of an ID, and the places that take one (D-102).

The places are read from the classes themselves, so that a new text of ``actor.py`` or
``context.py`` can't be left out: each place found must stand in the row's table.
"""

import dataclasses
import inspect
import re
import unicodedata
from collections.abc import Callable
from typing import Final
from uuid import UUID

from fixed import anew, gives, read

from dotmac_core.record import Record
from dotmac_core.schema import schema_of


class Text(str):
    """A text of another class."""

    __slots__ = ()


class Number(UUID):
    """An ID of another class."""


def _around(mark: str) -> dict[str, Callable[[str], str]]:
    return {
        "before": lambda text: f"{mark}{text}",
        "after": lambda text: f"{text}{mark}",
        "inside": lambda text: f"{text[:2]}{mark}{text[2:]}",
    }


#: The near forms of a text. ``base`` has no space and one composed letter or none.
FORMS: Final[dict[str, Callable[[str], object]]] = {
    **{f"space {at}": one for at, one in _around(" ").items()},
    **{f"tab {at}": one for at, one in _around("\t").items()},
    **{f"line end {at}": one for at, one in _around("\n").items()},
    **{f"invisible {at}": one for at, one in _around("\u200b").items()},
    "other case": str.swapcase,
    "full width": lambda text: chr(ord(text[0]) + 0xFEE0) + text[1:],
    "composed": lambda text: f"{text}\u00e9",
    "decomposed": lambda text: f"{text}e\u0301",
    "empty": lambda _: "",
    "another class": Text,
    "bytes": str.encode,
}
#: One line of text takes these as they are, and compares them exactly (K11a; K01.1).
TAKEN_BY_A_LINE: Final = frozenset(
    name
    for name in FORMS
    if name.startswith(("space", "invisible"))
    or name in ("other case", "full width", "composed", "decomposed")
)
#: A name is ASCII letters, digits and ``_`` (K04): only the case may differ.
TAKEN_AS_A_NAME: Final = frozenset({"other case"})


def like_text(base: str) -> dict[str, object]:
    """Give each near form, and an equal text made apart."""
    made = {name: form(base) for name, form in FORMS.items()}
    made["equal"] = anew(base)
    return made


def like_key(base: str) -> dict[str, object]:
    """Near a DocType's key: the whole of it, and each of its two names."""
    owner, _, name = base.partition(".")
    made = like_text(base)
    for form, near in FORMS.items():
        if form not in ("another class", "bytes"):
            made[f"owner: {form}"] = f"{near(owner)}.{name}"
            made[f"name: {form}"] = f"{owner}.{near(name)}"
    return made


def key_taken(form: str) -> bool:
    return form.rpartition(": ")[2] in TAKEN_AS_A_NAME


def like_id(base: UUID) -> dict[str, object]:
    """Give each near form of an ID; only an exact ``UUID`` is one (K06b)."""
    number = base.int
    return {
        "text": str(base),
        "text with a space": f" {base}",
        "text with a line end": f"{base}\n",
        "text in capitals": str(base).upper(),
        "bytes": base.bytes,
        "number": number,
        "none": None,
        "another class": gives(Number, int=number),
        "last bit": gives(UUID, int=number ^ 1),
        "first bit": gives(UUID, int=number ^ (1 << 127)),
        "equal": gives(UUID, int=number),
    }


#: The forms of an ID that are another ID; "equal" is the same; no other is one.
OTHER_IDS: Final = frozenset({"last bit", "first bit"})


#: Every ASCII character, and others that a fold, a trim or a look-alike would take.
ODD: Final = (
    *(chr(number) for number in range(128)),
    *"\x85\xa0\xad\xe9\u0130\u0301\u0660\u200b\u200c\u200d",
    *"\u2010\u2013\u2028\u2029\u202e\u2060\u212a\u3000\ud800\ufeff\uff0e\uff10",
)
NAME: Final = re.compile(r"[A-Za-z][A-Za-z0-9_]*", re.ASCII)
KEY: Final = re.compile(r"[A-Za-z][A-Za-z0-9_]*\.[A-Za-z][A-Za-z0-9_]*", re.ASCII)


def neighbours(base: str) -> tuple[str, ...]:
    """Give every text one character added, replaced or removed away from ``base``."""
    found: dict[str, None] = {}
    for at in range(len(base) + 1):
        start, end = base[:at], base[at:]
        for one in ODD:
            found[f"{start}{one}{end}"] = None
            if end:
                found[f"{start}{one}{end[1:]}"] = None
        if end:
            found[f"{start}{end[1:]}"] = None
    found.pop(base, None)
    return tuple(found)


def is_line(text: str) -> bool:
    """One line of at most 512 characters that isn't blank (K01.1, K11a)."""
    categories = {unicodedata.category(one) for one in text}
    broken = categories & {"Cc", "Cs", "Zl", "Zp"}
    return bool(text.strip()) and len(text) <= 512 and not broken


def places(module: object) -> set[str]:
    """Give every part of a class and every argument of a public call of a module."""
    found: set[str] = set()
    for name, one in vars(module).items():
        if name.startswith("_") or not isinstance(one, type):
            continue
        if one.__module__ != read(module, "__name__"):
            continue
        made_fields = dataclasses.is_dataclass(one)
        if made_fields:
            found |= {
                f"{name}.{part.name}"
                for part in gives(dataclasses.fields, one)
                if not part.name.startswith("_")
            }
        if issubclass(one, Record):
            members = read(gives(schema_of, one), "members")
            found |= {f"{name}.{read(part, 'name')}" for part in members}  # type: ignore[attr-defined]
        found |= _of_the_calls(name, one, made_fields=made_fields)
    return found


def _of_the_calls(name: str, one: type, *, made_fields: bool) -> set[str]:
    found: set[str] = set()
    for attribute, part in vars(one).items():
        # A constructor that ``dataclass`` wrote takes the fields, which are told.
        written = attribute == "__init__" and (
            not made_fields or part.__code__.co_filename != "<string>"
        )
        if attribute.startswith("_") and not written:
            continue
        if isinstance(part, property):
            found.add(f"{name}.{attribute}")
        elif inspect.isfunction(part):
            taken = list(gives(inspect.signature, part).parameters)[1:]
            found |= {f"{name}.{attribute}({argument})" for argument in taken}
    return found
