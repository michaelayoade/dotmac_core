"""Two values are the same if class, value and form are."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta, timezone
from decimal import Decimal
from enum import Enum, EnumType, IntEnum
from fractions import Fraction
from functools import cached_property
from operator import eq
from types import GenericAlias
from typing import Annotated, Any, Literal, Optional, Union, override

import pytest
from fixed import gives, read, refuses

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared
from dotmac_core.declared import field as declare
from dotmac_core.doctype import define
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
)
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.same import is_same, is_same_type
from dotmac_core.schema import Member, Record, Schema
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


@dataclass(frozen=True)
class Quiet:
    """Doesn't show what it holds."""

    held: object = field(repr=False)


#: Equal, and in another order inside.
ONE_WAY, OTHER_WAY = frozenset([0, 8]), frozenset([8, 0])

#: More digits than Python is willing to show.
LONG = 5000

NOON = datetime(2026, 1, 1, 12, tzinfo=UTC)
LATER = timezone(timedelta(hours=1))


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (Decimal("1.0"), Decimal("1.00")),
        (0.0, -0.0),
        (0j, -0j),
        (1, True),
        (NOON, NOON.astimezone(LATER)),
        (time(1), time(1, fold=1)),
        (timezone(timedelta(hours=1), "WAT"), LATER),
        ("a", "b"),
        (Quiet(1), Quiet(held=True)),
    ],
    ids=repr,
)
def test_what_is_equal_may_be_something_else(one: object, other: object) -> None:
    claim = not gives(is_same, one, other)
    assert claim
    claim_2 = not gives(is_same, (one,), (other,))
    assert claim_2
    claim_3 = not gives(is_same, frozenset({one}), frozenset({other}))
    assert claim_3


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (Decimal("1.0"), Decimal("1.0")),
        (NOON, datetime(2026, 1, 1, 12, tzinfo=UTC)),
        (("a", (1,)), ("a", (int("1"),))),
        (float("nan"),) * 2,
        (10**LONG, 10**LONG),
        (ONE_WAY, OTHER_WAY),
        ((ONE_WAY,), (OTHER_WAY,)),
        (Quiet(ONE_WAY), Quiet(OTHER_WAY)),
    ],
    ids=lambda one: type(one).__name__,
)
def test_what_is_made_again_is_the_same(one: object, other: object) -> None:
    claim = gives(is_same, one, other)
    assert claim


def test_the_order_in_a_set_is_no_difference() -> None:
    claim = gives(repr, ONE_WAY)
    claim_2 = gives(repr, OTHER_WAY)
    assert claim != claim_2
    assert ONE_WAY == OTHER_WAY


@pytest.mark.parametrize("text", ["sNaN", "NaN", "-0", "1.50"])
def test_a_decimal_is_the_same_by_what_it_shows(text: str) -> None:
    """``sNaN`` can't be compared by Python at all."""
    claim = gives(is_same, Decimal(text), Decimal(text))
    assert claim
    claim_2 = not gives(is_same, Decimal(text), Decimal(1))
    assert claim_2
    claim_3 = not gives(is_same, Decimal(1), Decimal(text))
    assert claim_3


def _twins(*, hashed: bool) -> tuple[type[Record], type[Record]]:
    """Give two record classes that claim to be one another, and are shown alike."""

    class Meta(type(Record)):
        def __eq__(cls, other: object) -> bool:
            return isinstance(other, Meta)

        if hashed:

            def __hash__(cls) -> int:
                return id(cls)

    def make() -> type[Record]:
        def declared_twin() -> type:
            class Twin(Record, metaclass=Meta):
                name: Declared[str] = declare(gives(TextField, max_length=9))

            return Twin

        return gives(declared_twin)

    one, two = make(), make()
    assert one == two
    assert one is not two
    return one, two


class Box[T]:
    """Holds a type between brackets."""


