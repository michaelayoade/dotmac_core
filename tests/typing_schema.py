"""Every kind of field in a record, in every form, for both type checkers."""

from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from typing import assert_type
from uuid import UUID

from dotmac_core.schema import Record, Schema, schema_of

from dotmac_core.boolean_field import BooleanFault, BooleanField
from dotmac_core.choice_field import ChoiceFault, ChoiceField
from dotmac_core.date_field import DateFault, DateField
from dotmac_core.datetime_field import DateTimeFault, DateTimeField
from dotmac_core.decimal_field import DecimalFault, DecimalField
from dotmac_core.integer_field import IntegerFault, IntegerField
from dotmac_core.optional import Optional, WithDefault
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
    integer: IntegerField = IntegerField(minimum=0)
    decimal: DecimalField = DecimalField(max_digits=5, decimal_places=2)
    boolean: BooleanField = BooleanField()
    date: DateField = DateField()
    datetime: DateTimeField = DateTimeField()
    uuid: UuidField = UuidField()
    choice: ChoiceField[State] = ChoiceField(choices=State)


class MayBeEmpty(Record):
    """Each field in ``Optional``."""

    text: Optional[str, TextFault] = Optional(TextField(max_length=9))
    integer: Optional[int, IntegerFault] = Optional(IntegerField(minimum=0))
    decimal: Optional[Decimal, DecimalFault] = Optional(
        DecimalField(max_digits=5, decimal_places=2)
    )
    boolean: Optional[bool, BooleanFault] = Optional(BooleanField())
    date: Optional[date, DateFault] = Optional(DateField())
    datetime: Optional[datetime, DateTimeFault] = Optional(DateTimeField())
    uuid: Optional[UUID, UuidFault] = Optional(UuidField())
    choice: Optional[State, ChoiceFault] = Optional(ChoiceField(choices=State))


class Preset(Record):
    """Each field in ``WithDefault``."""

    text: WithDefault[str, TextFault] = WithDefault(
        TextField(max_length=9), default="a"
    )
    integer: WithDefault[int, IntegerFault] = WithDefault(
        IntegerField(minimum=0), default=1
    )
    decimal: WithDefault[Decimal, DecimalFault] = WithDefault(
        DecimalField(max_digits=5, decimal_places=2), default=Decimal(1)
    )
    boolean: WithDefault[bool, BooleanFault] = WithDefault(BooleanField(), default=True)
    date: WithDefault[date, DateFault] = WithDefault(DateField(), default=DAY)
    datetime: WithDefault[datetime, DateTimeFault] = WithDefault(
        DateTimeField(), default=NOW
    )
    uuid: WithDefault[UUID, UuidFault] = WithDefault(UuidField(), default=KEY)
    choice: WithDefault[State, ChoiceFault] = WithDefault(
        ChoiceField(choices=State), default=State.OPEN
    )


class Both(Record):
    """Each field in both."""

    text: WithDefault[str | None, TextFault] = WithDefault(
        Optional(TextField(max_length=9)), default=None
    )
    integer: WithDefault[int | None, IntegerFault] = WithDefault(
        Optional(IntegerField(minimum=0)), default=None
    )
    decimal: WithDefault[Decimal | None, DecimalFault] = WithDefault(
        Optional(DecimalField(max_digits=5, decimal_places=2)), default=None
    )
    boolean: WithDefault[bool | None, BooleanFault] = WithDefault(
        Optional(BooleanField()), default=None
    )
    date: WithDefault[date | None, DateFault] = WithDefault(
        Optional(DateField()), default=None
    )
    datetime: WithDefault[datetime | None, DateTimeFault] = WithDefault(
        Optional(DateTimeField()), default=None
    )
    uuid: WithDefault[UUID | None, UuidFault] = WithDefault(
        Optional(UuidField()), default=None
    )
    choice: WithDefault[State | None, ChoiceFault] = WithDefault(
        Optional(ChoiceField(choices=State)), default=None
    )


