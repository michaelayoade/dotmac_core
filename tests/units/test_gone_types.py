"""A written type that holds something gone says no type, so it is refused.

Something can be gone between the brackets when the type is made, or go later.
Every entrance that reads a written type is tried with each position.
"""

import re
import typing
import weakref
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache, partial
from operator import eq
from types import GenericAlias
from typing import Annotated, override

import pytest
from fixed import gives, refuses

from dotmac_core.conformance import problems
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Absence,
    DefinitionError,
    FieldType,
    absence,
    needs_brackets,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import Kinds, KindWithSettings, ReadyKind
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record, check_kind
from dotmac_core.text_field import TextField
from dotmac_core.values import Value, Values


class Thing:
    """Something that can go away."""


@cache
def nothing_class() -> type[Record]:
    class Nothing(Record):
        part: Declared[int] = field(IntegerField())

    return Nothing


type Shape = Callable[[object], object]

#: What holds the thing, and the class of its values.
SHAPES: dict[str, tuple[Shape, type[object]]] = {
    "tuple": (lambda held: tuple[held], tuple),
    "second": (lambda held: tuple[int, held], tuple),
    "frozenset": (lambda held: frozenset[held], frozenset),
    "nested": (lambda held: tuple[frozenset[held]], tuple),
    "annotated": (lambda held: tuple[Annotated[tuple[held], "x"]], tuple),
    "typing": (lambda held: typing.Tuple[held], tuple),  # noqa: UP006
    "nested beside null": (
        lambda held: tuple[GenericAlias(tuple, (held,)) | None],
        tuple,
    ),
}
# Python's own typing reads what it holds when it is made, so it must still be there.
MADE_WHEN_GONE = ("tuple", "second", "frozenset", "nested", "nested beside null")
CASES = [(shape, "gone") for shape in MADE_WHEN_GONE]
CASES += [(shape, "goes later") for shape in SHAPES]
CASES += [(shape, "read before it goes") for shape in SHAPES]


def made(shape: str, when: str) -> tuple[object, type[object]]:
    """Give a written type whose thing is gone, and the class of its values."""
    holds, value_type = SHAPES[shape]
    thing = Thing()
    held = weakref.proxy(thing)
    if when == "gone":
        del thing
        return holds(held), value_type
    written = holds(held)
    if when == "read before it goes":  # Python keeps what it has read once
        getattr(written, "__parameters__", None)
    del thing
    return written, value_type


def kind_of(written: object, value_type: type[object]) -> FieldType[object, Absence]:
    @dataclass(frozen=True)
    class Written(FieldType[object, Absence]):
        @property
        @override
        def value_type(self) -> type[object]:
            return value_type

        @property
        @override
        def written_type(self) -> type[object]:
            return written

        @override
        def validate(self, value: object) -> object:
            return absence(value)

    return Written()


def refused(entrance: Callable[[], object]) -> str:
    error = refuses(DefinitionError, entrance)
    return str(error)


def record(kind: FieldType[object, Absence]) -> None:
    class Row(Record):
        x: Declared[int] = field(kind)


def record_with_null(kind: FieldType[object, Absence]) -> None:
    class Row(Record):
        x: Declared[int | None] = field(gives(Nullable, kind))


type Entrance = Callable[[FieldType[object, Absence]], Callable[[], object]]

#: Each entrance, and the name that its refusal begins with.
ENTRANCES: dict[str, tuple[Entrance, str]] = {
    "Member": (lambda kind: partial(Member, "x", kind), "x"),
    "Record": (lambda kind: partial(record, kind), "x"),
    "Record with null": (lambda kind: partial(record_with_null, kind), "field"),
    "check_kind": (lambda kind: partial(check_kind, "x", kind), "x"),
    "ReadyKind": (lambda kind: partial(ReadyKind, "a.b", kind), "a.b"),
    "KindWithSettings": (
        lambda kind: partial(
            gives(KindWithSettings, "a.b", gives(nothing_class), lambda _: kind).build,
            {"part": 1},
            null=False,
        ),
        "a.b",
    ),
    "Kinds": (
        lambda kind: partial(
            gives(
                Kinds,
                (gives(KindWithSettings, "a.b", gives(nothing_class), lambda _: kind),),
            ).build,
            "a.b",
            {"part": 1},
        ),
        "a.b",
    ),
}


