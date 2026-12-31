"""Kinds whose values have a type with brackets."""

import re
import typing
from copy import copy, deepcopy
from dataclasses import dataclass
from functools import cache
from types import NoneType
from typing import Annotated, Any, override

import pytest
from fixed import tried

from dotmac_core.declared import Declaration, Declared, field
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Member, Record, Refused, Schema, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.values import Value, Values


@dataclass(frozen=True, slots=True)
class PairField(FieldType[tuple[int, int], Absence]):
    """Accept exactly two whole numbers."""

    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        if type(value) is not tuple or [type(one) for one in value] != [int, int]:
            return absence(value)
        return Accepted(value)


@dataclass(frozen=True)
class Range[T]:
    """A class of one's own with brackets."""

    low: T
    high: T


def written(of: object, said: object) -> FieldType[object, Absence]:
    """Make a kind that says whatever it is told about its type."""

    @dataclass(frozen=True)
    class Written(FieldType[object, Absence]):
        @property
        def value_type(self) -> type[object]:
            return of

        @property
        def written_type(self) -> type[object]:
            return said

        def validate(self, value: object) -> Accepted[object] | Rejected[Absence]:
            return Accepted(value) if type(value) is of else absence(value)

    return Written()


@cache
def sample() -> type[Record]:
    """Make it in a test, so that a fault fails that test."""

    class Sample(Record):
        size: Declared[tuple[int, int]] = field(PairField())
        most: Declared[tuple[int, int] | None] = field(
            Nullable(PairField()), default=None
        )
        least: Declared[tuple[int, int]] = field(PairField(), default=(0, 0))

    return Sample


def test_f07_a_pair_goes_in_and_comes_out() -> None:
    one = sample()(size=(1, 2))
    assert (one.size, one.most, one.least) == ((1, 2), None, (0, 0))
    assert sample()(size=(1, 2), most=(3, 4)).most == (3, 4)
    assert record_from(sample(), {"size": (1, 2)}) == Accepted(one)
    assert [value.given for value in values_of(one).items] == [True, False, False]


WRONG = [
    ([1, 2], WrongType()),
    ((1,), WrongType()),
    ((), WrongType()),
    ((1, 2, 3), WrongType()),
    ((1, "2"), WrongType()),
    ((1, True), WrongType()),
    (None, IsNull()),
    (MISSING, IsMissing()),
]


@pytest.mark.parametrize(("value", "fault"), WRONG)
def test_f07_anything_but_a_pair_is_refused(value: object, fault: object) -> None:
    given = {"size": value}
    assert record_from(sample(), given) == Rejected((Refused("size", (fault,)),))


@pytest.mark.parametrize("default", [[1, 2], (1,), (1, "2"), (1, True), None])
def test_f07_a_wrong_default_is_refused(default: object) -> None:
    pair_field = PairField()
    with pytest.raises(DefinitionError):
        Member("size", pair_field, default=default)


PAIR = PairField()
OPTIONAL_PAIR = Nullable(PairField())


def wider() -> None:
    class Wrong(Record):
        size: Declared[tuple[int, ...]] = field(PAIR)


def other_inside() -> None:
    class Wrong(Record):
        size: Declared[tuple[str, str]] = field(PAIR)


def longer() -> None:
    class Wrong(Record):
        size: Declared[tuple[int, int, int]] = field(PAIR)


def without_brackets() -> None:
    class Wrong(Record):
        size: Declared[tuple] = field(PAIR)


def null_not_said() -> None:
    class Wrong(Record):
        size: Declared[tuple[int, int]] = field(OPTIONAL_PAIR)


@pytest.mark.parametrize(
    ("define", "null"),
    [
        (wider, ""),
        (other_inside, ""),
        (longer, ""),
        (without_brackets, ""),
        (null_not_said, " | None"),
    ],
)
def test_f07_the_declaration_says_the_exact_type(define: object, null: str) -> None:
    refused = tried(define)
    assert isinstance(refused, DefinitionError)
    said = f"size: must have its type written as Declared[tuple[int, int]{null}]"
    assert str(refused) == said


