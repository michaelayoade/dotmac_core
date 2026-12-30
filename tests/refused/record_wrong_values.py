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
    whole: IntegerField = IntegerField(minimum=0)
    exact: DecimalField = DecimalField(max_digits=5, decimal_places=2)
    yes: BooleanField = BooleanField()
    day: DateField = DateField()
    moment: DateTimeField = DateTimeField()
    key: UuidField = UuidField()
    state: ChoiceField[State] = ChoiceField(choices=State)


class MayBeEmpty(Record):
    text: Optional[str, TextFault] = Optional(TextField(max_length=9))
    whole: Optional[int, IntegerFault] = Optional(IntegerField(minimum=0))
    exact: Optional[Decimal, DecimalFault] = Optional(DecimalField(max_digits=5, decimal_places=2))
    yes: Optional[bool, BooleanFault] = Optional(BooleanField())
    day: Optional[date, DateFault] = Optional(DateField())
    moment: Optional[datetime, DateTimeFault] = Optional(DateTimeField())
    key: Optional[UUID, UuidFault] = Optional(UuidField())
    state: Optional[State, ChoiceFault] = Optional(ChoiceField(choices=State))


class Preset(Record):
    text: WithDefault[str, TextFault] = WithDefault(TextField(max_length=9), default="a")
    whole: WithDefault[int, IntegerFault] = WithDefault(IntegerField(minimum=0), default=1)
    exact: WithDefault[Decimal, DecimalFault] = WithDefault(DecimalField(max_digits=5, decimal_places=2), default=Decimal(1))
    yes: WithDefault[bool, BooleanFault] = WithDefault(BooleanField(), default=True)
    day: WithDefault[date, DateFault] = WithDefault(DateField(), default=date(2026, 1, 1))
    moment: WithDefault[datetime, DateTimeFault] = WithDefault(DateTimeField(), default=datetime.max)
    key: WithDefault[UUID, UuidFault] = WithDefault(UuidField(), default=UUID(int=1))
    state: WithDefault[State, ChoiceFault] = WithDefault(ChoiceField(choices=State), default=State.OPEN)


Plain(
    text=1,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes="yes",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day="2026-01-01",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state="open",  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
MayBeEmpty(
    text=1,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes="yes",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day="2026-01-01",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state="open",  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
Preset(
    text=1,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes="yes",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day="2026-01-01",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key="1",  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state="open",  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
Plain(
    text=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
Preset(
    text=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state=None,  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
