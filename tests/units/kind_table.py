"""Kinds of an author whose answers come from a table, for the tests of D-125.

They take an ``int`` and a ``str`` alike, whatever they say.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, cast, final, override

from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, Field, FieldType, Rejected
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

#: What the author's table answers; the last answer of a list stays.
SAYS: Final[dict[str, list[object]]] = {}

ASKED: Final[list[str]] = []

#: What a program does while its kind is asked about null; each once.
MEANWHILE: Final[list[Callable[[], object]]] = []

#: The entry is gone, and the property raises; or somebody presses Ctrl-C.
GONE: Final = object()

STOP: Final = object()

#: Each question, and what is answered unless a test says otherwise.
START: Final[dict[str, object]] = {
    "of": int,
    "written": int,
    "basic": None,
    "null": False,
}


def change(what: str, *answers: object) -> None:
    SAYS[what] = list(answers)


def reset() -> None:
    """Set the table as it starts, and forget what was asked."""
    for what, answer in START.items():
        change(what, answer)
    ASKED.clear()
    MEANWHILE.clear()


def told(what: str) -> object:
    ASKED.append(what)
    answers = SAYS[what]
    answer = answers.pop(0) if len(answers) > 1 else answers[0]
    if answer is GONE:
        raise KeyError(what)
    if answer is STOP:
        raise KeyboardInterrupt
    return answer


@dataclass(frozen=True)
class Told(FieldType[object, str]):
    """A kind of an author whose answers come from a table."""

    longest: int = 0

    @property
    @override
    def value_type(self) -> type[object]:
        return cast("type[object]", told("of"))

    @property
    @override
    def basic(self) -> Field[object, str]:
        return cast("Field[object, str]", told("basic") or self)

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[str]:
        if value is None:
            if MEANWHILE:
                MEANWHILE.pop()()
            null = told("null")
            if type(null) is int:  # it has come to turn null into a value
                return Accepted(null)
            return Accepted(value) if null else Rejected(("no null",))
        if type(value) in (int, str):
            return Accepted(value)
        return Rejected(("another",))


@dataclass(frozen=True)
class Writes(Told):
    """One that says its written type too."""

    @property
    @override
    def written_type(self) -> type[object]:
        return cast("type[object]", told("written"))


@final
@dataclass(frozen=True)
class Around(FieldType[object, str]):
    """A kind of an author that hands on what another one says."""

    inner: FieldType[object, str]

    @property
    @override
    def value_type(self) -> type[object]:
        return self.inner.value_type

    @property
    @override
    def written_type(self) -> type[object]:
        return self.inner.written_type

    @property
    @override
    def basic(self) -> Field[object, object]:
        return self.inner.basic

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[str]:
        return self.inner.validate(value)


Road = Callable[[FieldType[object, str]], FieldType[object, object]]

ROADS: Final[dict[str, Road]] = {
    "plain": lambda kind: cast("FieldType[object, object]", kind),
    "nullable": lambda kind: cast("FieldType[object, object]", Nullable(kind)),
    "around": lambda kind: cast("FieldType[object, object]", Around(kind)),
}


def declared(kind: FieldType[object, object]) -> type[Record]:
    if type(kind) is Nullable:

        class Optional(Record):
            a: Declared[int | None] = field(cast("FieldType[int | None, str]", kind))

        return Optional

    class Made(Record):
        a: Declared[int] = field(cast("FieldType[int, str]", kind))

    return Made


#: Each of the four answers, before and after; the road the kind goes.
UNLIKE: Final[dict[str, tuple[type[Told], str, object, object]]] = {
    "value_type": (Told, "of", int, str),
    "written_type": (Writes, "written", int, int),
    "basic": (Told, "basic", None, TextField(max_length=3)),
    "null": (Told, "null", False, True),
}


def before_and_after(which: str) -> tuple[type[Record], type[Record]]:
    """Declare one class before its kind says something else, and one after."""
    if which == "brackets":
        change("of", tuple)
        change("written", tuple[int, int])
        made_of, what, later = Writes, "written", tuple[int, str]
    else:
        made_of, what, _, later = UNLIKE[which]
    kind = made_of()
    # How each is written: before, and after.
    first, second = {
        "value_type": (int, str),
        "basic": (int, int),
        "null": (int, int | None),
        "brackets": (tuple[int, int], tuple[int, str]),
    }[which]

    def build(written: object) -> type[Record]:
        class Made(Record):
            a: Declared[written] = field(cast("FieldType[int, str]", kind))  # type: ignore[valid-type]

        return Made

    before = gives(build, first)
    change(what, later)
    after = gives(build, second)
    return before, after
