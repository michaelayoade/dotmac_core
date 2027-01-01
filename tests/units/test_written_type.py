"""Kinds whose values have a type with brackets."""

import re
import typing
from copy import copy, deepcopy
from dataclasses import dataclass
from functools import cache
from operator import eq
from types import NoneType
from typing import Annotated, Any, override

import pytest
from fixed import gives, read, refuses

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

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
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
        @override
        @property
        def value_type(self) -> type[object]:
            return of

        @override
        @property
        def written_type(self) -> type[object]:
            return said

        @override
        def validate(self, value: object) -> Accepted[object] | Rejected[Absence]:
            return Accepted(value) if type(value) is of else absence(value)

    return Written()


@cache
def sample() -> type[Record]:
    """Make it in a test, so that a fault fails that test."""

    def declared_sample() -> type:
        class Sample(Record):
            size: Declared[tuple[int, int]] = field(PairField())
            most: Declared[tuple[int, int] | None] = field(
                gives(Nullable, PairField()), default=None
            )
            least: Declared[tuple[int, int]] = field(PairField(), default=(0, 0))

        return Sample

    return gives(declared_sample)


def test_f07_a_pair_goes_in_and_comes_out() -> None:
    one = sample()(size=(1, 2))
    assert (one.size, one.most, one.least) == ((1, 2), None, (0, 0))
    assert sample()(size=(1, 2), most=(3, 4)).most == (3, 4)
    claim = gives(
        eq, gives(record_from, sample(), {"size": (1, 2)}), gives(Accepted, one)
    )
    assert claim
    claim_2 = [value.given for value in gives(values_of, one).items]
    assert claim_2 == [True, False, False]


def test_f07_a_value_with_brackets_is_read_from_its_record() -> None:
    # Read through the test's own helper: a record that can't be read fails a claim.
    one = gives(sample(), size=(1, 2), most=(3, 4))
    claim = read(one, "size") == (1, 2)
    assert claim
    claim = read(one, "most") == (3, 4)
    assert claim


WRONG = [
    ([1, 2], lambda: gives(WrongType)),
    ((1,), lambda: gives(WrongType)),
    ((), lambda: gives(WrongType)),
    ((1, 2, 3), lambda: gives(WrongType)),
    ((1, "2"), lambda: gives(WrongType)),
    ((1, True), lambda: gives(WrongType)),
    (None, lambda: gives(IsNull)),
    (MISSING, lambda: gives(IsMissing)),
]


@pytest.mark.parametrize(
    ("value", "fault"),
    WRONG,
    ids=[
        "value0-fault0",
        "value1-fault1",
        "value2-fault2",
        "value3-fault3",
        "value4-fault4",
        "value5-fault5",
        "None-fault6",
        "Missing.MISSING-fault7",
    ],
)
def test_f07_anything_but_a_pair_is_refused(value: object, fault: object) -> None:
    fault = gives(fault)
    given = {"size": value}
    claim = gives(
        eq,
        gives(record_from, sample(), given),
        gives(Rejected, (gives(Refused, "size", (fault,)),)),
    )
    assert claim


@pytest.mark.parametrize("default", [[1, 2], (1,), (1, "2"), (1, True), None])
def test_f07_a_wrong_default_is_refused(default: object) -> None:
    pair_field = PairField()
    refuses(DefinitionError, Member, "size", pair_field, default=default)


PAIR = PairField()


@cache
def the_optional_pair() -> object:
    return Nullable(PairField())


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
    OPTIONAL_PAIR = gives(the_optional_pair)  # noqa: N806

    class Wrong(Record):
        size: Declared[tuple[int, int]] = field(OPTIONAL_PAIR)


@pytest.mark.parametrize(
    ("define", "null"),
    [
        (lambda: refuses(DefinitionError, wider), ""),
        (lambda: refuses(DefinitionError, other_inside), ""),
        (lambda: refuses(DefinitionError, longer), ""),
        (lambda: refuses(DefinitionError, without_brackets), ""),
        (lambda: refuses(DefinitionError, null_not_said), " | None"),
    ],
    ids=[
        "wider-",
        "other_inside-",
        "longer-",
        "without_brackets-",
        "null_not_said- | None",
    ],
)
def test_f07_the_declaration_says_the_exact_type(define: object, null: str) -> None:
    refused = define()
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
    for kind in (written(of, said), gives(Nullable, written(of, said))):
        refused = refuses(DefinitionError, Member, "a", kind)
        assert str(refused) == "a: must be written as its own type"


