"""Every kind of field in a record, in every form, for both type checkers."""

from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from typing import assert_type, override
from uuid import UUID

from dotmac_core.values import Values

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, FieldType, Rejected
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, Schema, SchemaFault, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField

DAY = date(2026, 1, 1)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
KEY = UUID(int=1)


class State(Enum):
    """A list of choices."""

    OPEN = "open"
    CLOSED = "closed"


class Plain(Record):
    """Each field alone."""

    text: Declared[str] = field(TextField(max_length=9))
    whole: Declared[int] = field(IntegerField(minimum=0))
    exact: Declared[Decimal] = field(DecimalField(max_digits=5, decimal_places=2))
    yes: Declared[bool] = field(BooleanField())
    day: Declared[date] = field(DateField())
    moment: Declared[datetime] = field(DateTimeField())
    key: Declared[UUID] = field(UuidField())
    state: Declared[State] = field(ChoiceField(choices=State))


class MaySayNone(Record):
    """Each field in ``Nullable``."""

    text: Declared[str | None] = field(Nullable(TextField(max_length=9)))
    whole: Declared[int | None] = field(Nullable(IntegerField(minimum=0)))
    exact: Declared[Decimal | None] = field(
        Nullable(DecimalField(max_digits=5, decimal_places=2))
    )
    yes: Declared[bool | None] = field(Nullable(BooleanField()))
    day: Declared[date | None] = field(Nullable(DateField()))
    moment: Declared[datetime | None] = field(Nullable(DateTimeField()))
    key: Declared[UUID | None] = field(Nullable(UuidField()))
    state: Declared[State | None] = field(Nullable(ChoiceField(choices=State)))


class Preset(Record):
    """Each field with a default."""

    text: Declared[str] = field(TextField(max_length=9), default="a")
    whole: Declared[int] = field(IntegerField(minimum=0), default=1)
    exact: Declared[Decimal] = field(
        DecimalField(max_digits=5, decimal_places=2), default=Decimal(1)
    )
    yes: Declared[bool] = field(BooleanField(), default=True)
    day: Declared[date] = field(DateField(), default=DAY)
    moment: Declared[datetime] = field(DateTimeField(), default=NOW)
    key: Declared[UUID] = field(UuidField(), default=KEY)
    state: Declared[State] = field(ChoiceField(choices=State), default=State.OPEN)


class Both(Record):
    """Each field in ``Nullable``, with a default."""

    text: Declared[str | None] = field(Nullable(TextField(max_length=9)), default=None)
    whole: Declared[int | None] = field(Nullable(IntegerField(minimum=0)), default=None)
    exact: Declared[Decimal | None] = field(
        Nullable(DecimalField(max_digits=5, decimal_places=2)), default=None
    )
    yes: Declared[bool | None] = field(Nullable(BooleanField()), default=None)
    day: Declared[date | None] = field(Nullable(DateField()), default=None)
    moment: Declared[datetime | None] = field(Nullable(DateTimeField()), default=None)
    key: Declared[UUID | None] = field(Nullable(UuidField()), default=None)
    state: Declared[State | None] = field(
        Nullable(ChoiceField(choices=State)), default=None
    )


