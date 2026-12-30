"""One required choice from a fixed list."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Final, TypeGuard, final, override
from uuid import UUID

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Missing,
    Rejected,
    absence,
)

type ChoiceFault = Absence

#: Python's types whose values never change, and hold nothing else.
_FIXED: Final[tuple[type[object], ...]] = (
    type(None),
    bool,
    int,
    float,
    str,
    bytes,
    Decimal,
    date,
    UUID,
    object,
)

# The same functions, with a result that has to be looked at before it is used.
_held_by: Final[Callable[[object], object]] = vars
_type_of: Final[Callable[[object], type[object]]] = type

#: What makes every enumeration class.
_MAKER: Final = _type_of(Enum)


def _are_names(held: object) -> TypeGuard[Mapping[str, object]]:
    return type(held) is dict


def _is_group(value: object) -> TypeGuard[tuple[object, ...] | frozenset[object]]:
    return type(value) in (tuple, frozenset)


def _is_fixed(value: object) -> bool:
    """Say whether a value, and everything inside it, never changes."""
    waiting = [value]
    while waiting:
        one = waiting.pop()
        if isinstance(one, Enum) or type(one) in _FIXED:
            continue
        if not _is_group(one):
            return False
        waiting += one
    return True


def _holds_only_fixed(choice: object) -> bool:
    """Look at the value of a choice, and at what ``__init__`` put on it."""
    held = _held_by(choice)
    return _are_names(held) and all(
        _is_fixed(value)
        for name, value in held.items()
        if name == "_value_" or not name.startswith("_")
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceField[E: Enum](FieldType[E, ChoiceFault]):
    """Accept one of the choices, unchanged, and nothing else."""

    choices: type[E]
    #: The choices at the moment of declaration.
    _kept: tuple[E, ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        genuine = isinstance(self.choices, _MAKER)
        kept = tuple(self.choices.__members__.values()) if genuine else ()
        if not kept or self.choices is Missing:
            raise DefinitionError(
                setting="choices", rule="must be an enumeration with choices"
            )
        if not all(map(_holds_only_fixed, kept)):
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
