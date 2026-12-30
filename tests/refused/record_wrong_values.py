from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from dotmac_core.boolean_field import BooleanFault, BooleanField
from dotmac_core.choice_field import ChoiceFault, ChoiceField
from dotmac_core.date_field import DateFault, DateField
from dotmac_core.datetime_field import DateTimeFault, DateTimeField
from dotmac_core.decimal_field import DecimalFault, DecimalField
from dotmac_core.integer_field import IntegerFault, IntegerField
from dotmac_core.optional import Optional, WithDefault
from dotmac_core.schema import Record
from dotmac_core.text_field import TextFault, TextField
from dotmac_core.uuid_field import UuidFault, UuidField


class State(Enum):
    OPEN = "open"


class Plain(Record):
    text: TextField = TextField(max_length=9)
    integer: IntegerField = IntegerField(minimum=0)
    decimal: DecimalField = DecimalField(max_digits=5, decimal_places=2)
    boolean: BooleanField = BooleanField()
    date: DateField = DateField()
    datetime: DateTimeField = DateTimeField()
    uuid: UuidField = UuidField()
    choice: ChoiceField[State] = ChoiceField(choices=State)


class MayBeEmpty(Record):
    text: Optional[str, TextFault] = Optional(TextField(max_length=9))
    integer: Optional[int, IntegerFault] = Optional(IntegerField(minimum=0))
    decimal: Optional[Decimal, DecimalFault] = Optional(DecimalField(max_digits=5, decimal_places=2))
    boolean: Optional[bool, BooleanFault] = Optional(BooleanField())
    date: Optional[date, DateFault] = Optional(DateField())
    datetime: Optional[datetime, DateTimeFault] = Optional(DateTimeField())
    uuid: Optional[UUID, UuidFault] = Optional(UuidField())
    choice: Optional[State, ChoiceFault] = Optional(ChoiceField(choices=State))


class Preset(Record):
    text: WithDefault[str, TextFault] = WithDefault(TextField(max_length=9), default="a")
    integer: WithDefault[int, IntegerFault] = WithDefault(IntegerField(minimum=0), default=1)
    decimal: WithDefault[Decimal, DecimalFault] = WithDefault(DecimalField(max_digits=5, decimal_places=2), default=Decimal(1))
    boolean: WithDefault[bool, BooleanFault] = WithDefault(BooleanField(), default=True)
    date: WithDefault[date, DateFault] = WithDefault(DateField(), default=date(2026, 1, 1))
    datetime: WithDefault[datetime, DateTimeFault] = WithDefault(DateTimeField(), default=datetime.max)
    uuid: WithDefault[UUID, UuidFault] = WithDefault(UuidField(), default=UUID(int=1))
    choice: WithDefault[State, ChoiceFault] = WithDefault(ChoiceField(choices=State), default=State.OPEN)


Plain(
    text=1,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    integer="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    decimal=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    boolean="yes",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    date="2026-01-01",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    datetime=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
    uuid="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    choice="open",  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
MayBeEmpty(
    text=1,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    integer="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    decimal=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    boolean="yes",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    date="2026-01-01",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    datetime=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
    uuid="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    choice="open",  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
Preset(
    text=1,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    integer="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    decimal=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    boolean="yes",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    date="2026-01-01",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    datetime=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
    uuid="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    choice="open",  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
Plain(
    text=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    integer=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    decimal=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    boolean=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    date=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    datetime=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    uuid=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    choice=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
Preset(
    text=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    integer=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    decimal=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    boolean=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    date=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    datetime=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    uuid=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    choice=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
