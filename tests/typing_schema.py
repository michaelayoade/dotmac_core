"""Every kind of field in a record, in every form, for both type checkers."""

from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from typing import assert_type
from uuid import UUID

from dotmac_core.boolean_field import BooleanFault, BooleanField
from dotmac_core.choice_field import ChoiceFault, ChoiceField
from dotmac_core.date_field import DateFault, DateField
from dotmac_core.datetime_field import DateTimeFault, DateTimeField
from dotmac_core.decimal_field import DecimalFault, DecimalField
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.integer_field import IntegerFault, IntegerField
from dotmac_core.optional import Optional, WithDefault
from dotmac_core.schema import Record, Schema, SchemaFault, Values, schema_of
from dotmac_core.text_field import TextFault, TextField
from dotmac_core.uuid_field import UuidFault, UuidField

DAY = date(2026, 1, 1)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
KEY = UUID(int=1)


class State(Enum):
    """A list of choices."""

    OPEN = "open"
    CLOSED = "closed"


class Plain(Record):
    """Each field alone."""

    text: TextField = TextField(max_length=9)
    whole: IntegerField = IntegerField(minimum=0)
    exact: DecimalField = DecimalField(max_digits=5, decimal_places=2)
    yes: BooleanField = BooleanField()
    day: DateField = DateField()
    moment: DateTimeField = DateTimeField()
    key: UuidField = UuidField()
    state: ChoiceField[State] = ChoiceField(choices=State)


class MayBeEmpty(Record):
    """Each field in ``Optional``."""

    text: Optional[str, TextFault] = Optional(TextField(max_length=9))
    whole: Optional[int, IntegerFault] = Optional(IntegerField(minimum=0))
    exact: Optional[Decimal, DecimalFault] = Optional(
        DecimalField(max_digits=5, decimal_places=2)
    )
    yes: Optional[bool, BooleanFault] = Optional(BooleanField())
    day: Optional[date, DateFault] = Optional(DateField())
    moment: Optional[datetime, DateTimeFault] = Optional(DateTimeField())
    key: Optional[UUID, UuidFault] = Optional(UuidField())
    state: Optional[State, ChoiceFault] = Optional(ChoiceField(choices=State))


class Preset(Record):
    """Each field in ``WithDefault``."""

    text: WithDefault[str, TextFault] = WithDefault(
        TextField(max_length=9), default="a"
    )
    whole: WithDefault[int, IntegerFault] = WithDefault(
        IntegerField(minimum=0), default=1
    )
    exact: WithDefault[Decimal, DecimalFault] = WithDefault(
        DecimalField(max_digits=5, decimal_places=2), default=Decimal(1)
    )
    yes: WithDefault[bool, BooleanFault] = WithDefault(BooleanField(), default=True)
    day: WithDefault[date, DateFault] = WithDefault(DateField(), default=DAY)
    moment: WithDefault[datetime, DateTimeFault] = WithDefault(
        DateTimeField(), default=NOW
    )
    key: WithDefault[UUID, UuidFault] = WithDefault(UuidField(), default=KEY)
    state: WithDefault[State, ChoiceFault] = WithDefault(
        ChoiceField(choices=State), default=State.OPEN
    )


