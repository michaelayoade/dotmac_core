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
    exact: Declared[Decimal | None] = field(Nullable(DecimalField(max_digits=5, decimal_places=2)))
    yes: Declared[bool | None] = field(Nullable(BooleanField()))
    day: Declared[date | None] = field(Nullable(DateField()))
    moment: Declared[datetime | None] = field(Nullable(DateTimeField()))
    key: Declared[UUID | None] = field(Nullable(UuidField()))
    state: Declared[State | None] = field(Nullable(ChoiceField(choices=State)))


class Preset(Record):
    """Each field with a default."""

    text: Declared[str] = field(TextField(max_length=9), default="a")
    whole: Declared[int] = field(IntegerField(minimum=0), default=1)
    exact: Declared[Decimal] = field(DecimalField(max_digits=5, decimal_places=2), default=Decimal(1))
    yes: Declared[bool] = field(BooleanField(), default=True)
    day: Declared[date] = field(DateField(), default=DAY)
    moment: Declared[datetime] = field(DateTimeField(), default=NOW)
    key: Declared[UUID] = field(UuidField(), default=KEY)
    state: Declared[State] = field(ChoiceField(choices=State), default=State.OPEN)


class Both(Record):
    """Each field in ``Nullable``, with a default."""

    text: Declared[str | None] = field(Nullable(TextField(max_length=9)), default=None)
    whole: Declared[int | None] = field(Nullable(IntegerField(minimum=0)), default=None)
    exact: Declared[Decimal | None] = field(Nullable(DecimalField(max_digits=5, decimal_places=2)), default=None)
    yes: Declared[bool | None] = field(Nullable(BooleanField()), default=None)
    day: Declared[date | None] = field(Nullable(DateField()), default=None)
    moment: Declared[datetime | None] = field(Nullable(DateTimeField()), default=None)
    key: Declared[UUID | None] = field(Nullable(UuidField()), default=None)
    state: Declared[State | None] = field(Nullable(ChoiceField(choices=State)), default=None)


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
MaySayNone(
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
Both(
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