def test_other_types_with_brackets_work_too() -> None:
    whole = written(Range, Range[int])
    several = written(frozenset, frozenset[int])
    claim = gives(
        eq,
        gives(gives(Member, "a", whole).validate, Range(1, 2)),
        gives(Accepted, Range(1, 2)),
    )
    assert claim
    claim_2 = gives(
        eq,
        gives(gives(Member, "a", several).validate, frozenset({1})),
        gives(Accepted, frozenset({1})),
    )
    assert claim_2
    claim_3 = read(gives(Member, "a", several), "written_type")
    assert claim_3 == frozenset[int]
    claim_4 = read(gives(Member, "a", gives(Nullable, several)), "written_type")
    assert claim_4 == frozenset[int]
    claim_5 = gives(
        eq,
        gives(gives(Member, "a", whole).validate, Range([], 2)),
        gives(Rejected, (gives(WrongType),)),
    )
    assert claim_5


def test_without_brackets_the_written_type_is_that_of_the_value() -> None:
    claim = read(gives(IntegerField), "written_type")
    assert claim is int
    claim_2 = read(gives(Nullable, gives(IntegerField)), "written_type")
    assert claim_2 is int


class Both[T](FieldType[T, Absence]):
    """Stands between: what it is for is only said by what stands on it."""

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[T] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class Silent(Both[tuple[int, int]]):
    """Doesn't say its type itself."""

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple


@dataclass(frozen=True)
class Mixed[X](FieldType[tuple[X, X], Absence]):
    """Its brackets hold a type that isn't known."""

    def __init__(self) -> None: ...

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[tuple[X, X]] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class Odd(FieldType[object, tuple[str, str]]):
    """Its faults are pairs; of its values it says nothing."""

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[tuple[str, str]]:
        return Accepted(value)


@dataclass(frozen=True)
class Torn(FieldType[tuple[int, int], Absence]):
    """Says one type to the type checkers and another to the program."""

    of: type[object] = str

    @override
    @property
    def value_type(self) -> type[object]:
        return self.of

    @override
    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class TornToo(FieldType[int, Absence]):
    @override
    @property
    def value_type(self) -> type[object]:
        return str

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return absence(value)


@pytest.mark.parametrize("kind", [Torn(), Torn(frozenset), TornToo()], ids=repr)
def test_a_kind_that_contradicts_itself_is_refused(kind: object) -> None:
    refused = refuses(DefinitionError, Member, "a", kind)
    assert str(refused) == "a: must be written as its own type"


@dataclass(frozen=True)
class Either(FieldType[int | str, Absence]):
    """Of two classes; a kind has one."""

    of: type[object] = int

    @override
    @property
    def value_type(self) -> type[object]:
        return self.of

    @override
    def validate(self, value: object) -> Accepted[int | str] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class OrNull(FieldType[str | None, Absence]):
    """Takes null by itself."""

    @override
    @property
    def value_type(self) -> type[object]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str | None] | Rejected[Absence]:
        if value is None or type(value) is str:
            return Accepted(value)
        return absence(value)


@dataclass(frozen=True)
class Empty(FieldType[tuple[()], Absence]):
    """Of one value only: the empty tuple."""

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[tuple[()]] | Rejected[Absence]:
        return Accepted(()) if value == () else absence(value)


def test_a_kind_has_one_class_of_values() -> None:
    for kind in (Either(), Either(str), Either(bytes)):
        refused = refuses(DefinitionError, Member, "a", kind)
        assert str(refused) == "a: must be written as its own type"


@dataclass(frozen=True)
class EitherOrNull(FieldType[int | str | None, Absence]):
    @override
    @property
    def value_type(self) -> type[object]:
        return str

    @override
    def validate(self, value: object) -> Accepted[int | str | None] | Rejected[Absence]:
        return absence(value)


@dataclass(frozen=True)
class WithNull(FieldType[tuple[int, NoneType], Absence]):
    """Null is inside, not beside."""

    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[int, NoneType]] | Rejected[Absence]:
        return absence(value)


