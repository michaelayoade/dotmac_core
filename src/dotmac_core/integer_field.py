"""One required whole number."""

from dataclasses import dataclass
from typing import Final, Literal, final

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    Rejected,
    absence,
    check_required,
    check_whole,
)

#: The ends of a signed number of 64 bits.
LOWEST: Final = -(2**63)
HIGHEST: Final = 2**63 - 1


@final
@dataclass(frozen=True, slots=True)
class TooSmall:
    """The number is below the lowest allowed."""

    minimum: int


@final
@dataclass(frozen=True, slots=True)
class TooLarge:
    """The number is above the highest allowed."""

    maximum: int


type IntegerFault = Absence | TooSmall | TooLarge


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class IntegerField:
    """Accept a whole number between two limits, unchanged, and nothing else."""

    required: Literal[True]
    minimum: int = LOWEST
    maximum: int = HIGHEST

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        check_required(self.required)
        for setting, limit in (("minimum", self.minimum), ("maximum", self.maximum)):
            check_whole(setting, limit)
            if not LOWEST <= limit <= HIGHEST:
                raise DefinitionError(setting, "must fit in 64 bits")
        if self.maximum < self.minimum:
            raise DefinitionError(setting="maximum", rule="is below minimum")

    def validate(self, value: object) -> Accepted[int] | Rejected[IntegerFault]:
        """Say whether the value may be used, and if not, why."""
        # ``True`` is a kind of ``int`` in Python, and not a number here.
        if type(value) is not int:
            return absence(value)
        if value < self.minimum:
            return Rejected((TooSmall(self.minimum),))
        if value > self.maximum:
            return Rejected((TooLarge(self.maximum),))
        return Accepted(value)
