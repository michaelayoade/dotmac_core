"""One required choice from a fixed list."""

from dataclasses import dataclass
from enum import Enum
from typing import Literal, final

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    Rejected,
    absence,
    check_required,
)

type ChoiceFault = Absence


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceField[E: Enum]:
    """Accept one of the choices, unchanged, and nothing else."""

    required: Literal[True]
    choices: type[E]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        check_required(self.required)
        if not self._has_choices():
            raise DefinitionError(
                setting="choices", rule="must be an enumeration with choices"
            )

    def _has_choices(self) -> bool:
        # Only an enumeration holds things of its own type.
        try:
            return any(type(one) is self.choices for one in self.choices)
        except TypeError:  # it can't be gone through at all
            return False

    def validate(self, value: object) -> Accepted[E] | Rejected[ChoiceFault]:
        """Say whether the value may be used, and if not, why."""
        for choice in self.choices:
            if value is choice:
                return Accepted(choice)
        return absence(value)
