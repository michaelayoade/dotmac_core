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

#: Python's types whose values can never change, and hold nothing else.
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

#: What Python itself keeps on a choice and what leads back to the enumeration.
_PYTHONS_OWN: Final = frozenset({"__objclass__", "_inverted_"})

# The same functions, with a result that has to be looked at before it is used.
_held_by: Final[Callable[[object], object]] = vars
_read: Final[Callable[[object, str, object], object]] = getattr
_type_of: Final[Callable[[object], type[object]]] = type

#: What makes every genuine enumeration class.
_MAKER: Final = _type_of(Enum)


def _is_enumeration(choices: object) -> bool:
    return issubclass(type(choices), _MAKER)


def _is_one_of(kind: object, kinds: tuple[type[object], ...]) -> bool:
    return any(kind is one for one in kinds)


def _are_held(held: object) -> TypeGuard[Mapping[str, object]]:
    return type(held) is dict


def _is_group(value: object) -> TypeGuard[tuple[object, ...] | frozenset[object]]:
    return _is_one_of(type(value), (tuple, frozenset))


def _is_fixed(value: object) -> bool:
    """Say whether a value, and everything inside it, can never change."""
    if _is_group(value):
        return all(map(_is_fixed, value))
    if _is_enumeration(type(value)):
        return _is_fixed_choice(value)
    return _is_one_of(type(value), _FIXED)


def _is_fixed_choice(choice: object) -> bool:
    kind = type(choice)
    # A choice can be a list itself, or keep something in slots.
    if not _is_one_of(_read(kind, "_member_type_", None), _FIXED):
        return False
    if any(_read(one, "__slots__", ()) for one in kind.__mro__):
        return False
    held = _held_by(choice)
    return _are_held(held) and all(
        _is_fixed(value) for name, value in held.items() if name not in _PYTHONS_OWN
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceField[E: Enum](FieldType[E, ChoiceFault]):
    """Accept one of the choices, unchanged, and nothing else."""

    choices: type[E]
    #: The choices at the moment of declaration: an enumeration can be changed.
    _kept: tuple[E, ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        genuine = _is_enumeration(self.choices) and self.choices is not Missing
        kept = tuple(self.choices.__members__.values()) if genuine else ()
        if not kept or any(type(one) is not self.choices for one in kept):
            raise DefinitionError(
                setting="choices", rule="must be an enumeration with choices"
            )
        if not all(map(_is_fixed_choice, kept)):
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
