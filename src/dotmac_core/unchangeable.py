"""What can't change once it was made: the settings of a field, and values."""

from abc import abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, fields
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Final, Protocol, TypeGuard, runtime_checkable
from uuid import UUID

#: Python's types whose values never change, and hold nothing else.
FIXED: Final[frozenset[type[object]]] = frozenset(
    {type(None), bool, int, float, str, bytes, Decimal, date, UUID}
)

# The same functions, with a result that has to be looked at before it is used.
_held_by: Final[Callable[[object], Mapping[str, object]]] = vars
_part_of: Final[Callable[[object, str], object]] = getattr
_CLASS: Final[type[object]] = type


@runtime_checkable
class _Rules(Protocol):
    """How a data class was made."""

    frozen: bool
    eq: bool


class _Part(Protocol):
    @property
    @abstractmethod
    def name(self) -> str:
        """The name of a part."""

    @property
    @abstractmethod
    def compare(self) -> bool:
        """Whether it counts when two are compared."""


@dataclass
class _Data:
    """Stands for any data class."""


def is_group(value: object) -> TypeGuard[tuple[object, ...] | frozenset[object]]:
    """Say whether it is one of Python's groups that never change."""
    return type(value) in {tuple, frozenset}


def _is_class(value: object) -> TypeGuard[type[object]]:
    return isinstance(value, _CLASS)


def _is_made_frozen(kind: type[object]) -> TypeGuard[type[_Data]]:
    # Its own rules, not inherited ones: a class on a frozen one isn't frozen.
    rules = _held_by(kind).get("__dataclass_params__")
    return isinstance(rules, _Rules) and rules.frozen and rules.eq


def _parts(kind: type[object]) -> tuple[str, ...] | None:
    """Name the parts of a frozen data class; ``None`` if it is something else."""
    if not _is_made_frozen(kind):
        return None
    parts: tuple[_Part, ...] = fields(kind)
    if all(part.compare or part.name.startswith("_") for part in parts):
        return tuple(part.name for part in parts)
    return None


def _inside(value: object) -> tuple[object, ...] | None:
    """Give what a value holds; ``None`` if it can change itself."""
    if isinstance(value, Enum) or _is_class(value) or type(value) in FIXED:
        return ()
    if type(value) is datetime:
        return () if type(value.tzinfo) in {type(None), timezone} else None
    if is_group(value):
        return tuple(value)
    names = _parts(type(value))
    return None if names is None else tuple(_part_of(value, one) for one in names)


def cannot_change(value: object) -> bool:
    """Say whether a value, and everything inside it, stays as it is."""
    waiting = [value]
    while waiting:
        inside = _inside(waiting.pop())
        if inside is None:
            return False
        waiting += inside
    return True


def makes_unchangeable(kind: object) -> bool:
    """Say whether something is a type whose values can't change themselves."""
    return _is_class(kind) and (
        kind in FIXED | {datetime} or issubclass(kind, Enum) or _parts(kind) is not None
    )
