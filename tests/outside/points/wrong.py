from outside_points import Point, PointField

from dotmac_core.declared import Declared, field
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record

HERE = field(PointField())  # expect-declarations: place


class Sample(Record):
    value: Declared[Point] = field(PointField())
    indirect: Declared[Point] = HERE  # expect-declarations: form


class Wrong(Record):
    other: Declared[int] = field(PointField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    wider: Declared[Point | None] = field(PointField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    narrow: Declared[Point] = field(Nullable(PointField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    default: Declared[Point] = field(PointField(), default=1)  # expect-mypy: arg-type expect-pyright: reportArgumentType


Sample()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Sample(value=(1, 2))  # expect-mypy: arg-type expect-pyright: reportArgumentType