def test_null_inside_or_beside_two_others_is_left_alone() -> None:
    claim = read(gives(Member, "a", WithNull()), "written_type")
    assert claim == tuple[int, NoneType]
    either_or_null = EitherOrNull()
    refuses(DefinitionError, Member, "a", either_or_null)


def test_a_kind_may_take_null_by_itself() -> None:
    def declared_noted() -> type:
        class Noted(Record):
            note: Declared[str | None] = field(OrNull())

        return Noted

    Noted = gives(declared_noted)  # noqa: N806

    assert Noted(note=None).note is None
    claim = read(gives(Member, "a", OrNull()), "written_type")
    assert claim is str


def test_an_empty_tuple_has_brackets_too() -> None:
    def declared_nothing() -> type:
        class Nothing(Record):
            none: Declared[tuple[()]] = field(Empty())

        return Nothing

    Nothing = gives(declared_nothing)  # noqa: N806

    assert Nothing(none=()).none == ()
    said = getattr(typing, "Tuple")[()]  # noqa: B009
    claim = gives(
        eq,
        gives(gives(Member, "a", written(tuple, said)).validate, ()),
        gives(Accepted, ()),
    )
    assert claim


@dataclass(frozen=True)
class Many[*Ts](FieldType[int, Absence]):
    """Has brackets of its own, and any number of types in them."""

    @override
    @property
    def value_type(self) -> type[object]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(value) if type(value) is int else absence(value)


@dataclass(frozen=True)
class NoneOfMany(Many[()]):
    """Says that there are none."""


def test_brackets_with_nothing_in_them_say_nothing() -> None:
    claim = read(gives(Member, "a", NoneOfMany()), "written_type")
    assert claim is int


class Labelled[T]:
    """Something else with brackets, before the kind itself."""


@dataclass(frozen=True)
class Mixture(Labelled[tuple[str, str]], FieldType[tuple[int, int], Absence]):
    @override
    @property
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        return absence(value)


def test_only_the_brackets_of_a_kind_count() -> None:
    claim = read(gives(Member, "a", Mixture()), "written_type")
    assert claim == tuple[int, int]


def test_a_type_with_something_changeable_on_it_is_no_setting() -> None:
    @dataclass(frozen=True)
    class Holding(PairField):
        of: object = None

    for held in (Annotated[int, []], tuple[int, int]):
        holding = Holding(held)
        refused = refuses(DefinitionError, Member, "a", holding)
        words = str(refused)
        claim_found = re.search("must be a field that can't change", words)
        assert claim_found


@dataclass(frozen=True)
class Loose(FieldType[float, Absence]):
    """Takes a whole number for a float, as Python does."""

    @override
    @property
    def value_type(self) -> type[object]:
        return float

    @override
    def validate(self, value: object) -> Accepted[float] | Rejected[Absence]:
        return Accepted(value) if isinstance(value, float | int) else absence(value)


def test_f08_a_reader_gives_the_exact_type_too() -> None:
    values = gives(
        Values, (gives(Value, "a", 42, given=True), gives(Value, "b", 4.5, given=True))
    )
    claim = gives(eq, gives(values.read_by, "b", Loose()), 4.5)
    assert claim
    loose = Loose()
    refused = refuses(TypeError, values.read_by, "a", loose)
    words = str(refused)
    claim_found = re.search(r"^a is refused by Loose$", words)
    assert claim_found


def test_the_type_of_the_faults_is_not_taken_for_that_of_the_values() -> None:
    odd = Odd()
    refuses(DefinitionError, Member, "a", odd)


def test_a_type_that_cannot_be_known_has_to_be_said() -> None:
    mixed = Mixed()
    refused = refuses(DefinitionError, Member, "a", mixed)
    assert str(refused) == "a: must be written as its own type"
    # The first type in the brackets of its base is that of its values.
    claim = read(gives(Member, "a", Silent()), "written_type")
    assert claim == tuple[int, int]


# F08: from data.


