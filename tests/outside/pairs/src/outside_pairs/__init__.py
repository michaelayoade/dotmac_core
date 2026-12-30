"""A second kind from elsewhere, whose type has brackets."""

from dataclasses import dataclass
from typing import Final, TypeGuard, final, override

from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.kinds import ReadyKind

TWO: Final = 2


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
        if not _is_tuple(value) or len(value) != TWO:
            return absence(value)
        first, second = value
        if type(first) is not int or type(second) is not int:
            return absence(value)
        return Accepted((first, second))


KIND = ReadyKind("pairs.pair", PairField())
