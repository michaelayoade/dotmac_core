"""One required whole number."""

from dataclasses import dataclass
from typing import Final, Self, final

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    InRecord,
    Rejected,
    TooLarge,
    TooSmall,
    absence,
    check_order,
    check_whole,
    outside,
)

#: The ends of a signed number of 64 bits.
LOWEST: Final = -(2**63)
HIGHEST: Final = 2**63 - 1


type IntegerFault = Absence | TooSmall[int] | TooLarge[int]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class IntegerField(InRecord[int]):
    """Accept a whole number between two limits, unchanged, and nothing else."""

    minimum: int = LOWEST
    maximum: int = HIGHEST

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        for setting, limit in (("minimum", self.minimum), ("maximum", self.maximum)):
            check_whole(setting, limit)
            if not LOWEST <= limit <= HIGHEST:
                raise DefinitionError(setting, "must fit in 64 bits")
        check_order(self.minimum, self.maximum)

    @property
    def value_type(self) -> type[int]:
        """The type of an accepted value."""
        return int

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[int] | Rejected[IntegerFault]:
        """Say whether the value may be used, and if not, why."""
        # ``True`` is a kind of ``int`` in Python, and not a number here.
        if type(value) is not int:
            return absence(value)
        errors = outside(value, self.minimum, self.maximum)
        return Rejected(errors) if errors else Accepted(value)
