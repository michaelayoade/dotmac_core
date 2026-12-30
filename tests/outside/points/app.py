"""How an application uses the kind; both type checkers accept all of it."""

from typing import assert_type

from outside_points import Point, PointFault, PointField

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Record, SchemaFault
from dotmac_core.text_field import TextField

HOME = Point(0, 9)
GOOD = (Point(2, 3), HOME)
WRONG = (Point(10, 3), Point(3, -1), (2, 3), "2,3")


class Sample(Record):
    """Our own kind and one from elsewhere, side by side."""

    value: Declared[Point] = field(PointField())
    maybe: Declared[Point | None] = field(Nullable(PointField()))
    filled: Declared[Point] = field(PointField(), default=HOME)
    both: Declared[Point | None] = field(Nullable(PointField()), default=None)
    label: Declared[str] = field(TextField(max_length=9), default="a")


class Added(Record):
    """What a module adds."""

    value: Declared[Point] = field(PointField())
    maybe: Declared[Point | None] = field(Nullable(PointField()))
    filled: Declared[Point] = field(PointField(), default=HOME)
    both: Declared[Point | None] = field(Nullable(PointField()), default=None)


def make(value: Point) -> Sample:
    """Make one in code."""
    return Sample(value=value, maybe=None)


one = make(Point(2, 3))
assert_type(one.value, Point)
assert_type(one.maybe, Point | None)
assert_type(one.filled, Point)
assert_type(one.both, Point | None)
assert_type(PointField().validate(1), Accepted[Point] | Rejected[PointFault])
assert_type(record_from(Sample, {}), Accepted[Sample] | Rejected[SchemaFault])
assert_type(values_of(one).read_by("value", PointField()), Point | None)


def added(record: Sample) -> Point:
    """Read what the module added."""
    return part_of(record, "more", Added).value