class Both(Record):
    """Each field in both."""

    text: WithDefault[str | None, TextFault] = WithDefault(
        Optional(TextField(max_length=9)), default=None
    )
    whole: WithDefault[int | None, IntegerFault] = WithDefault(
        Optional(IntegerField(minimum=0)), default=None
    )
    exact: WithDefault[Decimal | None, DecimalFault] = WithDefault(
        Optional(DecimalField(max_digits=5, decimal_places=2)), default=None
    )
    yes: WithDefault[bool | None, BooleanFault] = WithDefault(
        Optional(BooleanField()), default=None
    )
    day: WithDefault[date | None, DateFault] = WithDefault(
        Optional(DateField()), default=None
    )
    moment: WithDefault[datetime | None, DateTimeFault] = WithDefault(
        Optional(DateTimeField()), default=None
    )
    key: WithDefault[UUID | None, UuidFault] = WithDefault(
        Optional(UuidField()), default=None
    )
    state: WithDefault[State | None, ChoiceFault] = WithDefault(
        Optional(ChoiceField(choices=State)), default=None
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
empty = MayBeEmpty(
    text=None,
    whole=None,
    exact=None,
    yes=None,
    day=None,
    moment=None,
    key=None,
    state=None,
)
filled = MayBeEmpty(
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
assert_type(Plain.text, TextField)
assert_type(plain.whole, int)
assert_type(Plain.whole, IntegerField)
assert_type(plain.exact, Decimal)
assert_type(Plain.exact, DecimalField)
assert_type(plain.yes, bool)
assert_type(Plain.yes, BooleanField)
assert_type(plain.day, date)
assert_type(Plain.day, DateField)
assert_type(plain.moment, datetime)
assert_type(Plain.moment, DateTimeField)
assert_type(plain.key, UUID)
assert_type(Plain.key, UuidField)
assert_type(plain.state, State)
assert_type(Plain.state, ChoiceField[State])
assert_type(empty.text, str | None)
assert_type(MayBeEmpty.text, Optional[str, TextFault])
assert_type(empty.whole, int | None)
assert_type(MayBeEmpty.whole, Optional[int, IntegerFault])
assert_type(empty.exact, Decimal | None)
assert_type(MayBeEmpty.exact, Optional[Decimal, DecimalFault])
assert_type(empty.yes, bool | None)
assert_type(MayBeEmpty.yes, Optional[bool, BooleanFault])
assert_type(empty.day, date | None)
assert_type(MayBeEmpty.day, Optional[date, DateFault])
assert_type(empty.moment, datetime | None)
assert_type(MayBeEmpty.moment, Optional[datetime, DateTimeFault])
assert_type(empty.key, UUID | None)
assert_type(MayBeEmpty.key, Optional[UUID, UuidFault])
assert_type(empty.state, State | None)
assert_type(MayBeEmpty.state, Optional[State, ChoiceFault])
assert_type(preset.text, str)
assert_type(Preset.text, WithDefault[str, TextFault])
assert_type(preset.whole, int)
assert_type(Preset.whole, WithDefault[int, IntegerFault])
assert_type(preset.exact, Decimal)
assert_type(Preset.exact, WithDefault[Decimal, DecimalFault])
assert_type(preset.yes, bool)
assert_type(Preset.yes, WithDefault[bool, BooleanFault])
assert_type(preset.day, date)
assert_type(Preset.day, WithDefault[date, DateFault])
assert_type(preset.moment, datetime)
assert_type(Preset.moment, WithDefault[datetime, DateTimeFault])
assert_type(preset.key, UUID)
assert_type(Preset.key, WithDefault[UUID, UuidFault])
assert_type(preset.state, State)
assert_type(Preset.state, WithDefault[State, ChoiceFault])
assert_type(both.text, str | None)
assert_type(Both.text, WithDefault[str | None, TextFault])
assert_type(both.whole, int | None)
assert_type(Both.whole, WithDefault[int | None, IntegerFault])
assert_type(both.exact, Decimal | None)
assert_type(Both.exact, WithDefault[Decimal | None, DecimalFault])
assert_type(both.yes, bool | None)
assert_type(Both.yes, WithDefault[bool | None, BooleanFault])
assert_type(both.day, date | None)
assert_type(Both.day, WithDefault[date | None, DateFault])
assert_type(both.moment, datetime | None)
assert_type(Both.moment, WithDefault[datetime | None, DateTimeFault])
assert_type(both.key, UUID | None)
assert_type(Both.key, WithDefault[UUID | None, UuidFault])
assert_type(both.state, State | None)
assert_type(Both.state, WithDefault[State | None, ChoiceFault])
assert_type(schema_of(Plain), Schema)
assert_type(schema_of(Plain).validate({}), Accepted[Values] | Rejected[SchemaFault])


class Grading(Record):
    """Declared by a module, for a record that it doesn't know."""

    grade: TextField = TextField(max_length=2)


extended = schema_of(Plain).extended("hr", schema_of(Grading))
assert_type(extended, Schema)
assert_type(Grading.grade, TextField)
assert_type(Grading(grade="A").grade, str)
assert_type(Plain.text, TextField)
answer = extended.validate({"hr.grade": "A"})
if isinstance(answer, Accepted):
    assert_type(answer.value.read("hr.grade", str), str | None)
    assert_type(answer.value.read("custom.size", int), int | None)
