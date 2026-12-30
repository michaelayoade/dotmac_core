"""One required choice from a fixed list."""

from dataclasses import dataclass
from enum import Enum
from typing import Self, final

from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    DefinitionError,
    InRecord,
    Rejected,
    absence,
)

type ChoiceFault = Absence


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceField[E: Enum](InRecord[E]):
    """Accept one of the choices, unchanged, and nothing else."""

    choices: type[E]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        if not self._has_choices():
            raise DefinitionError(
                setting="choices", rule="must be an enumeration with choices"
            )

    def _has_choices(self) -> bool:
        # Only an enumeration has members of its own type.
        try:
            members = self.choices.__members__.values()
        except AttributeError:
            return False
        return MISSING not in members and any(
            type(one) is self.choices for one in members
        )

    @property
    def value_type(self) -> type[E]:
        """The type of an accepted value."""
        return self.choices

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[E] | Rejected[ChoiceFault]:
        """Say whether the value may be used, and if not, why."""
        for choice in self.choices.__members__.values():
            if value is choice:
                return Accepted(choice)
        return absence(value)
