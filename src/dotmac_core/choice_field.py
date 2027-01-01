"""One required choice from a fixed list."""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Final, final, override

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Missing,
    Rejected,
    absence,
)
from dotmac_core.unchangeable import holds_only_fixed

type ChoiceFault = Absence

# The same function, with a result that has to be looked at before it is used.
_type_of: Final[Callable[[object], type[object]]] = type

#: What makes every enumeration class.
_MAKER: Final = _type_of(Enum)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceField[E: Enum](FieldType[E, ChoiceFault]):
    """Accept one of the choices, unchanged, and nothing else."""

    choices: type[E]
    #: The choices at the moment of declaration.
    _kept: tuple[E, ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        genuine = issubclass(type(self.choices), _MAKER)
        kept = tuple(self.choices.__members__.values()) if genuine else ()
        if not kept or self.choices is Missing:
            raise DefinitionError(
                setting="choices", rule="must be an enumeration with choices"
            )
        if not holds_only_fixed(kept):  # together: each is looked at once
            raise DefinitionError(
                setting="choices", rule="must hold only what can't change"
            )
        object.__setattr__(self, "_kept", kept)

    @property
    @override
    def value_type(self) -> type[E]:
        """The type of an accepted value."""
        return self.choices

    @override
    def validate(self, value: object) -> Accepted[E] | Rejected[ChoiceFault]:
        """Say whether the value may be used, and if not, why."""
        for choice in self._kept:
            if value is choice:
                return Accepted(choice)
        return absence(value)