@pytest.mark.parametrize(("shape", "when"), CASES)
@pytest.mark.parametrize("entrance", ENTRANCES)
def test_a_type_holding_something_gone_is_refused(
    entrance: str, shape: str, when: str
) -> None:
    enter, _name = ENTRANCES[entrance]
    kind = kind_of(*made(shape, when))
    entrance_call = enter(kind)
    assert refused(entrance_call).endswith(": must be written as its own type")


@pytest.mark.parametrize(("shape", "when"), CASES)
def test_problems_says_so(shape: str, when: str) -> None:
    said = gives(problems, kind_of(*made(shape, when)), good=(), wrong=())
    claim = gives(eq, said, ("value: must be written as its own type",))
    assert claim


@pytest.mark.parametrize(("shape", "when"), CASES)
def test_a_value_is_not_read_as_such_a_type(shape: str, when: str) -> None:
    written, value_type = made(shape, when)
    values = gives(Values, (gives(Value, "x", value_type(), True),))  # noqa: FBT003
    refused = refuses(TypeError, values.read, "x", written)
    words = str(refused)
    claim_found = re.search("doesn't say what is inside", words)
    assert claim_found


#: What a kind may say between ``FieldType[...]``, null beside it too.
INHERITED: dict[str, Shape] = {
    "itself": lambda held: held,
    "tuple": lambda held: tuple[held],
    "beside null": lambda held: GenericAlias(tuple, (held,)) | None,
}


@pytest.mark.parametrize("shape", INHERITED)
def test_an_inherited_written_type_that_goes_later_is_refused(shape: str) -> None:
    thing = Thing()
    written = INHERITED[shape](weakref.proxy(thing))
    value_type = str if shape == "itself" else tuple

    @dataclass(frozen=True)
    class Inherits(FieldType[written, Absence]):
        @property
        @override
        def value_type(self) -> type[object]:
            return value_type

        @override
        def validate(self, value: object) -> object:
            return absence(value)

    del thing
    inherits = Inherits()
    claim = refused(partial(Member, "x", inherits))
    assert claim == ("x: must be written as its own type")


def test_a_proxy_for_a_class_of_python_says_no_type() -> None:
    kind = kind_of(weakref.proxy(GenericAlias), tuple)
    claim = refused(partial(Member, "x", kind))
    assert claim == "x: must be written as its own type"


def test_what_is_still_there_is_judged_as_before() -> None:
    for written, value_type in (
        (tuple[int, ...], tuple),
        (frozenset[tuple[int, str]], frozenset),
        (tuple[Annotated[int, Thing()], int], tuple),
    ):
        gives(check_kind, "x", kind_of(written, value_type))


class Counting:
    """A part that says how often it was read."""

    def __init__(self) -> None:
        self.reads = 0

    @property
    def __args__(self) -> tuple[object, ...]:
        self.reads += 1
        return ()


def test_a_part_that_stands_in_many_places_is_read_once() -> None:
    part = Counting()
    claim = not gives(
        needs_brackets, GenericAlias(tuple, (part, GenericAlias(list, (part,))))
    )
    assert claim
    assert part.reads == 1


def test_the_declarations_of_the_entrances_take_an_honest_kind() -> None:
    kind = gives(TextField, max_length=9)
    claim = str(refuses(DefinitionError, record, kind))
    assert "must have its type written as" in claim
    claim_2 = str(refuses(DefinitionError, record_with_null, kind))
    assert "must have its type written as" in claim_2
