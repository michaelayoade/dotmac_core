"""A kind of field from another package, under the same check as our own."""

import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import field as setting
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from enum import Enum
from operator import contains, eq, ne
from pathlib import Path
from types import new_class
from typing import ClassVar, NamedTuple, cast, override
from uuid import UUID, uuid4

import pytest
from fixed import gives, refuses, said
from outside import OutOfRange, Point, PointField
from unasked import Watch

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declaration, Declared, field
from dotmac_core.fields import (
    MISSING,
    Accepted,
    Caught,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    NoAnswer,
    Rejected,
    WrongType,
    ask,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import Kinds, ReadyKind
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
from dotmac_core.values import Value, Values


@pytest.fixture(autouse=True)
def _no_kind_is_asked_about_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """K05.1a: "a kind is never asked about a value that isn't there"."""
    watch = Watch(monkeypatch, only_missing=True)
    watch.way(sys.modules[__name__], "record_from")
    watch.way(sys.modules[__name__], "part_of")
    watch.way(type(Record), "__init__")
    for name in ("__post_init__", "validate"):
        watch.way(Member, name)
    for name in ("__post_init__", "validate", "extended"):
        watch.way(Schema, name)
    watch.way(Values, "read_by")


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
    point_field = PointField()
    point = Point(10, 1)
    with pytest.raises(DefinitionError) as refused:
        Member("home", point_field, default=point)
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


def test_the_parts_of_a_schema_are_given_by_their_source() -> None:
    class Sample(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Extra(Record):
        origin: Declared[Point] = field(PointField())

    own, extra = schema_of(Sample), schema_of(Extra)
    full = gives(own.extended, "map", extra)
    assert isinstance(full, Schema)
    assert gives(full.part, "map") == extra.members
    assert gives(full.part, "") == own.members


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


@dataclass(frozen=True)
class Listed(list[object]):
    """Frozen, and still a list."""


@dataclass(frozen=True)
class ListedKind(Base, list[object]):
    """A kind that is a list too."""


@dataclass(frozen=True)
class Unset:
    """One part was never filled in."""

    held: int = setting(init=False, repr=False)


@dataclass(frozen=True)
class OnTheClass:
    """Python leaves such a part on the class, where it can be changed."""

    held: int = setting(init=False, default=1)


@dataclass(frozen=True, slots=True)
class InItself:
    """With slots every value has its own."""

    held: int = setting(init=False, default=1)


class Payload(Enum):
    LOOSE = []  # noqa: RUF012


class Outer(Enum):
    """Its value is another choice, and that one's a list."""

    A = Payload.LOOSE


class Fixed(Enum):
    NUMBER = 1j
    MOMENT = datetime(2026, 1, 1, tzinfo=UTC)
    PLACE = Point(1, 2)
    OTHER = State.OPEN


class ZoneKind(type, tzinfo):
    """Makes classes that are zones themselves."""

    def utcoffset(cls, when: datetime | None) -> timedelta:
        return timedelta(hours=2 if when and when.month == 7 else 1)


class ClassAsZone(metaclass=ZoneKind):
    """A class doesn't change, but as a zone it answers in its own way."""


class Hours(timedelta):
    """A length of time that can hold more."""


class Label(str):
    """Text that can hold more."""

    __slots__ = ("more",)


class Shifting(tzinfo):
    """A time zone that can change."""


@dataclass
class Loose:
    """A value that can change."""

    x: object = 1


CHANGES = "must be a field that can't change"


def unaddressed(value: object) -> str:
    """Name a value without where it stands, which differs from run to run."""
    return re.sub(" object at 0x[0-9a-f]+", "", repr(value))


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
        ListedKind(),
        Holding(Listed()),
        Holding(Unset()),
        Holding(OnTheClass()),
        Holding(Payload.LOOSE),
        Holding(Outer.A),
        Holding((Payload.LOOSE,)),
        Holding(time(1, tzinfo=Shifting())),
        Holding(datetime(2026, 1, 1, tzinfo=Shifting())),
        Holding(datetime(2026, 1, 1, tzinfo=ClassAsZone)),
        Holding(time(1, tzinfo=ClassAsZone)),
        Holding(timezone(Hours(hours=1))),
        Holding(timezone(timedelta(hours=1), Label("a"))),
        Holding(time(1, tzinfo=timezone(Hours(hours=1)))),
        Holding(datetime(2026, 1, 1, tzinfo=timezone(timedelta(0), Label("a")))),
        Holding(UUID(int=1, is_safe=timezone(Hours(hours=1)))),
    ],
    ids=unaddressed,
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
        1j,
        time(1),
        time(1, tzinfo=UTC),
        timedelta(1),
        UTC,
        timezone(timedelta(hours=1), "WAT"),
        datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=1))),
        b"a",
        State.OPEN,
        State,
        date(2026, 1, 1),
        datetime(2026, 1, 1),
        datetime(2026, 1, 1, tzinfo=UTC),
        UUID(int=1),
        Decimal(1),
        pytest.param((1, frozenset({"a", (2,)})), id="a set in a tuple"),
        Point(1, 2),
        PointField(),
        InItself(),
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
    point_field = PointField()
    with pytest.raises(AttributeError):
        point_field.highest = 1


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


