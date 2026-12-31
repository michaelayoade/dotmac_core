"""A log of walks."""

from datetime import date, datetime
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


class Surface(Enum):
    PATH = "path"
    GRASS = "grass"


class Walk(Record):
    """One walk: a field of each built-in kind, and a remark that may be null."""

    title: Declared[str] = field(TextField(min_length=2, max_length=40))
    steps: Declared[int] = field(IntegerField(minimum=1, maximum=100_000))
    kilometres: Declared[Decimal] = field(DecimalField(max_digits=4, decimal_places=1))
    dog_came: Declared[bool] = field(BooleanField(), default=False)
    day: Declared[date] = field(DateField())
    started: Declared[datetime] = field(DateTimeField())
    key: Declared[UUID] = field(UuidField())
    surface: Declared[Surface] = field(ChoiceField(choices=Surface))
    remark: Declared[str | None] = field(Nullable(TextField(max_length=80)))
