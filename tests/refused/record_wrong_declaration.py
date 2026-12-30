from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField

DAY = date(2026, 1, 1)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
KEY = UUID(int=1)


class State(Enum):
    """A list of choices."""

    OPEN = "open"
    CLOSED = "closed"


class Narrower(Record):
    text: Declared[str] = field(Nullable(TextField(max_length=9)))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    whole: Declared[int] = field(Nullable(IntegerField(minimum=0)))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    exact: Declared[Decimal] = field(Nullable(DecimalField(max_digits=5, decimal_places=2)))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    yes: Declared[bool] = field(Nullable(BooleanField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    day: Declared[date] = field(Nullable(DateField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    moment: Declared[datetime] = field(Nullable(DateTimeField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    key: Declared[UUID] = field(Nullable(UuidField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    state: Declared[State] = field(Nullable(ChoiceField(choices=State)))  # expect-mypy: arg-type expect-pyright: reportAssignmentType


class Wider(Record):
    text: Declared[str | None] = field(TextField(max_length=9))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    whole: Declared[int | None] = field(IntegerField(minimum=0))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    exact: Declared[Decimal | None] = field(DecimalField(max_digits=5, decimal_places=2))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    yes: Declared[bool | None] = field(BooleanField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    day: Declared[date | None] = field(DateField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    moment: Declared[datetime | None] = field(DateTimeField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    key: Declared[UUID | None] = field(UuidField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    state: Declared[State | None] = field(ChoiceField(choices=State))  # expect-mypy: arg-type expect-pyright: reportAssignmentType


class WiderWithDefault(Record):
    text: Declared[str | None] = field(TextField(max_length=9), default="a")  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    whole: Declared[int | None] = field(IntegerField(minimum=0), default=1)  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    exact: Declared[Decimal | None] = field(DecimalField(max_digits=5, decimal_places=2), default=Decimal(1))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    yes: Declared[bool | None] = field(BooleanField(), default=True)  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    day: Declared[date | None] = field(DateField(), default=DAY)  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    moment: Declared[datetime | None] = field(DateTimeField(), default=NOW)  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    key: Declared[UUID | None] = field(UuidField(), default=KEY)  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    state: Declared[State | None] = field(ChoiceField(choices=State), default=State.OPEN)  # expect-mypy: arg-type expect-pyright: reportAssignmentType


class NoFactory(Record):
    text: Declared[str] = TextField(max_length=9)  # expect-mypy: assignment expect-pyright: reportAssignmentType
    whole: Declared[int] = IntegerField(minimum=0)  # expect-mypy: assignment expect-pyright: reportAssignmentType
    exact: Declared[Decimal] = DecimalField(max_digits=5, decimal_places=2)  # expect-mypy: assignment expect-pyright: reportAssignmentType
    yes: Declared[bool] = BooleanField()  # expect-mypy: assignment expect-pyright: reportAssignmentType
    day: Declared[date] = DateField()  # expect-mypy: assignment expect-pyright: reportAssignmentType
    moment: Declared[datetime] = DateTimeField()  # expect-mypy: assignment expect-pyright: reportAssignmentType
    key: Declared[UUID] = UuidField()  # expect-mypy: assignment expect-pyright: reportAssignmentType
    state: Declared[State] = ChoiceField(choices=State)  # expect-mypy: assignment expect-pyright: reportAssignmentType


class WrongDefault(Record):
    text: Declared[str] = field(TextField(max_length=9), default=1)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole: Declared[int] = field(IntegerField(minimum=0), default="1")  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact: Declared[Decimal] = field(DecimalField(max_digits=5, decimal_places=2), default=1.5)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes: Declared[bool] = field(BooleanField(), default="yes")  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day: Declared[date] = field(DateField(), default="2026")  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment: Declared[datetime] = field(DateTimeField(), default=date(2026, 1, 1))  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key: Declared[UUID] = field(UuidField(), default="1")  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state: Declared[State] = field(ChoiceField(choices=State), default="open")  # expect-mypy: arg-type expect-pyright: reportArgumentType


class NullDefault(Record):
    text: Declared[str] = field(TextField(max_length=9), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    whole: Declared[int] = field(IntegerField(minimum=0), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    exact: Declared[Decimal] = field(DecimalField(max_digits=5, decimal_places=2), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    yes: Declared[bool] = field(BooleanField(), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    day: Declared[date] = field(DateField(), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    moment: Declared[datetime] = field(DateTimeField(), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    key: Declared[UUID] = field(UuidField(), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    state: Declared[State] = field(ChoiceField(choices=State), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