plain = Plain(
    text="a",
    integer=1,
    decimal=Decimal(1),
    boolean=True,
    date=DAY,
    datetime=NOW,
    uuid=KEY,
    choice=State.OPEN,
)
empty = MayBeEmpty(
    text=None,
    integer=None,
    decimal=None,
    boolean=None,
    date=None,
    datetime=None,
    uuid=None,
    choice=None,
)
filled = MayBeEmpty(
    text="a",
    integer=1,
    decimal=Decimal(1),
    boolean=True,
    date=DAY,
    datetime=NOW,
    uuid=KEY,
    choice=State.OPEN,
)
preset = Preset()
said = Preset(
    text="a",
    integer=1,
    decimal=Decimal(1),
    boolean=True,
    date=DAY,
    datetime=NOW,
    uuid=KEY,
    choice=State.OPEN,
)
both = Both()
said_empty = Both(
    text=None,
    integer=None,
    decimal=None,
    boolean=None,
    date=None,
    datetime=None,
    uuid=None,
    choice=None,
)
said_filled = Both(
    text="a",
    integer=1,
    decimal=Decimal(1),
    boolean=True,
    date=DAY,
    datetime=NOW,
    uuid=KEY,
    choice=State.OPEN,
)
assert_type(plain.text, str)
assert_type(Plain.text, TextField)
assert_type(plain.integer, int)
assert_type(Plain.integer, IntegerField)
assert_type(plain.decimal, Decimal)
assert_type(Plain.decimal, DecimalField)
assert_type(plain.boolean, bool)
assert_type(Plain.boolean, BooleanField)
assert_type(plain.date, date)
assert_type(Plain.date, DateField)
assert_type(plain.datetime, datetime)
assert_type(Plain.datetime, DateTimeField)
assert_type(plain.uuid, UUID)
assert_type(Plain.uuid, UuidField)
assert_type(plain.choice, State)
assert_type(Plain.choice, ChoiceField[State])
assert_type(empty.text, str | None)
assert_type(MayBeEmpty.text, Optional[str, TextFault])
assert_type(empty.integer, int | None)
assert_type(MayBeEmpty.integer, Optional[int, IntegerFault])
assert_type(empty.decimal, Decimal | None)
assert_type(MayBeEmpty.decimal, Optional[Decimal, DecimalFault])
assert_type(empty.boolean, bool | None)
assert_type(MayBeEmpty.boolean, Optional[bool, BooleanFault])
assert_type(empty.date, date | None)
assert_type(MayBeEmpty.date, Optional[date, DateFault])
assert_type(empty.datetime, datetime | None)
assert_type(MayBeEmpty.datetime, Optional[datetime, DateTimeFault])
assert_type(empty.uuid, UUID | None)
assert_type(MayBeEmpty.uuid, Optional[UUID, UuidFault])
assert_type(empty.choice, State | None)
assert_type(MayBeEmpty.choice, Optional[State, ChoiceFault])
assert_type(preset.text, str)
assert_type(Preset.text, WithDefault[str, TextFault])
assert_type(preset.integer, int)
assert_type(Preset.integer, WithDefault[int, IntegerFault])
assert_type(preset.decimal, Decimal)
assert_type(Preset.decimal, WithDefault[Decimal, DecimalFault])
assert_type(preset.boolean, bool)
assert_type(Preset.boolean, WithDefault[bool, BooleanFault])
assert_type(preset.date, date)
assert_type(Preset.date, WithDefault[date, DateFault])
assert_type(preset.datetime, datetime)
assert_type(Preset.datetime, WithDefault[datetime, DateTimeFault])
assert_type(preset.uuid, UUID)
assert_type(Preset.uuid, WithDefault[UUID, UuidFault])
assert_type(preset.choice, State)
assert_type(Preset.choice, WithDefault[State, ChoiceFault])
assert_type(both.text, str | None)
assert_type(Both.text, WithDefault[str | None, TextFault])
assert_type(both.integer, int | None)
assert_type(Both.integer, WithDefault[int | None, IntegerFault])
assert_type(both.decimal, Decimal | None)
assert_type(Both.decimal, WithDefault[Decimal | None, DecimalFault])
assert_type(both.boolean, bool | None)
assert_type(Both.boolean, WithDefault[bool | None, BooleanFault])
assert_type(both.date, date | None)
assert_type(Both.date, WithDefault[date | None, DateFault])
assert_type(both.datetime, datetime | None)
assert_type(Both.datetime, WithDefault[datetime | None, DateTimeFault])
assert_type(both.uuid, UUID | None)
assert_type(Both.uuid, WithDefault[UUID | None, UuidFault])
assert_type(both.choice, State | None)
assert_type(Both.choice, WithDefault[State | None, ChoiceFault])
assert_type(schema_of(Plain), Schema)
