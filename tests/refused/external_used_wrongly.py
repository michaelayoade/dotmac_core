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
    other: Declared[int] = field(PointField())  # expect-mypy: assignment expect-pyright: reportAssignmentType
    wider: Declared[Point | None] = field(PointField())  # expect-mypy: assignment expect-pyright: reportAssignmentType
    narrow: Declared[Point] = field(Nullable(PointField()))  # expect-mypy: assignment expect-pyright: reportAssignmentType
    default: Declared[Point] = field(PointField(), default=1)  # expect-mypy: assignment expect-pyright: reportAssignmentType
    null: Declared[Point] = field(PointField(), default=None)  # expect-mypy: assignment expect-pyright: reportAssignmentType


Sample()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Sample(origin=(1, 2))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Sample(origin=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
faults: Accepted[Point] | Rejected[str] = PointField().validate(1)  # expect-mypy: assignment expect-pyright: reportAssignmentType