@pytest.mark.parametrize(
    "kind", [list, dict, Loose, Shifting, Listed, Payload, Outer, "str"]
)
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
        (Box, Box(Payload.LOOSE)),
        (Unset, Unset()),
        (time, time(1, tzinfo=Shifting())),
        (Box, Box(Box([]))),
    ],
)
def test_a_wrong_value_that_a_kind_accepts_is_still_refused(
    kind: type[object], value: object
) -> None:
    assert Member("a", Typed(kind)).validate(value) == Rejected((WrongType(),))
    typed = Typed(kind)
    with pytest.raises(DefinitionError):
        Member("a", typed, default=value)


def test_a_choice_of_an_outside_kind_may_hold_whatever_is_fixed() -> None:
    for one in Fixed:
        assert Member("a", Typed(Fixed)).validate(one) == Accepted(one)


def test_an_inner_choice_is_judged_for_our_own_kind_too() -> None:
    with pytest.raises(DefinitionError):
        ChoiceField(choices=Outer)
    typed = Typed(Outer)
    with pytest.raises(DefinitionError):
        Member("a", typed)


def test_a_frozen_value_with_fixed_parts_is_accepted() -> None:
    one = Box((1, Box("a")))
    assert Member("a", Typed(Box)).validate(one) == Accepted(one)


def test_what_a_program_adds_to_a_choice_later_is_its_own() -> None:
    class Place(Enum):
        A = 1

    members = tuple(
        Member("a", kind) for kind in (ChoiceField(choices=Place), Typed(Place))
    )
    Place.A.seen = [Place.A]
    for member in members:
        assert member.validate(Place.A) == Accepted(Place.A)


@dataclass(frozen=True)
class Making(FieldType[Box, str]):
    """Makes a fixed box of a loose one, and one of nothing at all."""

    @property
    def value_type(self) -> type[Box]:
        return Box

    def validate(self, value: object) -> Accepted[Box] | Rejected[str]:
        return Accepted(Box("made")) if value else Rejected(("no",))


def test_a_default_cannot_change_even_if_its_kind_makes_it_fixed() -> None:
    making = Making()
    box = Box([])
    with pytest.raises(DefinitionError):
        Member("a", making, default=box)
    assert Member("a", Making(), default=Box(1)).validate(MISSING) == Accepted(
        Box("made")
    )


def test_no_kind_can_make_a_needed_value_optional() -> None:
    for kind in (Making(), Nullable(Making()), Typed(type(MISSING))):
        assert Member("a", kind).required
        assert Member("a", kind).validate(MISSING) == Rejected((IsMissing(),))


def test_f05_no_kind_of_our_own_is_left_out() -> None:
    folder = Path(__file__).resolve().parents[2] / "src/dotmac_core"
    ours = {path.stem for path in folder.glob("*_field.py")}
    shown = {type(kind).__module__.rpartition(".")[2] for kind, _ in EVERY}
    assert shown == ours | {"outside"}