def from_data() -> Record:
    custom = gives(
        Schema,
        "Custom",
        (
            gives(Member, "size", PairField()),
            gives(Member, "name", gives(TextField, max_length=9)),
        ),
    )
    maybe = gives(
        Schema,
        "Maybe",
        (gives(Member, "size", gives(Nullable, PairField()), default=None),),
    )
    full = gives(
        gives(gives(schema_of, sample()).extended, "custom", custom).extended,
        "maybe",
        maybe,
    )
    given = {"size": (1, 2), "custom.size": (3, 4), "custom.name": "a"}
    answer = gives(record_from, sample(), given, full)
    assert isinstance(answer, Accepted)
    return answer.value


def test_f08_a_pair_from_data_is_read_by_its_kind() -> None:
    values = gives(values_of, from_data())
    claim = gives(eq, gives(values.read_by, "custom.size", PairField()), (3, 4))
    assert claim
    claim_2 = gives(values.read_by, "maybe.size", PairField())
    assert claim_2 is None
    claim_3 = gives(values.read_by, "maybe.size", gives(Nullable, PairField()))
    assert claim_3 is None
    claim_4 = gives(
        eq, gives(values.read_by, "custom.name", gives(TextField, max_length=9)), "a"
    )
    assert claim_4
    pair_field = PairField()
    refused = refuses(TypeError, values.read_by, "custom.name", pair_field)
    words = str(refused)
    claim_found = re.search(r"^custom.name is refused by PairField$", words)
    assert claim_found
    pair_field_made = PairField()
    refused = refuses(KeyError, values.read_by, "custom.other", pair_field_made)


@pytest.mark.parametrize("kind", [tuple, frozenset, Range])
def test_f08_a_class_alone_does_not_say_what_is_inside(kind: type[object]) -> None:
    for name in ("custom.size", "maybe.size"):
        values_of_made = gives(values_of, from_data())
        refused = refuses(TypeError, values_of_made.read, name, kind)
        said = f"{kind.__name__} doesn't say what is inside: use read_by"
        assert str(refused) == said


def test_f08_a_record_with_a_pair_is_like_every_other() -> None:
    one = from_data()
    claim = gives(eq, one, from_data())
    assert claim
    claim_2 = gives(hash, one)
    claim_3 = gives(hash, from_data())
    assert claim_2 == claim_3
    claim_4 = gives(repr, one)
    assert "3" not in claim_4
    for again in (copy, deepcopy):
        claim_1_8 = gives(eq, again(one), one)
        assert claim_1_8


def test_f08_a_module_gets_its_pair_typed() -> None:
    def declared_extra() -> type:
        class Extra(Record):
            size: Declared[tuple[int, int]] = field(PairField())

        return Extra

    Extra = gives(declared_extra)  # noqa: N806

    full = gives(gives(schema_of, sample()).extended, "hr", gives(schema_of, Extra))
    answer = gives(record_from, sample(), {"size": (1, 2), "hr.size": (5, 6)}, full)
    assert isinstance(answer, Accepted)
    claim = gives(eq, gives(part_of, answer.value, "hr", Extra).size, (5, 6))
    assert claim


@pytest.mark.parametrize(
    "said",
    [Declared[tuple[int, int] | int], Declared[tuple[int, int], None]],
    ids=["with another type", "twice"],
)
def test_null_is_said_as_nothing_but_none(said: object) -> None:
    body = {"__annotations__": {"size": said}}

    type_made = type(Record)
    declared = _declared(body, gives(Nullable, PairField()))
    refused = refuses(DefinitionError, type_made, "Wrong", (Record,), declared)
    assert "must have its type written as" in refused.rule


def _declared(said: dict[str, object], kind: FieldType[Any, Any]) -> dict[str, object]:
    """Give the body that a class statement would have filled."""
    body = type(Record).__prepare__("Wrong", (Record,))
    for name, one in said.items():
        body[name] = one
    body["size"] = gives(Declaration, kind, MISSING, body.place)
    return body


def test_a_kind_of_nothing_but_null_says_so_once() -> None:
    kind = written(NoneType, NoneType)
    for one in (kind, gives(Nullable, kind)):

        def declared_row() -> type:
            class Row(Record):
                x: Declared[NoneType] = field(one)  # noqa: B023  # called at once

            return Row  # noqa: B023  # called at once

        Row = gives(declared_row)  # noqa: N806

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

    optional = gives(Nullable, kind)

    def attempt() -> None:
        class Wrong(Record):
            x: Declared[other] = field(optional)

    refuses(DefinitionError, attempt)
