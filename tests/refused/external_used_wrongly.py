from dataclasses import dataclass
from typing import final, override

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record


@final
@dataclass(frozen=True, slots=True)
class Point:
    x: int


@final
@dataclass(frozen=True, slots=True)
class PointField(FieldType[Point, Absence]):
    @property
    @override
    def value_type(self) -> type[Point]:
        return Point

    @override
    def validate(self, value: object) -> Accepted[Point] | Rejected[Absence]:
        return Accepted(value) if type(value) is Point else absence(value)


HERE = field(PointField())  # expect-declarations: place


class Sample(Record):
    origin: Declared[Point] = field(PointField())
    indirect: Declared[Point] = HERE  # expect-declarations: form


class Wrong(Record):
    other: Declared[int] = field(PointField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    wider: Declared[Point | None] = field(PointField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    narrow: Declared[Point] = field(Nullable(PointField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    default: Declared[Point] = field(PointField(), default=1)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    null: Declared[Point] = field(PointField(), default=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType


Sample()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Sample(origin=(1, 2))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Sample(origin=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
faults: Accepted[Point] | Rejected[str] = PointField().validate(1)  # expect-mypy: assignment expect-pyright: reportAssignmentType


@final
@dataclass(frozen=True, slots=True)
class PairField(FieldType[tuple[int, int], Absence]):
    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        return absence(value)


class Paired(Record):
    right: Declared[tuple[int, int]] = field(PairField())
    texts: Declared[tuple[str, str]] = field(PairField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    wider: Declared[tuple[int, ...]] = field(PairField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    wider_or_null: Declared[tuple[int, ...] | None] = field(Nullable(PairField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    longer: Declared[tuple[int, int, int]] = field(PairField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    default: Declared[tuple[int, int]] = field(PairField(), default=(1,))  # expect-mypy: arg-type expect-pyright: reportArgumentType


def read(one: Paired) -> str:
    first: str = one.right[0]  # expect-mypy: assignment expect-pyright: reportAssignmentType
    return first