plain = Plain(
    text="a",
    whole=1,
    exact=Decimal(1),
    yes=True,
    day=DAY,
    moment=NOW,
    key=KEY,
    state=State.OPEN,
)
empty = MaySayNone(
    text=None,
    whole=None,
    exact=None,
    yes=None,
    day=None,
    moment=None,
    key=None,
    state=None,
)
filled = MaySayNone(
    text="a",
    whole=1,
    exact=Decimal(1),
    yes=True,
    day=DAY,
    moment=NOW,
    key=KEY,
    state=State.OPEN,
)
preset = Preset()
said = Preset(
    text="a",
    whole=1,
    exact=Decimal(1),
    yes=True,
    day=DAY,
    moment=NOW,
    key=KEY,
    state=State.OPEN,
)
both = Both()
said_empty = Both(
    text=None,
    whole=None,
    exact=None,
    yes=None,
    day=None,
    moment=None,
    key=None,
    state=None,
)
said_filled = Both(
    text="a",
    whole=1,
    exact=Decimal(1),
    yes=True,
    day=DAY,
    moment=NOW,
    key=KEY,
    state=State.OPEN,
)
assert_type(plain.text, str)
assert_type(Plain.text, Declared[str])
assert_type(plain.whole, int)
assert_type(Plain.whole, Declared[int])
assert_type(plain.exact, Decimal)
assert_type(Plain.exact, Declared[Decimal])
assert_type(plain.yes, bool)
assert_type(Plain.yes, Declared[bool])
assert_type(plain.day, date)
assert_type(Plain.day, Declared[date])
assert_type(plain.moment, datetime)
assert_type(Plain.moment, Declared[datetime])
assert_type(plain.key, UUID)
assert_type(Plain.key, Declared[UUID])
assert_type(plain.state, State)
assert_type(Plain.state, Declared[State])
assert_type(empty.text, str | None)
assert_type(MaySayNone.text, Declared[str | None])
assert_type(empty.whole, int | None)
assert_type(MaySayNone.whole, Declared[int | None])
assert_type(empty.exact, Decimal | None)
assert_type(MaySayNone.exact, Declared[Decimal | None])
assert_type(empty.yes, bool | None)
assert_type(MaySayNone.yes, Declared[bool | None])
assert_type(empty.day, date | None)
assert_type(MaySayNone.day, Declared[date | None])
assert_type(empty.moment, datetime | None)
assert_type(MaySayNone.moment, Declared[datetime | None])
assert_type(empty.key, UUID | None)
assert_type(MaySayNone.key, Declared[UUID | None])
assert_type(empty.state, State | None)
assert_type(MaySayNone.state, Declared[State | None])
assert_type(preset.text, str)
assert_type(Preset.text, Declared[str])
assert_type(preset.whole, int)
assert_type(Preset.whole, Declared[int])
assert_type(preset.exact, Decimal)
assert_type(Preset.exact, Declared[Decimal])
assert_type(preset.yes, bool)
assert_type(Preset.yes, Declared[bool])
assert_type(preset.day, date)
assert_type(Preset.day, Declared[date])
assert_type(preset.moment, datetime)
assert_type(Preset.moment, Declared[datetime])
assert_type(preset.key, UUID)
assert_type(Preset.key, Declared[UUID])
assert_type(preset.state, State)
assert_type(Preset.state, Declared[State])
assert_type(both.text, str | None)
assert_type(Both.text, Declared[str | None])
assert_type(both.whole, int | None)
assert_type(Both.whole, Declared[int | None])
assert_type(both.exact, Decimal | None)
assert_type(Both.exact, Declared[Decimal | None])
assert_type(both.yes, bool | None)
assert_type(Both.yes, Declared[bool | None])
assert_type(both.day, date | None)
assert_type(Both.day, Declared[date | None])
assert_type(both.moment, datetime | None)
assert_type(Both.moment, Declared[datetime | None])
assert_type(both.key, UUID | None)
assert_type(Both.key, Declared[UUID | None])
assert_type(both.state, State | None)
assert_type(Both.state, Declared[State | None])
assert_type(schema_of(Plain), Schema)
assert_type(schema_of(Plain).validate({}), Accepted[Values] | Rejected[SchemaFault])


class Grading(Record):
    """Declared by a module, for a record that it doesn't know."""

    grade: Declared[str] = field(TextField(max_length=2))


extended = schema_of(Plain).extended("hr", schema_of(Grading))
assert_type(extended, Schema)
assert_type(Grading.grade, Declared[str])
assert_type(Grading(grade="A").grade, str)
assert_type(Plain.text, Declared[str])
answer = extended.validate({"hr.grade": "A"})
if isinstance(answer, Accepted):
    assert_type(answer.value.read("hr.grade", str), str | None)
    assert_type(answer.value.read("custom.size", int), int | None)


class Point:
    """A value of a type that the package doesn't know."""


class PointField(FieldType[Point, str]):
    """A kind from elsewhere. The program refuses it until K05.1."""

    @property
    @override
    def value_type(self) -> type[Point]:
        """The type of an accepted value."""
        return Point

    @override
    def validate(self, value: object) -> Accepted[Point] | Rejected[str]:
        """Say whether the value may be used."""
        return Accepted(value) if isinstance(value, Point) else Rejected(("no",))


class Place(Record):
    """A kind from elsewhere needs no list to be understood."""

    at: Declared[Point] = field(PointField())
    was: Declared[Point | None] = field(Nullable(PointField()), default=None)


assert_type(Place(at=Point()).at, Point)
assert_type(Place(at=Point()).was, Point | None)