#: A written type with a class somewhere inside it.
WRITTEN: tuple[Callable[[Any], object], ...] = (
    lambda x: x,
    lambda x: Box[x],
    lambda x: Ref[x],
    lambda x: x | None,
    lambda x: Optional[x],  # noqa: UP045 - the older spelling too
    lambda x: Union[x, int],  # noqa: UP007 - the older spelling too
    lambda x: Box[x] | None,
    lambda x: Box[Box[x]],
    lambda x: Box[Box[x] | None],
    lambda x: Box[list[Box[x] | None]] | None,
    lambda x: list[x],
    lambda x: list[x] | None,
    lambda x: tuple[x, ...],
    lambda x: tuple[int, x],
    lambda x: dict[str, Box[x]],
    lambda x: Callable[[x], int],
    lambda x: Callable[[int], x],
    lambda x: Annotated[x, "unit"],
    lambda x: Annotated[int, x],
    lambda x: Declared[Ref[x] | None],
    lambda x: (Box[x],),
    lambda x: [Box[x]],
)


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
@pytest.mark.parametrize("written", WRITTEN)
def test_a_class_in_a_written_type_is_itself_only(
    written: Callable[[Any], object], *, hashed: bool
) -> None:
    one, two = _twins(hashed=hashed)
    claim = gives(is_same_type, written(one), written(one))
    assert claim
    claim_2 = not gives(is_same_type, written(one), written(two))
    assert claim_2
    claim_3 = not gives(is_same_type, written(two), written(one))
    assert claim_3


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (int | None, Optional[int]),  # noqa: UP045 - the older spelling
        (int | str, str | int),
        (Box[int] | None, None | Box[int]),
        (Box["Later"], Box["Later"]),
        (tuple[int, ...], tuple[int, ...]),
        (Literal[1, 2], Literal[2, 1]),
        (Annotated[int, 1], Annotated[int, 1]),
        ((int,), (int,)),
    ],
)
def test_written_types_that_were_the_same_stay_so(one: object, other: object) -> None:
    assert one == other
    claim = gives(is_same_type, one, other)
    assert claim


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (int | None, int),
        (int | None, int | str),
        (int | str, int | str | None),
        (Box[int], Box[str]),
        (Box["Later"], Box["Other"]),
        (Box["int"], Box[int]),
        (tuple[int, int], tuple[int, ...]),
        (tuple[int], tuple[int, int]),
        (tuple[int], list[int]),
        (tuple[int], (int,)),
        (list[int], Box[int]),
        (tuple[*tuple[int]], tuple[tuple[int]]),
        (next(iter(tuple[int])), tuple[int]),
        (Literal[1], Literal[True]),
        (Annotated[int, 1], Annotated[int, 2]),
        (Annotated[int, 1], int),
        ((int,), (int, str)),
    ],
)
def test_written_types_that_differ_stay_so(one: object, other: object) -> None:
    claim = not gives(is_same_type, one, other)
    assert claim
    claim_2 = not gives(is_same_type, other, one)
    assert claim_2


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_classes_are_the_same_by_identity_only(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)
    claim = gives(is_same, (one,), (one,))
    assert claim
    claim_2 = not gives(is_same, one, two)
    assert claim_2
    claim_3 = not gives(is_same, (one,), (two,))
    assert claim_3
    first = gives(Member, "x", gives(Link, "s.a", Ref[one]))
    claim_4 = gives(is_same, first, gives(Member, "x", gives(Link, "s.a", Ref[one])))
    assert claim_4
    claim_5 = not gives(
        is_same, first, gives(Member, "x", gives(Link, "s.a", Ref[two]))
    )
    assert claim_5


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_link_is_not_declared_as_one_to_another_class(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)
    link = gives(Link, "s.a", Ref[two])

    def attempt() -> None:
        class Wrong(Record):
            x: Declared[Ref[one]] = declare(link)

    refused = refuses(DefinitionError, attempt)

    assert "must have its type written as" in refused.rule


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_schema_does_not_turn_a_link_to_another_class(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)

    def declared_row() -> type:
        class Row(Record):
            x: Declared[Ref[one]] = declare(gives(Link, "s.a", Ref[one]))

        return Row

    Row = gives(declared_row)  # noqa: N806

    made = gives(define, "s.row", 1, Row).doctype
    claim = gives(eq, made, gives(define, "s.row", 1, Row).doctype)
    assert claim
    claim_2 = gives(hash, made)
    claim_3 = gives(hash, gives(define, "s.row", 1, Row).doctype)
    assert claim_2 == claim_3
    other = gives(Schema, "Row", (gives(Member, "x", gives(Link, "s.a", Ref[two])),))
    refused = refuses(DefinitionError, define, "s.row", 1, Row, schema=other)
    assert str(refused) == "s.row: must have the schema of Row, extended"


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_kind_of_a_twin_class_can_be_hashed(*, hashed: bool) -> None:
    one, _ = _twins(hashed=hashed)
    made = gives(define, "s.one", 1, one).doctype
    claim = gives(hash, made)
    claim_2 = gives(hash, gives(define, "s.one", 1, one).doctype)
    assert claim == claim_2


def test_a_choice_that_can_be_null_needs_no_hash_of_its_class() -> None:
    class Unhashed(EnumType):  # noqa: PLW1641 - unhashed on purpose
        def __eq__(cls, other: object) -> bool:
            return cls is other

    class Colour(Enum, metaclass=Unhashed):
        RED = "red"

    def declared_row() -> type:
        class Row(Record):
            colour: Declared[Colour | None] = declare(
                gives(Nullable, gives(ChoiceField, choices=Colour)), default=None
            )

        return Row

    Row = gives(declared_row)  # noqa: N806

    assert Row().colour is None


