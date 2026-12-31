"""A wrong definition gives ``DefinitionError``, whatever stands in the wrong place.

Some objects fail when they are only asked what they are: a proxy for something
that is gone, or a stand-in that names another class.
"""

import weakref
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, EnumType
from functools import cache
from operator import eq
from typing import Annotated, override

import pytest
from fixed import gives, read, refuses

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.description import Constraint
from dotmac_core.fields import Absence, DefinitionError, FieldType, absence
from dotmac_core.kinds import Kinds, ReadyKind
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, check_kind
from dotmac_core.text_field import TextField


@cache
def the_name() -> object:
    return TextField(max_length=9)


class Thing:
    """Something that can go away."""


def gone() -> object:
    return weakref.proxy(Thing())


class Raises:
    """Fails when it is asked for its class."""

    @property
    @override
    def __class__(self) -> type:
        raise RuntimeError


def says(kind: type) -> object:
    """Give an object that names a class that isn't its own."""

    class Liar:
        @property
        @override
        def __class__(self) -> type:
            return kind

    return Liar()


@pytest.mark.parametrize("make", [gone, Raises, lambda: says(ReadyKind)])
def test_a_wrong_object_among_the_kinds_is_refused(
    make: Callable[[], object],
) -> None:
    wrong = make()
    refused = refuses(DefinitionError, Kinds, (wrong,))
    assert str(refused) == "kinds: must be a tuple of kinds"


@pytest.mark.parametrize("make", [gone, Raises, lambda: says(EnumType)])
def test_a_wrong_object_as_choices_is_refused(make: Callable[[], object]) -> None:
    given = ChoiceField[Enum]
    wrong = make()
    refused = refuses(DefinitionError, given, choices=wrong)
    assert str(refused) == "choices: must be an enumeration with choices"


@pytest.mark.parametrize(
    "make",
    [
        gone,
        Raises,
        lambda: says(str),
        lambda: Declared[gone()],
        lambda: Declared[Annotated[str, gone()]],
    ],
)
def test_a_wrong_object_as_a_written_type_is_refused(
    make: Callable[[], object],
) -> None:
    NAME = gives(the_name)  # noqa: N806
    written = make()

    def attempt() -> None:
        class Wrong(Record):
            x: written = field(NAME)

    refused = refuses(DefinitionError, attempt)

    assert str(refused) == "x: must have its type written as Declared[str]"


@cache
def the_optional_name() -> object:
    NAME = gives(the_name)  # noqa: N806
    return Nullable(NAME)


def test_a_gone_object_beside_null_is_refused() -> None:
    OPTIONAL_NAME = gives(the_optional_name)  # noqa: N806
    written = Declared[gone()]

    def attempt() -> None:
        class Wrong(Record):
            x: written = field(OPTIONAL_NAME)

    refused = refuses(DefinitionError, attempt)

    assert str(refused) == "x: must have its type written as Declared[str | None]"


class Mute:
    """Fails when it is asked for its text."""

    @override
    def __repr__(self) -> str:
        raise RuntimeError


def written_as(said: object) -> FieldType[object, Absence]:
    """Give a kind whose written type is the one given."""

    @dataclass(frozen=True)
    class Written(FieldType[object, Absence]):
        @property
        @override
        def value_type(self) -> type[object]:
            return getattr(said, "__origin__", int)

        @property
        @override
        def written_type(self) -> type[object]:
            return said

        @override
        def validate(self, value: object) -> object:
            return absence(value)

    return Written()


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        (tuple[Annotated[int, 10**5000], int], "tuple[...]"),
        (tuple[Annotated[int, Mute()], int], "tuple[...]"),
        (Annotated[int, 10**5000], "int[...]"),
        (tuple[int, str], "tuple[int, str]"),
    ],
)
def test_the_message_comes_out_whatever_the_written_type_holds(
    written: object, shown: str
) -> None:
    kind = written_as(written)

    def attempt() -> None:
        class Wrong(Record):
            x: Declared[bytes] = field(kind)

    refused = refuses(DefinitionError, attempt)

    assert str(refused) == f"x: must have its type written as Declared[{shown}]"


# What is gone can also stand on a class, beside the values. What is on the class is
# no part of a value; what is on a choice is, and has to be fixed.


def test_something_gone_on_the_class_of_choices_is_not_looked_at() -> None:
    class Choice(Enum):
        A = 1

    Choice.extra = gone()
    Choice.A.extra = 2
    claim = read(gives(ChoiceField, choices=Choice), "value_type")
    assert claim is Choice


def test_something_gone_on_a_choice_is_refused() -> None:
    class Choice(Enum):
        A = 1

    Choice.A.extra = gone()
    refused = refuses(DefinitionError, ChoiceField, choices=Choice)
    assert str(refused) == "choices: must hold only what can't change"


@dataclass(frozen=True)
class Plain:
    part: int = 1


@dataclass(frozen=True, slots=True)
class Slotted:
    part: int = 1


def holding(kind: type[object]) -> type[object]:
    """Give a copy of the class that has something gone on it."""

    @dataclass(frozen=True, slots="__slots__" in vars(kind))
    class Holds:
        part: int = 1

    Holds.extra = gone()
    return Holds


@pytest.mark.parametrize("kind", [Plain, Slotted])
def test_something_gone_on_the_class_of_a_setting_is_not_looked_at(
    kind: type[object],
) -> None:
    value = holding(kind)()
    claim = gives(Constraint, "a", value).value
    assert claim is value


def values_of_class(held: type[object]) -> FieldType[object, Absence]:
    """Give a kind whose values are of the class."""

    @dataclass(frozen=True)
    class Held(FieldType[object, Absence]):
        @property
        @override
        def value_type(self) -> type[object]:
            return held

        @override
        def validate(self, value: object) -> object:
            return absence(value)

    return Held()


@pytest.mark.parametrize("kind", [Plain, Slotted])
def test_something_gone_on_the_class_of_values_is_not_looked_at(
    kind: type[object],
) -> None:
    gives(check_kind, "x", values_of_class(holding(kind)))


def test_something_gone_on_a_base_with_slots_is_not_looked_at() -> None:
    class Base:
        __slots__ = ("kept",)

    Base.extra = gone()

    @dataclass(frozen=True)
    class Value(Base):
        part: int = 1

    claim = gives(eq, gives(Constraint, "a", Value()).value, Value())
    assert claim
