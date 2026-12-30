"""A kind of field from another package, under the same check as our own."""

from dataclasses import dataclass
from dataclasses import field as setting
from datetime import UTC, date, datetime, tzinfo
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4

import pytest
from outside import OutOfRange, Point, PointField

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Refused,
    Schema,
    schema_of,
)
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


class State(Enum):
    OPEN = "open"


def test_f01_a_record_holds_a_value_of_an_outside_kind() -> None:
    class Sample(Record):
        origin: Declared[Point] = field(PointField())
        label: Declared[str | None] = field(
            Nullable(TextField(max_length=20)), default=None
        )

    one = Sample(origin=Point(2, 3))
    assert one.origin == Point(2, 3)
    assert record_from(Sample, {"origin": Point(2, 3)}) == Accepted(one)
    assert hash(one) == hash(Sample(origin=Point(2, 3)))
    assert repr(one) == "Sample(origin, label)"


@pytest.mark.parametrize(
    ("given", "errors"),
    [
        ({"origin": Point(10, 3)}, (OutOfRange("x"),)),
        ({"origin": Point(-1, 10)}, (OutOfRange("x"), OutOfRange("y"))),
        ({"origin": Point(True, 3)}, (WrongType(),)),  # noqa: FBT003
        ({"origin": (2, 3)}, (WrongType(),)),
        ({"origin": None}, (IsNull(),)),
        ({}, (IsMissing(),)),
    ],
)
def test_f02_the_same_faults_directly_and_in_a_record(
    given: dict[str, object], errors: tuple[object, ...]
) -> None:
    class Sample(Record):
        origin: Declared[Point] = field(PointField())

    direct = PointField().validate(given.get("origin", MISSING))
    assert direct == Rejected(errors)
    assert record_from(Sample, given) == Rejected((Refused("origin", errors),))
    with pytest.raises(RecordError) as refused:
        Sample(**given)
    assert refused.value.errors == (Refused("origin", errors),)


def test_f03_null_and_default_work_as_for_every_kind() -> None:
    class Sample(Record):
        some: Declared[Point | None] = field(Nullable(PointField()))
        home: Declared[Point] = field(PointField(), default=Point(1, 1))

    one = Sample(some=None)
    assert (one.some, one.home) == (None, Point(1, 1))
    assert [value.given for value in values_of(one).items] == [True, False]
    with pytest.raises(DefinitionError) as refused:
        Member("home", PointField(), default=Point(10, 1))
    said = "home: the default must be a value that the field accepts"
    assert str(refused.value) == said