@dataclass(frozen=True)
class Forgetful(FieldType[int, object]):
    """A kind with a mistake: for text it answers that the value is null."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        if value is None:
            return Rejected((IsNull(),))
        if type(value) is int:
            return Accepted(value)
        return cast("Accepted[int]", Accepted(None))


REFUSED = (Refused("count", (WrongType(),)),)
MADE_UP = "must be a value that the field accepts"


def counted() -> type[Record]:
    class Sample(Record):
        count: Declared[int] = field(Forgetful())

    return Sample


def empty_or_counted() -> type[Record]:
    class Sample(Record):
        count: Declared[int | None] = field(Nullable(Forgetful()), default=None)

    return Sample


@pytest.mark.parametrize("make", [counted, empty_or_counted])
@pytest.mark.parametrize("given", ["oops", "", 1.0, b"1"])
def test_a_kind_puts_no_null_where_no_null_was_judged(
    make: Callable[[], type[Record]], given: object
) -> None:
    Sample = gives(make)  # noqa: N806
    schema = gives(schema_of, Sample)
    refused = refuses(RecordError, Sample, count=given)
    assert refused.errors == REFUSED
    claim = gives(eq, gives(record_from, Sample, {"count": given}), Rejected(REFUSED))
    assert claim
    claim = gives(eq, gives(schema.validate, {"count": given}), Rejected(REFUSED))
    assert claim
    claim = gives(
        eq,
        gives(schema.members[0].validate, given),
        Rejected((WrongType(),)),
    )
    assert claim
    built = gives(Kinds, (gives(ReadyKind, "x.forgetful", Forgetful()),))
    made = gives(built.build, "x.forgetful", {}, null=make is empty_or_counted)
    assert isinstance(made, Accepted)
    member = gives(Member, "count", made.value)
    claim = gives(eq, gives(member.validate, given), Rejected((WrongType(),)))
    assert claim


def test_a_null_that_was_judged_is_still_accepted() -> None:
    Sample = gives(empty_or_counted)  # noqa: N806
    for one in (gives(Sample), gives(Sample, count=None)):
        held = gives(values_of, one)
        assert gives(held.of, "count") is None
    member = gives(Member, "count", Nullable(Forgetful()))
    claim = gives(eq, gives(member.validate, None), Accepted(None))
    assert claim


def test_a_default_that_the_kind_takes_for_null_is_refused_when_declared() -> None:
    for kind in (Forgetful(), Nullable(Forgetful())):
        raised = refuses(DefinitionError, Member, "count", kind, default="oops")
        claim = gives(contains, gives(str, raised), MADE_UP)
        assert claim


def test_a_value_is_not_read_as_what_a_kind_makes_null_of_it() -> None:
    held = gives(Values, (gives(Value, "count", "oops", given=True),))
    refuses(TypeError, held.read_by, "count", Forgetful())


class Stop(BaseException):
    """What no program is to swallow."""


def _raised(how: type[BaseException]) -> Callable[[object], object]:
    def answer(_: object) -> object:
        raise how

    return answer


class CallsItself:
    def __init__(self, claimed: type) -> None:
        self.claimed = claimed

    @property
    @override
    def __class__(self) -> type:
        return self.claimed


@dataclass(frozen=True)
class OwnValue:
    value: object = 1


@dataclass(frozen=True)
class OwnErrors:
    errors: tuple[object, ...] = (WrongType(),)


class Posing(list[object]):
    @property
    @override
    def __class__(self) -> type:
        return tuple


class SaysItHolds(tuple[object, ...]):
    """An empty tuple that says it holds a fault."""

    __slots__ = ()

    @override
    def __len__(self) -> int:
        return 1

    def __bool__(self) -> bool:
        return True

    @override
    def __ne__(self, other: object) -> bool:
        return True


class WontSay(tuple[object, ...]):
    """An empty tuple that raises where it is asked how much it holds."""

    __slots__ = ()

    @override
    def __len__(self) -> int:
        raise RuntimeError

    def __bool__(self) -> bool:
        raise RuntimeError

    @override
    def __ne__(self, other: object) -> bool:
        raise RuntimeError


#: What a kind with a mistake does for text, instead of answering.
MISTAKES: dict[str, Callable[[object], object]] = {
    "nothing": lambda _: None,
    "a pair": lambda value: (value, value),
    "the value": lambda value: value,
    "a refusal without a fault": lambda _: Rejected(()),
    "no fault, though it says so": lambda _: Rejected(SaysItHolds()),
    "no fault, and it won't say": lambda _: Rejected(WontSay()),
    "a number as faults": lambda _: Rejected(cast("tuple[object]", 5)),
    "a list as faults": lambda _: Rejected(cast("tuple[object]", [WrongType()])),
    "text as faults": lambda _: Rejected(cast("tuple[object]", "no")),
    "int of text": lambda value: Accepted(int(cast("str", value))),
    "no key": lambda _: {}[0],
    "recursion": _raised(RecursionError),
    "an answer by name only": lambda _: type("Accepted", (), {"value": 1})(),
    "a refusal by name only": lambda _: type("Rejected", (), {"errors": ()})(),
    "an own class with a value": lambda _: OwnValue(),
    "an own class with errors": lambda _: OwnErrors(),
    "faults that call themselves a list": lambda _: Rejected(
        cast("tuple[object]", CallsItself(list))
    ),
    "a list that calls itself a tuple": lambda _: Rejected(
        cast("tuple[object]", Posing([WrongType()]))
    ),
}


@dataclass(frozen=True)
class Mistaken(FieldType[int, object]):
    """Honest for numbers; for text it makes its mistake."""

    mistake: str

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        if type(value) is int:
            return Accepted(value)
        return cast("Accepted[int]", MISTAKES[self.mistake](value))


@pytest.mark.parametrize("mistake", MISTAKES)
def test_a_mistake_in_a_kind_is_a_wrong_type_on_every_way(mistake: str) -> None:
    kind = Mistaken(mistake)

    def declare() -> type[Record]:
        class Sample(Record):
            count: Declared[int] = field(Mistaken(mistake), default=1)

        return Sample

    Sample = gives(declare)  # noqa: N806  # it is a record class
    schema = gives(schema_of, Sample)
    refused = refuses(RecordError, Sample, count="x")
    assert refused.errors == REFUSED
    claim = gives(eq, gives(record_from, Sample, {"count": "x"}), Rejected(REFUSED))
    assert claim
    claim = gives(eq, gives(schema.validate, {"count": "x"}), Rejected(REFUSED))
    assert claim
    wrong = Rejected((WrongType(),))
    claim = gives(eq, gives(schema.members[0].validate, "x"), wrong)
    assert claim
    claim = gives(kind.accepts, cast("int", "x"))
    assert claim is False
    built = gives(Kinds, (gives(ReadyKind, "x.mistaken", kind),))
    for null in (False, True):
        made = gives(built.build, "x.mistaken", {}, null=null)
        assert isinstance(made, Accepted)
        member = gives(Member, "count", made.value)
        claim = gives(eq, gives(member.validate, "x"), wrong)
        assert claim
    raised = refuses(DefinitionError, Member, "count", kind, default="x")
    claim = gives(contains, gives(str, raised), MADE_UP)
    assert claim
    held = gives(Values, (gives(Value, "count", "x", given=True),))
    refuses(TypeError, held.read_by, "count", kind)


def test_a_refusal_has_a_fault_inside_nullable_and_in_an_added_source() -> None:
    kind = Mistaken("a refusal without a fault")

    class Sample(Record):
        count: Declared[int | None] = field(gives(Nullable, kind), default=None)

    class Own(Record):
        name: Declared[str] = field(TextField(max_length=9), default="a")

    added = Schema("Custom", (Member("count", kind, default=1),))
    full = gives(gives(schema_of, Own).extended, "custom", added)
    refused = refuses(RecordError, Sample, count="x")
    assert refused.errors == REFUSED
    wrong = Rejected((Refused("custom.count", (WrongType(),)),))
    answer = gives(record_from, Own, {"custom.count": "x"}, full)
    claim = gives(eq, answer, wrong)
    assert claim, answer


def _raises(*_: object) -> int:
    raise RuntimeError


def _of_its_own(**answers: object) -> Callable[[], object]:
    """Give one fault in a tuple class that answers for itself as it is told."""
    of = type("Faults", (tuple,), {"__slots__": (), **answers})
    return lambda: of(("no",))


class NamedFaults(NamedTuple):
    first: object


#: One proper fault, in what is a tuple but not exactly one.
OWN: dict[str, Callable[[], object]] = {
    "plain": _of_its_own(),
    "named": lambda: NamedFaults("no"),
    "iter raises": _of_its_own(__iter__=_raises),
    "iter lies": _of_its_own(__iter__=lambda _: iter(())),
    "eq raises": _of_its_own(__eq__=_raises, __hash__=tuple.__hash__),
    "eq lies": _of_its_own(__eq__=lambda *_: True, __hash__=tuple.__hash__),
    "len raises": _of_its_own(__len__=_raises),
    "len lies": _of_its_own(__len__=lambda _: 0),
    "bool raises": _of_its_own(__bool__=_raises),
    "bool lies": _of_its_own(__bool__=lambda _: False),
    "ne raises": _of_its_own(__ne__=_raises),
    "ne lies": _of_its_own(__ne__=lambda *_: False),
    "hash raises": _of_its_own(__hash__=_raises),
    "hash lies": _of_its_own(__hash__=lambda _: 0),
    "repr raises": _of_its_own(__repr__=_raises),
    "repr lies": _of_its_own(__repr__=lambda _: "()"),
    "class raises": _of_its_own(__class__=property(_raises)),
    "class lies": _of_its_own(__class__=property(lambda _: tuple)),
}


@dataclass(frozen=True)
class Owning(FieldType[int, object]):
    """Takes numbers; refuses the rest with faults in a class of their own."""

    own: str

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        if type(value) is int:
            return Accepted(value)
        return Rejected(cast("tuple[object]", OWN[self.own]()))


def _just_wrong_type(faults: object) -> bool:
    if type(faults) is not tuple:
        return False
    held = cast("tuple[object, ...]", faults)
    return len(held) == 1 and type(held[0]) is WrongType


def _refuses_the_member(faults: object, key: str) -> bool:
    if type(faults) is not tuple:
        return False
    held = cast("tuple[object, ...]", faults)
    one = held[0]
    if len(held) != 1 or type(one) is not Refused:
        return False
    return one.name == key and _just_wrong_type(one.errors)


@pytest.mark.parametrize("own", OWN)
def test_a_tuple_of_a_class_of_its_own_is_no_proper_answer(own: str) -> None:
    kind = Owning(own)

    def declare() -> type[Record]:
        class Sample(Record):
            count: Declared[int] = field(Owning(own), default=1)

        return Sample

    def declare_nullable() -> type[Record]:
        class Sample(Record):
            count: Declared[int | None] = field(gives(Nullable, kind), default=None)

        return Sample

    sample, nullable = gives(declare), gives(declare_nullable)
    for record in (sample, nullable):
        refused = refuses(RecordError, record, count="x")
        claim = _refuses_the_member(refused.errors, "count")
        assert claim
        answer = gives(record_from, record, {"count": "x"})
        claim = isinstance(answer, Rejected)
        assert claim
        claim = _refuses_the_member(cast("Rejected[object]", answer).errors, "count")
        assert claim
    added = Schema("Custom", (Member("count", kind, default=1),))
    full = gives(gives(schema_of, sample).extended, "custom", added)
    answer = gives(record_from, sample, {"custom.count": "x"}, full)
    claim = isinstance(answer, Rejected)
    assert claim
    errors = cast("Rejected[object]", answer).errors
    claim = _refuses_the_member(errors, "custom.count")
    assert claim
    built = gives(Kinds, (gives(ReadyKind, "x.own", kind),))
    for null in (False, True):
        made = gives(built.build, "x.own", {}, null=null)
        claim = isinstance(made, Accepted)
        assert claim
        field_made = cast("Accepted[Owning]", made).value
        member = gives(Member, "count", field_made)
        judged = gives(member.validate, "x")
        claim = isinstance(judged, Rejected)
        assert claim
        claim = _just_wrong_type(cast("Rejected[object]", judged).errors)
        assert claim
    claim = gives(kind.accepts, cast("int", "x"))
    assert claim is False
    refuses(DefinitionError, Member, "count", kind, default="x")
    held = gives(Values, (gives(Value, "count", "x", given=True),))
    refuses(TypeError, held.read_by, "count", kind)


@dataclass(frozen=True)
class Stopping(FieldType[int, object]):
    """Raises what is no ``Exception``."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        raise Stop


