"""Two values are the same if class, value and form are."""

from collections.abc import Callable
from dataclasses import InitVar, dataclass, field
from datetime import UTC, datetime, time, timedelta, timezone
from decimal import Decimal
from enum import Enum, EnumType, IntEnum
from fractions import Fraction
from types import GenericAlias
from typing import Annotated, Any, Literal, NamedTuple, Optional, Union, override
from uuid import UUID

import pytest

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
    assert not is_same(one, other)
    assert not is_same((one,), (other,))
    assert not is_same(frozenset({one}), frozenset({other}))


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
    assert is_same(one, other)


def test_the_order_in_a_set_is_no_difference() -> None:
    assert repr(ONE_WAY) != repr(OTHER_WAY)
    assert ONE_WAY == OTHER_WAY


@pytest.mark.parametrize("text", ["sNaN", "NaN", "-0", "1.50"])
def test_a_decimal_is_the_same_by_what_it_shows(text: str) -> None:
    """``sNaN`` can't be compared by Python at all."""
    assert is_same(Decimal(text), Decimal(text))
    assert not is_same(Decimal(text), Decimal(1))
    assert not is_same(Decimal(1), Decimal(text))


def _twins(*, hashed: bool) -> tuple[type[Record], type[Record]]:
    """Give two record classes that claim to be one another, and are shown alike."""

    class Meta(type(Record)):
        def __eq__(cls, other: object) -> bool:
            return isinstance(other, Meta)

        if hashed:

            def __hash__(cls) -> int:
                return id(cls)

    def make() -> type[Record]:
        class Twin(Record, metaclass=Meta):
            name: Declared[str] = declare(TextField(max_length=9))

        return Twin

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
    assert is_same_type(written(one), written(one))
    assert not is_same_type(written(one), written(two))
    assert not is_same_type(written(two), written(one))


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
    assert is_same_type(one, other)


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
    assert not is_same_type(one, other)
    assert not is_same_type(other, one)


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_classes_are_the_same_by_identity_only(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)
    assert is_same((one,), (one,))
    assert not is_same(one, two)
    assert not is_same((one,), (two,))
    first = Member("x", Link("s.a", Ref[one]))
    assert is_same(first, Member("x", Link("s.a", Ref[one])))
    assert not is_same(first, Member("x", Link("s.a", Ref[two])))


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_link_is_not_declared_as_one_to_another_class(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)
    with pytest.raises(DefinitionError) as refused:

        class Wrong(Record):
            x: Declared[Ref[one]] = declare(Link("s.a", Ref[two]))

    assert "must have its type written as" in refused.value.rule


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_schema_does_not_turn_a_link_to_another_class(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)

    class Row(Record):
        x: Declared[Ref[one]] = declare(Link("s.a", Ref[one]))

    made = define("s.row", 1, Row).doctype
    assert made == define("s.row", 1, Row).doctype
    assert hash(made) == hash(define("s.row", 1, Row).doctype)
    other = Schema("Row", (Member("x", Link("s.a", Ref[two])),))
    with pytest.raises(DefinitionError) as refused:
        define("s.row", 1, Row, schema=other)
    assert str(refused.value) == "s.row: must have the schema of Row, extended"


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_kind_of_a_twin_class_can_be_hashed(*, hashed: bool) -> None:
    one, _ = _twins(hashed=hashed)
    made = define("s.one", 1, one).doctype
    assert hash(made) == hash(define("s.one", 1, one).doctype)


def test_a_choice_that_can_be_null_needs_no_hash_of_its_class() -> None:
    class Unhashed(EnumType):  # noqa: PLW1641 - unhashed on purpose
        def __eq__(cls, other: object) -> bool:
            return cls is other

    class Colour(Enum, metaclass=Unhashed):
        RED = "red"

    class Row(Record):
        colour: Declared[Colour | None] = declare(
            Nullable(ChoiceField(choices=Colour)), default=None
        )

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
        @property
        def value_type(self) -> type[object]:
            return Box

        def validate(self, value: object) -> Accepted[Box[Claims]] | Rejected[str]:
            return Rejected((type(value).__name__,))

    assert Kind().written_type.__args__[0] is Claims


def test_parameters_as_a_list_are_not_parameters_as_a_tuple() -> None:
    # Python makes the second one, and calls them unequal too.
    other = GenericAlias(Callable, (int, str))
    assert not is_same_type(Callable[[int], str], other)
    assert not is_same_type(other, Callable[[int], str])


