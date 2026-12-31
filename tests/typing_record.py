"""Records, as both type checkers see them."""

from datetime import date, datetime
from decimal import Decimal
from typing import assert_never, assert_type
from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, Rejected, WrongType
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import (
    Record,
    RecordError,
    Refused,
    SchemaFault,
    UnknownField,
    schema_of,
)
from dotmac_core.text_field import TextField
from dotmac_core.values import Values


class Example(Record):
    """Every form of a field."""

    name: Declared[str] = field(TextField(max_length=9))
    note: Declared[str | None] = field(Nullable(TextField(max_length=9)))
    size: Declared[int] = field(IntegerField(), default=1)


class Grading(Record):
    """Declared by a module."""

    grade: Declared[str] = field(TextField(max_length=2))


one = Example(name="a", note=None)
assert_type(one.name, str)
assert_type(one.note, str | None)
assert_type(one.size, int)

full = schema_of(Example).extended("hr", schema_of(Grading))
answer = record_from(Example, {"name": "a"}, full)
assert_type(answer, Accepted[Example] | Rejected[SchemaFault])
if isinstance(answer, Accepted):
    assert_type(answer.value, Example)
    assert_type(answer.value.name, str)
    assert_type(part_of(answer.value, "hr", Grading), Grading)
    assert_type(part_of(answer.value, "hr", Grading).grade, str)
    assert_type(values_of(answer.value), Values)
    held = values_of(answer.value)
    assert_type(held.read("custom.shade", str), str | None)
    assert_type(held.read("custom.size", int), int | None)
    assert_type(held.read("custom.price", Decimal), Decimal | None)
    assert_type(held.read("custom.yes", bool), bool | None)
    assert_type(held.read("custom.day", date), date | None)
    assert_type(held.read("custom.moment", datetime), datetime | None)
    assert_type(held.read("custom.key", UUID), UUID | None)
    assert_type(held.read("custom.other", Example), object)

try:
    Example(name="a", note=None)
except RecordError as fault:
    assert_type(fault.errors, tuple[SchemaFault, ...])

# Data from outside is anything at all, and the faults are these three.
assert_type(record_from(Example, None), Accepted[Example] | Rejected[SchemaFault])


def told(fault: SchemaFault) -> str:
    match fault:
        case Refused(name=name) | UnknownField(name=name):
            return name
        case WrongType():
            return ""
        case _:
            assert_never(fault)