def test_an_outside_kind_comes_from_every_source() -> None:
    class Sample(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Extra(Record):
        origin: Declared[Point] = field(PointField())

    from_data = Schema("Custom", (Member("origin", PointField()),))
    full = schema_of(Sample).extended("map", schema_of(Extra))
    full = full.extended("custom", from_data)
    given = {"name": "a", "map.origin": Point(1, 2), "custom.origin": Point(3, 4)}
    answer = record_from(Sample, given, full)
    assert isinstance(answer, Accepted)
    assert part_of(answer.value, "map", Extra).origin == Point(1, 2)
    assert values_of(answer.value).read("custom.origin", Point) == Point(3, 4)


# F05: one check for every kind.

EVERY = [
    (TextField(max_length=9), "a"),
    (IntegerField(), 1),
    (DecimalField(max_digits=5, decimal_places=2), Decimal("1.00")),
    (BooleanField(), True),
    (DateField(minimum=date(2020, 1, 1)), date(2026, 1, 1)),
    (
        DateTimeField(minimum=datetime(2020, 1, 1, tzinfo=UTC)),
        datetime(2026, 1, 1, tzinfo=UTC),
    ),
    (UuidField(), uuid4()),
    (ChoiceField(choices=State), State.OPEN),
    (PointField(), Point(1, 2)),
]


@pytest.mark.parametrize(("kind", "value"), EVERY, ids=lambda one: type(one).__name__)
def test_f05_every_kind_passes_the_same_check(
    kind: FieldType[object, object], value: object
) -> None:
    for one in (kind, Nullable(kind)):
        assert Member("a", one).validate(value) == Accepted(value)
        assert Member("a", one, default=value).validate(MISSING) == Accepted(value)
        assert Member("a", one) == Member("a", one)
    assert Member("a", Nullable(kind)).validate(None) == Accepted(None)
    assert Member("a", kind).validate(None) == Rejected((IsNull(),))


def test_f05_a_field_may_be_used_twice() -> None:
    here = PointField()

    class Sample(Record):
        start: Declared[Point] = field(here)
        end: Declared[Point] = field(here)

    assert Sample(start=Point(1, 1), end=Point(2, 2)).end == Point(2, 2)


# F04: what is refused.


class Base(FieldType[object, str]):
    """Accepts everything; the kinds below differ in how they are made."""

    __slots__ = ()

    @property
    def value_type(self) -> type[object]:
        return str

    def validate(self, value: object) -> Accepted[object] | Rejected[str]:
        return Accepted(value)


class Plain(Base):
    """No data class: anything can be put on it."""


@dataclass
class Open(Base):
    """A data class that isn't frozen."""

    limit: int = 1


@dataclass(frozen=True)
class Holding(Base):
    """Frozen, with whatever is put in."""

    limit: object = None


class Below(Holding):
    """Stands on a frozen one, and isn't frozen itself."""


@dataclass(frozen=True, eq=False)
class Uncompared(Base):
    """Two with other settings could not be told apart by them."""


@dataclass(frozen=True)
class HalfCompared(Base):
    """Two with other limits are equal."""

    limit: int = setting(default=1, compare=False)


class Shifting(tzinfo):
    """A time zone that can change."""


@dataclass
class Loose:
    """A value that can change."""

    x: object = 1


CHANGES = "must be a field that can't change"


@pytest.mark.parametrize(
    "kind",
    [
        Plain(),
        Open(),
        Below(),
        Uncompared(),
        HalfCompared(),
        Holding([]),
        Holding((1, [2])),
        Holding(Loose()),
        Holding(Holding([])),
        Holding(Plain()),
        Holding(datetime(2026, 1, 1, tzinfo=Shifting())),
    ],
    ids=repr,
)
def test_f04_a_kind_that_can_change_is_refused(kind: Base) -> None:
    for one in (kind, Nullable(kind)):
        with pytest.raises(DefinitionError) as refused:
            Member("a", one)
        assert str(refused.value) == f"a: {CHANGES}"


@pytest.mark.parametrize(
    "held",
    [
        None,
        1.5,
        b"a",
        State.OPEN,
        State,
        date(2026, 1, 1),
        datetime(2026, 1, 1),
        datetime(2026, 1, 1, tzinfo=UTC),
        UUID(int=1),
        Decimal(1),
        (1, frozenset({"a", (2,)})),
        Point(1, 2),
        PointField(),
    ],
    ids=repr,
)
def test_f04_a_setting_that_cannot_change_is_fine(held: object) -> None:
    assert Member("a", Holding(held)).validate("x") == Accepted("x")


@pytest.mark.parametrize("kind", [None, "text", PointField, Point(1, 2)], ids=repr)
def test_f04_what_is_no_field_is_refused(kind: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Member("a", kind)
    assert str(refused.value) == "a: must be a field"


def test_f04_settings_are_not_shared() -> None:
    assert PointField(highest=1) != PointField()
    assert PointField(highest=1).validate(Point(2, 2)) != PointField().validate(
        Point(2, 2)
    )
    with pytest.raises(AttributeError):
        PointField().highest = 1


# Values: whatever a kind accepts, a record never holds a wrong one.


@dataclass(frozen=True)
class Typed(Base):
    """Says that its values are of a type, and doesn't look."""

    of: type[object]

    @property
    def value_type(self) -> type[object]:
        return self.of


@dataclass(frozen=True)
class Box:
    """Frozen, and still able to hold a list."""

    held: object


@pytest.mark.parametrize("kind", [list, dict, Loose, Shifting, object, "str", tuple])
def test_f04_values_must_be_of_a_type_that_cannot_change(kind: type[object]) -> None:
    for one in (Typed(kind), Nullable(Typed(kind))):
        with pytest.raises(DefinitionError) as refused:
            Member("a", one)
        assert str(refused.value) == "a: must have values that can't change"


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        (str, 1),
        (int, True),
        (date, datetime(2026, 1, 1, tzinfo=UTC)),
        (datetime, datetime(2026, 1, 1, tzinfo=Shifting())),
        (Box, Box([])),
        (Box, Box(Box([]))),
    ],
)
def test_a_wrong_value_that_a_kind_accepts_is_still_refused(
    kind: type[object], value: object
) -> None:
    assert Member("a", Typed(kind)).validate(value) == Rejected((WrongType(),))
    with pytest.raises(DefinitionError):
        Member("a", Typed(kind), default=value)


def test_a_frozen_value_with_fixed_parts_is_accepted() -> None:
    one = Box((1, Box("a")))
    assert Member("a", Typed(Box)).validate(one) == Accepted(one)