def test_what_is_no_exception_goes_through() -> None:
    with pytest.raises(Stop):
        Member("count", Stopping()).validate(1)


@dataclass(frozen=True)
class Fails(FieldType[int, object]):
    """Raises for null and for everything else: it takes no null."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        raise ValueError(value)


def test_a_kind_that_raises_for_null_takes_no_null() -> None:
    built = gives(Kinds, (gives(ReadyKind, "x.fails", Fails()),))
    made = gives(built.build, "x.fails", {})
    assert isinstance(made, Accepted)
    member = gives(Member, "count", made.value)
    assert not gives(getattr, member, "takes_null")


@dataclass(frozen=True)
class Zeroless(FieldType[int, object]):
    """Answers that 0 is null."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        if type(value) is not int:
            return Rejected((WrongType(),))
        return Accepted(value) if value else cast("Accepted[int]", Accepted(None))


def test_a_default_that_counts_as_nothing_is_not_null() -> None:
    raised = refuses(DefinitionError, Member, "count", Zeroless(), default=0)
    claim = gives(contains, gives(str, raised), MADE_UP)
    assert claim


def test_no_answer_says_what_was_raised_and_nothing_else() -> None:
    for mistake, raised in (("int of text", "ValueError"), ("a number as faults", "")):
        claim = gives(eq, gives(ask, Mistaken(mistake), "x"), gives(NoAnswer, raised))
        assert claim
    claimed = gives(ask, Mistaken("faults that call themselves a list"), "x")
    claim = gives(eq, claimed, gives(NoAnswer, ""))
    assert claim
    for make in (NoAnswer, Caught):
        one = gives(make, "KeyError")
        claim = gives(eq, one, gives(make, "KeyError"))
        assert claim
        claim = gives(ne, one, gives(make, "ValueError"))
        assert claim


