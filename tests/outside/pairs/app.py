"""How an application uses the kind; both type checkers accept all of it."""

from typing import assert_type

from outside_pairs import PairField

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Absence, Accepted, Rejected
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Record, SchemaFault
from dotmac_core.text_field import TextField

HOME = (0, -9)
GOOD = ((2, 3), HOME)
WRONG = ((1,), (1, 2, 3), (1, "2"), (1, True), [1, 2])


class Sample(Record):
    """Our own kind and one from elsewhere, side by side."""

    value: Declared[tuple[int, int]] = field(PairField())
    maybe: Declared[tuple[int, int] | None] = field(Nullable(PairField()))
    filled: Declared[tuple[int, int]] = field(PairField(), default=HOME)
    both: Declared[tuple[int, int] | None] = field(Nullable(PairField()), default=None)
    label: Declared[str] = field(TextField(max_length=9), default="a")


class Added(Record):
    """What a module adds."""

    value: Declared[tuple[int, int]] = field(PairField())
    maybe: Declared[tuple[int, int] | None] = field(Nullable(PairField()))
    filled: Declared[tuple[int, int]] = field(PairField(), default=HOME)
    both: Declared[tuple[int, int] | None] = field(Nullable(PairField()), default=None)


def make(value: tuple[int, int]) -> Sample:
    """Make one in code."""
    return Sample(value=value, maybe=None)


one = make((2, 3))
assert_type(one.value, tuple[int, int])
assert_type(one.maybe, tuple[int, int] | None)
assert_type(one.filled, tuple[int, int])
assert_type(one.both, tuple[int, int] | None)
assert_type(PairField().validate(1), Accepted[tuple[int, int]] | Rejected[Absence])
assert_type(record_from(Sample, {}), Accepted[Sample] | Rejected[SchemaFault])
assert_type(values_of(one).read_by("value", PairField()), tuple[int, int] | None)


def added(record: Sample) -> tuple[int, int]:
    """Read what the module added."""
    return part_of(record, "more", Added).value