@pytest.mark.parametrize(
    ("of", "said"),
    [
        (tuple, tuple),
        (frozenset, frozenset),
        (Range, Range),
        (frozenset, frozenset[()]),
        (tuple, frozenset[int]),
        (tuple, getattr(typing, "Tuple")),  # noqa: B009
        (frozenset, getattr(typing, "FrozenSet")),  # noqa: B009
        (str, tuple[str]),
        (tuple, str),
        (str, int),
        (str, "str"),
    ],
)
def test_a_kind_that_writes_another_type_is_refused(of: object, said: object) -> None:
    for kind in (written(of, said), Nullable(written(of, said))):
        with pytest.raises(DefinitionError) as refused:
            Member("a", kind)
        assert str(refused.value) == "a: must be written as its own type"


def test_other_types_with_brackets_work_too() -> None:
    whole = written(Range, Range[int])
    several = written(frozenset, frozenset[int])
    assert Member("a", whole).validate(Range(1, 2)) == Accepted(Range(1, 2))
    assert Member("a", several).validate(frozenset({1})) == Accepted(frozenset({1}))
    assert Member("a", several).written_type == frozenset[int]
    assert Member("a", Nullable(several)).written_type == frozenset[int]
    assert Member("a", whole).validate(Range([], 2)) == Rejected((WrongType(),))


def test_without_brackets_the_written_type_is_that_of_the_value() -> None:
    assert IntegerField().written_type is int
    assert Nullable(IntegerField()).written_type is int


class Both[T](FieldType[T, Absence]):
    """Stands between: what it is for is only said by what stands on it."""

    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(self, value: object) -> Accepted[T] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class Silent(Both[tuple[int, int]]):
    """Doesn't say its type itself."""

    @property
    def value_type(self) -> type[object]:
        return tuple


@dataclass(frozen=True)
class Mixed[X](FieldType[tuple[X, X], Absence]):
    """Its brackets hold a type that isn't known."""

    def __init__(self) -> None: ...

    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(self, value: object) -> Accepted[tuple[X, X]] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class Odd(FieldType[object, tuple[str, str]]):
    """Its faults are pairs; of its values it says nothing."""

    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(self, value: object) -> Accepted[object] | Rejected[tuple[str, str]]:
        return Accepted(value)


@dataclass(frozen=True)
class Torn(FieldType[tuple[int, int], Absence]):
    """Says one type to the type checkers and another to the program."""

    of: type[object] = str

    @property
    def value_type(self) -> type[object]:
        return self.of

    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class TornToo(FieldType[int, Absence]):
    @property
    def value_type(self) -> type[object]:
        return str

    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return absence(value)