def _every(of: type[Exception]) -> list[type[Exception]]:
    """Give the class and every built-in one that stands on it, each once."""
    found = [of]
    for one in found:
        found += [
            under
            for under in one.__subclasses__()
            if under.__module__ == "builtins" and under not in found
        ]
    return found


#: Those that can't be made without saying anything.
NEEDS: dict[type[Exception], tuple[object, ...]] = {
    UnicodeDecodeError: ("utf-8", b"", 0, 1, "no"),
    UnicodeEncodeError: ("utf-8", "", 0, 1, "no"),
    UnicodeTranslateError: ("", 0, 1, "no"),
    ExceptionGroup: ("no", [ValueError()]),
}


@dataclass(frozen=True)
class Raising(FieldType[int, object]):
    """Raises what it is told to."""

    how: type[BaseException]
    said: tuple[object, ...] = ()

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        raise self.how(*self.said)


@pytest.mark.parametrize("how", _every(Exception), ids=lambda one: one.__name__)
def test_every_exception_of_python_is_caught(how: type[Exception]) -> None:
    kind = gives(Raising, how, NEEDS.get(how, ()))
    claim = gives(eq, gives(ask, kind, 1), gives(NoAnswer, how.__name__))
    assert claim


@pytest.mark.parametrize("how", [KeyboardInterrupt, SystemExit, GeneratorExit])
def test_what_is_no_exception_is_never_caught(how: type[BaseException]) -> None:
    kind = Raising(how)
    with pytest.raises(how):
        ask(kind, 1)