@dataclass(frozen=True)
class Tag:
    """A note beside a type."""

    part: object


#: A note with a class somewhere inside it.
NOTES: tuple[Callable[[Any], object], ...] = (
    Tag,
    lambda x: Tag(Box[x]),
    lambda x: Tag(x | None),
    lambda x: Tag((x,)),
    lambda x: Tag([x]),
    lambda x: Tag({x}),
    lambda x: Tag(frozenset([x])),
    lambda x: {"one": [Tag(x)]},
    lambda x: (1, {"one": x}),
)


@pytest.mark.parametrize("note", NOTES)
def test_a_class_in_a_note_beside_a_type_is_itself_only(
    note: Callable[[Any], object],
) -> None:
    one, two = _twins(hashed=True)
    assert is_same_type(Annotated[int, note(one)], Annotated[int, note(one)])
    assert not is_same_type(Annotated[int, note(one)], Annotated[int, note(two)])


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ([1], [1, 2]),
        ({"one": 1}, {"other": 1}),
        ({"one": 1}, {"one": 2}),
        ({1}, {2}),
        ({1: "a"}, {True: "a"}),
    ],
)
def test_notes_that_hold_other_things_differ(one: object, other: object) -> None:
    assert not is_same_type(Annotated[int, Tag(one)], Annotated[int, Tag(other)])


def test_notes_with_the_names_in_another_order_are_the_same() -> None:
    one = Annotated[int, Tag({"a": 1, "b": 2})]
    assert is_same_type(one, Annotated[int, Tag({"b": 2, "a": 1})])


def test_notes_that_hold_themselves_are_compared_to_an_end() -> None:
    one: list[object] = []
    one.append(one)
    other: list[object] = []
    other.append(other)
    assert is_same_type(Annotated[int, Tag(one)], Annotated[int, Tag(other)])


class Opaque:
    """Calls every one of its class equal, is shown like it, and can change."""

    def __init__(self) -> None:
        self.held: list[object] = []

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Opaque)

    @override
    def __hash__(self) -> int:  # its own, or Python gives the alias it remembers
        return id(self)

    @override
    def __repr__(self) -> str:
        return "Opaque()"


class Pair(NamedTuple):
    one: int
    two: int


def forget() -> None:
    """Write so many other brackets that Python forgets the earlier ones."""
    for number in range(300):
        Annotated[int, f"forgotten {number}"]


#: Makes a note that nobody can look into, anew each time.
CLOSED: tuple[Callable[[], object], ...] = (
    lambda: range(3),
    lambda: Fraction(1, 2),
    lambda: Pair(1, 2),
    Opaque,
    lambda: UUID(int=1, is_safe=[]),
)


@pytest.mark.parametrize("make", CLOSED)
def test_a_note_that_cannot_be_looked_into_is_compared_by_python(
    make: Callable[[], object],
) -> None:
    for _ in range(2):  # and the answer doesn't hang on what Python remembers
        assert is_same_type(Annotated[int, make()], Annotated[int, make()])
        assert is_same_type(
            Annotated[int, {"a": make()}], Annotated[int, {"a": make()}]
        )
        forget()


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (range(3), range(4)),
        (Fraction(1, 1), 1),
        (Pair(1, 2), (1, 2)),
        (object(), object()),
    ],
)
def test_a_note_that_python_calls_another_one_differs(
    one: object, other: object
) -> None:
    assert not is_same_type(Annotated[int, {"a": one}], Annotated[int, {"a": other}])


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (str | None, Optional[str]),  # noqa: UP045 - the older spelling
        (int | str, Union[str, int]),  # noqa: UP007 - the older spelling
    ],
)
def test_a_union_in_a_note_may_be_written_either_way(
    one: object, other: object
) -> None:
    assert is_same_type(Annotated[int, one], Annotated[int, other])
    assert is_same_type(Annotated[int, {"a": one}], Annotated[int, {"a": other}])
    assert is_same_type(Annotated[int, Tag(one)], Annotated[int, Tag(other)])


@dataclass
class Mark[T]:
    """Says its class only by what Python leaves beside its fields."""


@dataclass(eq=False)
class Itself[T]:
    """Is equal only to itself."""