@pytest.mark.parametrize("kind", [Torn(), Torn(frozenset), TornToo()], ids=repr)
def test_a_kind_that_contradicts_itself_is_refused(kind: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Member("a", kind)
    assert str(refused.value) == "a: must be written as its own type"


@dataclass(frozen=True)
class Either(FieldType[int | str, Absence]):
    """Of two classes; a kind has one."""

    of: type[object] = int

    @property
    def value_type(self) -> type[object]:
        return self.of

    def validate(self, value: object) -> Accepted[int | str] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class OrNull(FieldType[str | None, Absence]):
    """Takes null by itself."""

    @property
    def value_type(self) -> type[object]:
        return str

    def validate(self, value: object) -> Accepted[str | None] | Rejected[Absence]:
        if value is None or type(value) is str:
            return Accepted(value)
        return absence(value)


@dataclass(frozen=True)
class Empty(FieldType[tuple[()], Absence]):
    """Of one value only: the empty tuple."""

    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(self, value: object) -> Accepted[tuple[()]] | Rejected[Absence]:
        return Accepted(()) if value == () else absence(value)


def test_a_kind_has_one_class_of_values() -> None:
    for kind in (Either(), Either(str), Either(bytes)):
        with pytest.raises(DefinitionError) as refused:
            Member("a", kind)
        assert str(refused.value) == "a: must be written as its own type"


@dataclass(frozen=True)
class EitherOrNull(FieldType[int | str | None, Absence]):
    @property
    def value_type(self) -> type[object]:
        return str

    def validate(self, value: object) -> Accepted[int | str | None] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class WithNull(FieldType[tuple[int, NoneType], Absence]):
    """Null is inside, not beside."""

    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(
        self, value: object
    ) -> Accepted[tuple[int, NoneType]] | Rejected[Absence]:
        return absence(value)


def test_null_inside_or_beside_two_others_is_left_alone() -> None:
    assert Member("a", WithNull()).written_type == tuple[int, NoneType]
    either_or_null = EitherOrNull()
    with pytest.raises(DefinitionError):
        Member("a", either_or_null)


def test_a_kind_may_take_null_by_itself() -> None:
    class Noted(Record):
        note: Declared[str | None] = field(OrNull())

    assert Noted(note=None).note is None
    assert Member("a", OrNull()).written_type is str


def test_an_empty_tuple_has_brackets_too() -> None:
    class Nothing(Record):
        none: Declared[tuple[()]] = field(Empty())

    assert Nothing(none=()).none == ()
    said = getattr(typing, "Tuple")[()]  # noqa: B009
    assert Member("a", written(tuple, said)).validate(()) == Accepted(())


@dataclass(frozen=True)
class Many[*Ts](FieldType[int, Absence]):
    """Has brackets of its own, and any number of types in them."""

    @property
    def value_type(self) -> type[object]:
        return int

    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(value) if type(value) is int else absence(value)


@dataclass(frozen=True)
class NoneOfMany(Many[()]):
    """Says that there are none."""


def test_brackets_with_nothing_in_them_say_nothing() -> None:
    assert Member("a", NoneOfMany()).written_type is int


class Labelled[T]:
    """Something else with brackets, before the kind itself."""


@dataclass(frozen=True)
class Mixture(Labelled[tuple[str, str]], FieldType[tuple[int, int], Absence]):
    @property
    def value_type(self) -> type[object]:
        return tuple

    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        return absence(value)


def test_only_the_brackets_of_a_kind_count() -> None:
    assert Member("a", Mixture()).written_type == tuple[int, int]


def test_a_type_with_something_changeable_on_it_is_no_setting() -> None:
    @dataclass(frozen=True)
    class Holding(PairField):
        of: object = None

    for held in (Annotated[int, []], tuple[int, int]):
        holding = Holding(held)
        with pytest.raises(DefinitionError, match="must be a field that can't change"):
            Member("a", holding)


@dataclass(frozen=True)
class Loose(FieldType[float, Absence]):
    """Takes a whole number for a float, as Python does."""

    @property
    def value_type(self) -> type[object]:
        return float

    def validate(self, value: object) -> Accepted[float] | Rejected[Absence]:
        return Accepted(value) if isinstance(value, float | int) else absence(value)


def test_f08_a_reader_gives_the_exact_type_too() -> None:
    values = Values((Value("a", 42, given=True), Value("b", 4.5, given=True)))
    assert values.read_by("b", Loose()) == 4.5
    loose = Loose()
    raised = tried(values.read_by, "a", loose)
    assert isinstance(raised, TypeError)
    assert re.search(r"^a is refused by Loose$", str(raised))


def test_the_type_of_the_faults_is_not_taken_for_that_of_the_values() -> None:
    odd = Odd()
    with pytest.raises(DefinitionError):
        Member("a", odd)


def test_a_type_that_cannot_be_known_has_to_be_said() -> None:
    mixed = Mixed()
    with pytest.raises(DefinitionError) as refused:
        Member("a", mixed)
    assert str(refused.value) == "a: must be written as its own type"
    # The first type in the brackets of its base is that of its values.
    assert Member("a", Silent()).written_type == tuple[int, int]


# F08: from data.


def from_data() -> Record:
    custom = Schema(
        "Custom",
        (Member("size", PairField()), Member("name", TextField(max_length=9))),
    )
    maybe = Schema("Maybe", (Member("size", Nullable(PairField()), default=None),))
    full = schema_of(sample()).extended("custom", custom).extended("maybe", maybe)
    given = {"size": (1, 2), "custom.size": (3, 4), "custom.name": "a"}
    answer = record_from(sample(), given, full)
    assert isinstance(answer, Accepted)
    return answer.value


def test_f08_a_pair_from_data_is_read_by_its_kind() -> None:
    values = values_of(from_data())
    assert values.read_by("custom.size", PairField()) == (3, 4)
    assert values.read_by("maybe.size", PairField()) is None
    assert values.read_by("maybe.size", Nullable(PairField())) is None
    assert values.read_by("custom.name", TextField(max_length=9)) == "a"
    pair_field = PairField()
    raised = tried(values.read_by, "custom.name", pair_field)
    assert isinstance(raised, TypeError)
    assert re.search(r"^custom.name is refused by PairField$", str(raised))
    pair_field_made = PairField()
    raised = tried(values.read_by, "custom.other", pair_field_made)
    assert isinstance(raised, KeyError)


@pytest.mark.parametrize("kind", [tuple, frozenset, Range])
def test_f08_a_class_alone_does_not_say_what_is_inside(kind: type[object]) -> None:
    for name in ("custom.size", "maybe.size"):
        values_of_made = values_of(from_data())
        refused = tried(values_of_made.read, name, kind)
        assert isinstance(refused, TypeError)
        said = f"{kind.__name__} doesn't say what is inside: use read_by"
        assert str(refused) == said


def test_f08_a_record_with_a_pair_is_like_every_other() -> None:
    one = from_data()
    assert one == from_data()
    assert hash(one) == hash(from_data())
    assert "3" not in repr(one)
    for again in (copy, deepcopy):
        assert again(one) == one


def test_f08_a_module_gets_its_pair_typed() -> None:
    class Extra(Record):
        size: Declared[tuple[int, int]] = field(PairField())

    full = schema_of(sample()).extended("hr", schema_of(Extra))
    answer = record_from(sample(), {"size": (1, 2), "hr.size": (5, 6)}, full)
    assert isinstance(answer, Accepted)
    assert part_of(answer.value, "hr", Extra).size == (5, 6)


@pytest.mark.parametrize(
    "said",
    [Declared[tuple[int, int] | int], Declared[tuple[int, int], None]],
    ids=["with another type", "twice"],
)
def test_null_is_said_as_nothing_but_none(said: object) -> None:
    body = {"__annotations__": {"size": said}}

    type_made = type(Record)
    declared = _declared(body, Nullable(PairField()))
    refused = tried(type_made, "Wrong", (Record,), declared)
    assert isinstance(refused, DefinitionError)
    assert "must have its type written as" in refused.rule


def _declared(said: dict[str, object], kind: FieldType[Any, Any]) -> dict[str, object]:
    """Give the body that a class statement would have filled."""
    body = type(Record).__prepare__("Wrong", (Record,))
    for name, one in said.items():
        body[name] = one
    body["size"] = Declaration(kind, MISSING, body.place)
    return body


def test_a_kind_of_nothing_but_null_says_so_once() -> None:
    kind = written(NoneType, NoneType)
    for one in (kind, Nullable(kind)):

        class Row(Record):
            x: Declared[NoneType] = field(one)

        assert Row(x=None).x is None


class Box[T]:
    """Holds a type between brackets."""


def test_a_null_of_another_class_that_python_remembers_is_not_taken() -> None:
    class Meta(type):
        def __eq__(cls, other: object) -> bool:
            return isinstance(other, Meta)

        @override
        def __hash__(cls) -> int:
            return 1

    class One(metaclass=Meta):
        pass

    class Two(metaclass=Meta):
        pass

    def forget() -> None:
        for number in range(300):  # the brackets, not the unions
            Box[f"Forgotten{number}"]

    forget()
    other = Box[Two] | None  # Python now remembers this union
    forget()
    kind = written(Box, Box[One])
    forget()

    optional = Nullable(kind)
    with pytest.raises(DefinitionError):

        class Wrong(Record):
            x: Declared[other] = field(optional)
