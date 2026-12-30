"""Records, as both type checkers see them."""

from typing import assert_type

from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.values import Values

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, RecordError, SchemaFault, schema_of
from dotmac_core.text_field import TextField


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
    assert_type(values_of(answer.value).read("custom.shade", str), str | None)

try:
    Example(name="a", note=None)
except RecordError as fault:
    assert_type(fault.errors, tuple[SchemaFault, ...])