@dataclass(frozen=True)
class Strict:  # noqa: PLW1641 - its hash is the generated one
    """Calls nothing equal, whatever its fields say."""

    part: int = 0

    @override
    def __eq__(self, other: object) -> bool:
        return False


@dataclass(frozen=True)
class Keeping:
    """Keeps something beside its fields."""

    part: InitVar[object]

    def __post_init__(self, part: object) -> None:
        object.__setattr__(self, "kept", part)


@dataclass(frozen=True)
class Silent:
    """Doesn't count its field."""

    part: object = field(compare=False)


@pytest.mark.parametrize("note", [Mark, Itself, Keeping, Silent])
def test_all_that_a_data_class_note_carries_counts(
    note: Callable[..., object],
) -> None:
    one, two = _twins(hashed=True)

    def made(kind: type[Record]) -> object:
        written: Any = note
        return written[kind]() if note in (Mark, Itself) else written(kind)

    assert not is_same_type(
        Annotated[int, {"a": made(one)}], Annotated[int, {"a": made(two)}]
    )


@pytest.mark.parametrize("note", [Strict, Itself])
def test_a_data_class_note_has_to_be_equal_by_its_own_word_too(
    note: Callable[[], object],
) -> None:
    assert not is_same_type(Annotated[int, note()], Annotated[int, note()])


@pytest.mark.parametrize("make", [Mark[int], lambda: Keeping(1), lambda: Silent(1)])
def test_equal_data_class_notes_stay_the_same(make: Callable[[], object]) -> None:
    assert is_same_type(Annotated[int, {"a": make()}], Annotated[int, {"a": make()}])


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
    assert is_same_type(Literal[one.ONE], Literal[one.ONE])
    assert not is_same_type(Literal[one.ONE], Literal[two.ONE])


@pytest.mark.parametrize(
    ("make", "again"),
    [
        (lambda: float("1.5"), lambda: float("1.5")),
        (lambda: list[int], lambda: list[int]),
        (lambda: int | str, lambda: str | int),
    ],
    ids=["a number", "a type with brackets", "a union"],
)
def test_equal_things_in_a_note_that_cannot_change_are_the_same(
    make: Callable[[], object], again: Callable[[], object]
) -> None:
    # In a dictionary, or Python gives the alias it remembers.
    assert is_same_type(Annotated[int, {"a": make()}], Annotated[int, {"a": again()}])


def test_classes_that_say_what_stands_between_brackets_stay_two() -> None:
    class One:
        __origin__ = int

    class Two:
        __origin__ = int

    assert not is_same_type(One, Two)


class Price(Decimal):
    """Honest subclasses that are shown in their own way."""

    def __repr__(self) -> str:
        return "Price"


class Coded(int):
    code: str

    def __repr__(self) -> str:
        return self.code


def coded(code: str) -> Coded:
    one = Coded(1)
    one.code = code
    return one


def test_a_subclass_of_decimal_is_compared_by_its_value_too() -> None:
    assert not is_same(Price(1), Price(2))


def test_a_subclass_of_int_is_compared_by_what_it_shows() -> None:
    assert not is_same(coded("a"), coded("b"))


class OwnList(list[int]):
    """A list that calls nothing equal."""

    __hash__ = None

    @override
    def __eq__(self, other: object) -> bool:
        return False

    @override
    def __ne__(self, other: object) -> bool:  # a list and its like have their own
        return True


class OwnDict(dict[int, int]):
    __hash__ = None

    @override
    def __eq__(self, other: object) -> bool:
        return False

    @override
    def __ne__(self, other: object) -> bool:  # a list and its like have their own
        return True


class OwnSet(set[int]):
    __hash__ = None

    @override
    def __eq__(self, other: object) -> bool:
        return False

    @override
    def __ne__(self, other: object) -> bool:  # a list and its like have their own
        return True


@pytest.mark.parametrize("kind", [OwnList, OwnDict, OwnSet])
def test_a_container_of_ones_own_speaks_for_itself(
    kind: Callable[[], object],
) -> None:
    assert not is_same_type(Annotated[int, kind()], Annotated[int, kind()])


def test_sets_with_another_order_inside_are_the_same() -> None:
    one = Annotated[int, {"a": set(ONE_WAY)}]
    assert is_same_type(one, Annotated[int, {"a": set(OTHER_WAY)}])
