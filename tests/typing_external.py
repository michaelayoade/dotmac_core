"""A kind of field from another package, as both type checkers see it."""

from dataclasses import dataclass
from typing import Final, TypeGuard, assert_type, final, override

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import Record, SchemaFault


@final
@dataclass(frozen=True, slots=True)
class Point:
    """A place on a small map."""

    x: int
    y: int


@final
@dataclass(frozen=True, slots=True)
class OutOfRange:
    """A coordinate is outside the map."""

    coordinate: str


type PointFault = Absence | OutOfRange


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PointField(FieldType[Point, PointFault]):
    """Accept a point on the map."""

    highest: int = 9

    @property
    @override
    def value_type(self) -> type[Point]:
        """The type of an accepted value."""
        return Point

    @override
    def validate(self, value: object) -> Accepted[Point] | Rejected[PointFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not Point:
            return absence(value)
        if value.x > self.highest:
            return Rejected((OutOfRange("x"),))
        return Accepted(value)


TWO: Final = 2


def _is_group(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


class Sample(Record):
    """Every form of a field, of a kind from elsewhere."""

    origin: Declared[Point] = field(PointField())
    some: Declared[Point | None] = field(Nullable(PointField()))
    home: Declared[Point] = field(PointField(), default=Point(1, 1))
    both: Declared[Point | None] = field(Nullable(PointField()), default=None)


one = Sample(origin=Point(2, 3), some=None)
assert_type(Sample.origin, Declared[Point])
assert_type(one.origin, Point)
assert_type(one.some, Point | None)
assert_type(one.home, Point)
assert_type(one.both, Point | None)
assert_type(PointField().validate(1), Accepted[Point] | Rejected[PointFault])
assert_type(
    Nullable(PointField()).validate(1), Accepted[Point | None] | Rejected[PointFault]
)
assert_type(record_from(Sample, {}), Accepted[Sample] | Rejected[SchemaFault])


@final
@dataclass(frozen=True, slots=True)
class PairField(FieldType[tuple[int, int], Absence]):
    """Accept two whole numbers."""

    @property
    @override
    def value_type(self) -> type[object]:
        """The class of an accepted value."""
        return tuple

    @property
    @override
    def written_type(self) -> type[tuple[int, int]]:
        """The type as it is written."""
        return tuple[int, int]

    @override
    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        """Say whether the value may be used, and if not, why."""
        if not _is_group(value) or len(value) != TWO:
            return absence(value)
        first, second = value
        if type(first) is not int or type(second) is not int:
            return absence(value)
        return Accepted((first, second))


class Paired(Record):
    """A type with brackets, in every form."""

    size: Declared[tuple[int, int]] = field(PairField())
    most: Declared[tuple[int, int] | None] = field(Nullable(PairField()), default=None)
    least: Declared[tuple[int, int]] = field(PairField(), default=(0, 0))


two = Paired(size=(1, 2))
assert_type(Paired.size, Declared[tuple[int, int]])
assert_type(Paired.most, Declared[tuple[int, int] | None])
assert_type(two.size, tuple[int, int])
assert_type(two.most, tuple[int, int] | None)
assert_type(two.least, tuple[int, int])
assert_type(values_of(two).read_by("size", PairField()), tuple[int, int] | None)
assert_type(values_of(two).read_by("name", PointField()), Point | None)