@dataclass(frozen=True)
class Noting(FieldType[int, object]):
    """Notes every question: what it says of itself, and every value it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[int]:
        self.asked.append("value_type")
        return int

    @property
    @override
    def written_type(self) -> type[object]:
        self.asked.append("written_type")
        return int

    @property
    @override
    def basic(self) -> "Noting":
        self.asked.append("basic")
        return self

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        self.asked.append(value)
        return Accepted(value) if type(value) is int else Rejected((WrongType(),))


def declared_once(*, default: bool) -> Counter[object]:
    """What a declaration asks: each thing once, null, and the default it has."""
    once: list[object] = ["value_type", "written_type", "basic", None]
    return Counter([*once, 7] if default else once)


def test_declaring_asks_a_kind_each_thing_once_and_never_about_missing() -> None:
    def needed() -> type[Record]:
        class Needed(Record):
            count: Declared[int] = field(Noting())

        return Needed

    def filled() -> type[Record]:
        class Filled(Record):
            count: Declared[int] = field(Noting(), default=7)

        return Filled

    Noting.asked.clear()
    gives(Member, "count", Noting())
    assert Counter(Noting.asked) == declared_once(default=False), Noting.asked
    Noting.asked.clear()
    gives(Member, "count", Noting(), default=7)
    assert Counter(Noting.asked) == declared_once(default=True), Noting.asked
    Noting.asked.clear()
    gives(needed)
    assert Counter(Noting.asked) == declared_once(default=False), Noting.asked
    Noting.asked.clear()
    gives(filled)
    assert Counter(Noting.asked) == declared_once(default=True), Noting.asked


def test_a_kind_is_never_asked_about_a_value_that_is_not_there() -> None:
    class Needed(Record):
        count: Declared[int] = field(Noting())

    class Filled(Record):
        count: Declared[int] = field(Noting(), default=7)

    needed = gives(Member, "count", Noting())
    filled = gives(Member, "count", Noting(), default=7)
    lacking = gives(Schema, "Made", (needed,))
    having = gives(Schema, "Made", (filled,))
    bare = cast("Callable[[], object]", Needed)
    refused = Rejected((IsMissing(),))
    left_out = Rejected((Refused("count", (IsMissing(),)),))
    Noting.asked.clear()

    answer = gives(needed.validate, MISSING)
    assert answer == refused
    assert Noting.asked == []
    answer = gives(lacking.validate, {})
    assert answer == left_out
    assert Noting.asked == []
    refuses(RecordError, bare)
    assert Noting.asked == []
    answer = gives(record_from, Needed, {})
    assert answer == left_out
    assert Noting.asked == []

    # A default that is taken is judged as a value is, and nothing else is asked.
    answer = gives(filled.validate, MISSING)
    assert answer == Accepted(7)
    assert Noting.asked == [7]
    Noting.asked.clear()
    gives(having.validate, {})
    assert Noting.asked == [7]
    Noting.asked.clear()
    gives(Filled)
    assert Noting.asked == [7]
    Noting.asked.clear()
    gives(record_from, Filled, {})
    assert Noting.asked == [7]


@dataclass(frozen=True)
class WrittenOtherwise(Noting):
    """Says another written type than that of its values."""

    @property
    @override
    def written_type(self) -> type[object]:
        return str


@dataclass(frozen=True)
class WithoutBasic(Noting):
    """Says that its basic field is a text."""

    @property
    @override
    def basic(self) -> "Noting":
        return cast("Noting", "none")


@dataclass(frozen=True)
class Unsaid(Noting):
    """Raises when it is asked how it is written."""

    @property
    @override
    def written_type(self) -> type[object]:
        raise RuntimeError


def test_no_refusal_asks_a_kind_about_a_value_that_is_not_there() -> None:
    class Needed(Record):
        count: Declared[int] = field(Noting())

    # A declaration that no class statement made.
    elsewhere: Declaration[int, int] = Declaration(Noting(), MISSING, None)

    # No class statement may say this (tools/declarations.py): it is made as data.
    def taken(names: dict[str, object]) -> None:
        names["__annotations__"] = {"count": Declared[int]}
        names["count"] = elsewhere

    def borrowed() -> type[Record]:
        return new_class("Borrowed", (Record,), exec_body=taken)

    def miswritten() -> type[Record]:
        kind = cast("FieldType[str, object]", Noting())

        class Miswritten(Record):
            count: Declared[str] = field(kind)

        return Miswritten

    member = gives(Member, "count", Noting())
    made = gives(Schema, "Made", (member,))
    longer = gives(made.extended, "hr", made)
    record = gives(Needed, count=1)
    own = "must be made by field(...) in this class itself"
    named = "must be ASCII letters, digits and _, starting with a letter"
    Noting.asked.clear()
    heard = [
        said(Member, "a", WrittenOtherwise()),
        said(Member, "a", WithoutBasic()),
        said(Member, "a", Unsaid()),
        said(Member, "no name", Noting()),
        said(borrowed),
        said(miswritten),
        said(Schema, "Made", (member, member)),
        said(longer.extended, "hr", made),
        said(record_from, Needed, {}, made),
        said(part_of, record, "hr", Needed),
    ]
    assert heard == [
        "DefinitionError: a: must be written as its own type",
        "DefinitionError: a: must have a basic field that can't change",
        "DefinitionError: a: must say what it is without raising",
        f"DefinitionError: no name: {named}",
        f"DefinitionError: count: {own}",
        "DefinitionError: count: must have its type written as Declared[int]",
        "DefinitionError: count: must be there once",
        "DefinitionError: hr: is already a source",
        "DefinitionError: Made: must be the schema of Needed, extended",
        "DefinitionError: hr: is not a part declared by Needed",
    ]
    answer = gives(made.validate, 7)
    assert answer == Rejected((WrongType(),))
    same = gives(record.__eq__, gives(Needed, count=1))
    assert same is True
    about_missing = [one for one in Noting.asked if one is MISSING]
    assert about_missing == []
