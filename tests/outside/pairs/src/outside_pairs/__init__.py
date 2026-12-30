"""A second kind from elsewhere, whose type has brackets."""

from dataclasses import dataclass
from typing import TypeGuard, final, override

from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.kinds import ReadyKind


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


@final
@dataclass(frozen=True, slots=True)
class PairField(FieldType[tuple[int, int], Absence]):
    """Accept two whole numbers."""

    @property
    @override
    def value_type(self) -> type[object]:
        """The class of an accepted value."""
        return tuple

    @override
    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        """Say whether the value may be used, and if not, why."""
        match value:
            case (first, second) if _is_tuple(value):
                if type(first) is int and type(second) is int:
                    return Accepted((first, second))
                return absence(value)
            case _:
                return absence(value)


KIND = ReadyKind("pairs.pair", PairField())
