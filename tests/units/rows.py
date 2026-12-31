"""One shape for the public calls of a row: its table is written from its paper.

A row's table (``row_*.py``) gives ``MODULE``, ``MEMBERS``, ``HOW``, ``world`` and
``right``; the questions in ``test_rows.py`` are the same for every row.
"""

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from fixed import gives, namesake, said

from dotmac_core.fields import Accepted, FieldType, absence

#: A parameter as ``HOW`` writes it: ``name`` by place or by name, ``/name`` by place
#: only, ``*name`` by name only; ``=`` after it, if it may be left out.
MARKS = {
    inspect.Parameter.POSITIONAL_ONLY: "/",
    inspect.Parameter.POSITIONAL_OR_KEYWORD: "",
    inspect.Parameter.KEYWORD_ONLY: "*",
    inspect.Parameter.VAR_POSITIONAL: "**args:",
    inspect.Parameter.VAR_KEYWORD: "**kwargs:",
}


def how(call: Callable[..., object]) -> str:
    """Write the signature of a call as the tables do."""
    return " ".join(
        MARKS[one.kind] + one.name + ("" if one.default is one.empty else "=")
        for one in inspect.signature(call).parameters.values()
    )


def public(module: object) -> dict[str, set[str]]:
    """Each class and function that the module makes public, with its members."""
    return {
        name: {
            one
            for one in (vars(value) if isinstance(value, type) else ())
            if not one.startswith("_") or one == "__getitem__"
        }
        for name, value in vars(module).items()
        if not name.startswith("_")
        and getattr(value, "__module__", None) == module.__name__
    }


# What looks like a right one, by the type that is asked: one thing is wrong in each.
class Text(str):
    """A class of text of one's own."""

    __slots__ = ()


def like_text(good: str) -> dict[str, object]:
    """Near ``good``; the parts are those at a point, else the halves."""
    first, point, last = good.partition(".")
    if not point:
        first, last = good[: len(good) // 2], good[len(good) // 2 :]
    return {
        "bytes": good.encode(),
        "subclass": Text(good),
        "space before": f" {good}",
        "space after": f"{good} ",
        "line end": f"{good}\n",
        "accent after": f"{good}é",
        "accent before": f"é{good}",
        "first part": first,
        "last part": last,
        "empty": "",
    }


def like_object(
    good: object, *, wrapper: object, key: object, equal: object
) -> dict[str, object]:
    """Near ``good``; the row says what wraps it, names it and equals it."""
    held = {
        name: getattr(good, name)
        for name in dir(good)
        if not name.startswith("__") and not callable(getattr(good, name))
    }
    return {
        "wrapper": wrapper,
        "key": key,
        "namesake": namesake(type(good)),
        "equal": equal,
        "stand-in": type("Stand", (), held)(),
        "class": type(good),
        "null": None,
    }


def like_tuple(good: object, bad: dict[str, object]) -> dict[str, object]:
    """A list, one element alone, and each bad element first and last."""
    near: dict[str, object] = {"list": [good], "alone": good}
    for name, one in bad.items():
        near[f"{name} first"] = (one, good)
        near[f"{name} last"] = (good, one)
    return near


def answered(call: Callable[..., object], **given: object) -> str:
    """What a call says where a fault is raised; ``made`` if none is."""
    return said(call, **given)


ASKED: list[str] = []


@dataclass(frozen=True, repr=False)
class Listening(FieldType[int, object]):
    """A kind from outside that notes each question it is asked."""

    @property
    @override
    def value_type(self) -> type[int]:
        ASKED.append("value_type")
        return int

    @override
    def validate(self, value: object) -> object:
        ASKED.append("validate")
        return Accepted(value) if type(value) is int else absence(value)

    @override
    def __repr__(self) -> str:
        ASKED.append("repr")
        return "Listening()"


def heard(calls: dict[str, Callable[[], object]]) -> dict[str, list[str]]:
    """What each operation asks of the kind."""
    questions = {}
    for name, call in calls.items():
        ASKED.clear()
        gives(call)
        questions[name] = list(ASKED)
    return questions
