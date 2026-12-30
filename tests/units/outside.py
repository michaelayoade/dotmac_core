"""A kind of field as another package would make it."""

from dataclasses import dataclass
from typing import final

from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence


@final
@dataclass(frozen=True, slots=True)
class Point:
    """A place on a small map."""

    x: int
    y: int


@final
@dataclass(frozen=True, slots=True)
class OutOfRange:
    """A coordinate is outside the map; which value it had is not said."""

    coordinate: str


type PointFault = Absence | OutOfRange


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PointField(FieldType[Point, PointFault]):
    """Accept a point on the map."""

    highest: int = 9

    @property
    def value_type(self) -> type[Point]:
        """The type of an accepted value."""
        return Point

    def validate(self, value: object) -> Accepted[Point] | Rejected[PointFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not Point:
            return absence(value)
        if type(value.x) is not int or type(value.y) is not int:
            return absence(value)
        errors = tuple(
            OutOfRange(name)
            for name, one in (("x", value.x), ("y", value.y))
            if not 0 <= one <= self.highest
        )
        return Rejected(errors) if errors else Accepted(value)