def test_only_none_is_none_in_a_written_type() -> None:
    class Everything(type):
        def __eq__(cls, other: object) -> bool:
            return True

        def __hash__(cls) -> int:
            return id(cls)

    class Claims(metaclass=Everything):
        pass

    class Kind(FieldType[Box[Claims], str]):
        @override
        @property
        def value_type(self) -> type[object]:
            return Box

        @override
        def validate(self, value: object) -> Accepted[Box[Claims]] | Rejected[str]:
            return Rejected((type(value).__name__,))

    claim = read(Kind(), "written_type").__args__[0]
    assert claim is Claims


def test_parameters_as_a_list_are_not_parameters_as_a_tuple() -> None:
    # Python makes the second one, and calls them unequal too.
    other = GenericAlias(Callable, (int, str))
    claim = not gives(is_same_type, Callable[[int], str], other)
    assert claim
    claim_2 = not gives(is_same_type, other, Callable[[int], str])
    assert claim_2


def test_choices_of_twin_classes_differ_between_brackets() -> None:
    class Meta(EnumType):
        def __eq__(cls, other: object) -> bool:
            return isinstance(other, Meta)

        @override
        def __hash__(cls) -> int:
            return id(cls)

    def make() -> type[IntEnum]:
        class Number(IntEnum, metaclass=Meta):
            ONE = 1

        return Number

    one, two = make(), make()
    claim = gives(is_same_type, Literal[one.ONE], Literal[one.ONE])
    assert claim
    claim_2 = not gives(is_same_type, Literal[one.ONE], Literal[two.ONE])
    assert claim_2


def test_classes_that_say_what_stands_between_brackets_stay_two() -> None:
    class One:
        __origin__ = int

    class Two:
        __origin__ = int

    claim = not gives(is_same_type, One, Two)
    assert claim


class Price(Decimal):
    """Honest subclasses that are shown in their own way."""

    def __repr__(self) -> str:
        return "Price"


class Coded(int):
    code: str

    def __repr__(self) -> str:
        return read(self, "code")


def coded(code: str) -> Coded:
    one = Coded(1)
    one.code = code
    return one


def test_a_subclass_of_decimal_is_compared_by_its_value_too() -> None:
    claim = not gives(is_same, Price(1), Price(2))
    assert claim


def test_a_subclass_of_int_is_compared_by_what_it_shows() -> None:
    claim = not gives(is_same, coded("a"), coded("b"))
    assert claim


# Notes beside a type: Python's own ``==`` decides.


class Shown:
    """Is equal by its number, and shown by where it is."""

    def __init__(self, number: int) -> None:
        self.number = number

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Shown) and other.number == self.number

    @override
    def __hash__(self) -> int:
        return hash(self.number)


class Itself:
    """Is equal to itself only."""


@dataclass(frozen=True)
class Counted:
    """Keeps a result once it was asked for."""

    part: int = 1

    @cached_property
    def double(self) -> int:
        return 2 * self.part


class Numbers(list[int]):
    """A list of another class: its own ``==`` speaks for it."""


def used() -> Counted:
    note = Counted()
    assert note.double == 2
    return note


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        (lambda: Shown(1), lambda: Shown(1), True),
        (lambda: Shown(1), lambda: Shown(2), False),
        (used, Counted, True),
        (Itself, Itself, False),
        (lambda: Fraction(1, 2), lambda: Fraction(2, 4), True),
        (lambda: Fraction(1, 2), lambda: Fraction(1, 3), False),
        (lambda: range(0, 3, 2), lambda: range(0, 4, 2), True),
        (lambda: range(3), lambda: range(4), False),
        (lambda: [range(0, 3, 2)], lambda: [range(0, 4, 2)], True),
        (lambda: [Itself()], lambda: [Itself()], False),
        (lambda: Numbers([1]), lambda: Numbers([True]), True),
        (lambda: [1], lambda: [True], False),
        (lambda: str | None, lambda: Optional[str], True),  # noqa: UP045
    ],
)
def test_notes_beside_a_type_are_compared_by_python(
    one: Callable[[], object], other: Callable[[], object], *, same: bool
) -> None:
    first, second = one(), other()
    for _ in range(2):
        claim_1_8 = gives(is_same_type, Annotated[int, first], Annotated[int, second])
        assert claim_1_8 is same
        claim_2_8 = gives(is_same_type, Annotated[int, one()], Annotated[int, other()])
        assert claim_2_8 is same
        for number in range(300):  # until Python has forgotten them
            Annotated[int, f"forgotten {number}"]
