"""Kinds whose values have a type with brackets."""

from copy import copy, deepcopy
from dataclasses import dataclass
from functools import cache

import pytest

from dotmac_core.declared import Declared, field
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


@dataclass(frozen=True)
class Written(FieldType[object, Absence]):
    """Says whatever it is told about its type."""

    of: type[object]
    written: type[object]

    @property
    def value_type(self) -> type[object]:
        return self.of

    @property
    def written_type(self) -> type[object]:
        return self.written

    def validate(self, value: object) -> Accepted[object] | Rejected[Absence]:
        return Accepted(value) if type(value) is self.of else absence(value)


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
    with pytest.raises(DefinitionError):
        Member("size", PairField(), default=default)


def wider() -> None:
    class Wrong(Record):
        size: Declared[tuple[int, ...]] = field(PairField())


def other_inside() -> None:
    class Wrong(Record):
        size: Declared[tuple[str, str]] = field(PairField())


def longer() -> None:
    class Wrong(Record):
        size: Declared[tuple[int, int, int]] = field(PairField())


def without_brackets() -> None:
    class Wrong(Record):
        size: Declared[tuple] = field(PairField())


def null_not_said() -> None:
    class Wrong(Record):
        size: Declared[tuple[int, int]] = field(Nullable(PairField()))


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
    with pytest.raises(DefinitionError) as refused:
        define()
    said = f"size: must have its type written as Declared[tuple[int, int]{null}]"
    assert str(refused.value) == said


@pytest.mark.parametrize(
    ("of", "written"),
    [
        (tuple, tuple),
        (frozenset, frozenset),
        (Range, Range),
        (tuple, frozenset[int]),
        (str, tuple[str]),
        (tuple, str),
        (str, int),
        (str, "str"),
    ],
)
def test_a_kind_that_writes_another_type_is_refused(
    of: object, written: object
) -> None:
    for kind in (Written(of, written), Nullable(Written(of, written))):
        with pytest.raises(DefinitionError) as refused:
            Member("a", kind)
        assert str(refused.value) == "a: must be written as its own type"


def test_other_types_with_brackets_work_too() -> None:
    whole = Written(Range, Range[int])
    several = Written(frozenset, frozenset[int])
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


def test_the_type_of_the_faults_is_not_taken_for_that_of_the_values() -> None:
    with pytest.raises(DefinitionError):
        Member("a", Odd())


def test_a_type_that_cannot_be_known_has_to_be_said() -> None:
    with pytest.raises(DefinitionError) as refused:
        Member("a", Mixed())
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
    with pytest.raises(TypeError, match=r"^custom.name is refused by PairField$"):
        values.read_by("custom.name", PairField())
    with pytest.raises(KeyError):
        values.read_by("custom.other", PairField())


@pytest.mark.parametrize("kind", [tuple, frozenset, Range])
def test_f08_a_class_alone_does_not_say_what_is_inside(kind: type[object]) -> None:
    for name in ("custom.size", "maybe.size"):
        with pytest.raises(TypeError) as refused:
            values_of(from_data()).read(name, kind)
        said = f"{kind.__name__} doesn't say what is inside: use read_by"
        assert str(refused.value) == said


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
