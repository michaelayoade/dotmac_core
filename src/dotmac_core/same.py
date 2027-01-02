"""Whether two values are the same, where Python takes some for equal."""

from collections.abc import Callable
from dataclasses import dataclass, is_dataclass
from decimal import Decimal
from enum import Enum
from itertools import zip_longest
from types import UnionType
from typing import Final, Literal, TypeGuard, Union
from uuid import UUID

from dotmac_core.fields import before_brackets, in_brackets, is_class
from dotmac_core.unchangeable import Said, carried

# The same function, with a result that has to be looked at before it is used.
part_of: Final[Callable[[object, str], object]] = getattr
_CLASS: Final[type[object]] = type
#: Stands where one of two values has no part. No value can hold it.
_NOTHING: Final = object()
_attribute: Final[Callable[[object, str, object], object]] = getattr
_UNION: Final[object] = Union
_LITERAL: Final[object] = Literal
#: All that a type with brackets says, such as ``Annotated`` or ``*tuple[int]``.
_SAID: Final = ("__origin__", "__args__", "__metadata__", "__unpacked__")


@dataclass
class Data:
    """Stands for any data class."""


def is_data(value: object) -> TypeGuard[Data]:
    """Say whether it is a value of a data class."""
    # By its class alone: asking the value itself would run its ``__class__``.
    kind = type(value)
    return is_dataclass(kind) and not issubclass(kind, _CLASS)


def is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    """Say whether it is exactly a tuple."""
    return type(value) is tuple


def is_set(value: object) -> TypeGuard[frozenset[object]]:
    """Say whether it is exactly a frozen set."""
    return type(value) is frozenset


def _pairs(one: object, other: object) -> list[tuple[object, object]] | None:
    """Give what has to be the same inside two values; ``None`` for simple ones."""
    if is_tuple(one) and is_tuple(other):
        return list(zip_longest(one, other, fillvalue=_NOTHING))
    if is_set(one) and is_set(other):
        same = {part: part for part in other}
        inside = [(part, same.get(part, _NOTHING)) for part in one]
        return [(len(one), len(other)), *inside]
    if _is_said(one):
        return _of_kinds(one, other)
    # ``==`` leaves out a UUID's ``is_safe``, and a data class the parts it names so.
    if is_data(one) or issubclass(type(one), UUID):
        return _by_name(one, other)
    return None


def _is_said(value: object) -> TypeGuard[Said]:
    return type(value) is Said


def _of_kinds(one: Said, other: object) -> list[tuple[object, object]]:
    """Pair what two kinds said of themselves; written types are compared as types."""
    mine, theirs = carried(one), carried(other)
    del mine["written_type"], theirs["written_type"]
    written = _is_said(other) and is_same_type(one.written_type, other.written_type)
    return [(True, written), *((mine[name], theirs[name]) for name in mine)]


def _by_name(one: object, other: object) -> list[tuple[object, object]]:
    """Pair all that two values carry; what only one carries is like nothing."""
    mine, theirs = carried(one), carried(other)
    return [
        (mine.get(name, _NOTHING), theirs.get(name, _NOTHING)) for name in mine | theirs
    ]


def _differ(one: object, other: object) -> bool:
    if type(one) is Decimal:  # it shows all it says, and some can't be compared
        return repr(one) != repr(other)
    # A whole number has one form only, and a very long one can't be shown.
    return one != other or (type(one) is not int and repr(one) != repr(other))


def is_union(written: object) -> bool:
    """Say whether it is a union, in either of Python's two ways."""
    return isinstance(written, UnionType) or before_brackets(written) is _UNION


def _is_literal(written: object) -> bool:
    return before_brackets(written) is _LITERAL


def _all_among(some: tuple[object, ...], others: tuple[object, ...]) -> bool:
    return all(any(is_same_type(one, other) for other in others) for one in some)


def _is_list(value: object) -> TypeGuard[list[object]]:
    return type(value) is list


def is_same_type(one: object, other: object) -> bool:
    """Say whether two written types are the same, each class in them by identity.

    ``==`` asks the metaclass, which may take one class for another.
    """
    if one is other or is_class(one) or is_class(other):
        return one is other
    either = is_union(one) and is_union(other)
    if either or (_is_literal(one) and _is_literal(other)):
        # In any order, and none is hashed.
        first, second = in_brackets(one), in_brackets(other)
        return _all_among(first, second) and _all_among(second, first)
    if type(one) is not type(other):
        return False
    # ``Callable[[int], str]`` holds a list; with a tuple it is another type.
    if (is_tuple(one) and is_tuple(other)) or (_is_list(one) and _is_list(other)):
        return len(one) == len(other) and all(map(is_same_type, one, other))
    if before_brackets(one) is None:
        return one == other
    return all(
        is_same_type(_attribute(one, name, None), _attribute(other, name, None))
        for name in _SAID
    )


def _is_one(value: object) -> bool:
    return is_class(value) or issubclass(type(value), Enum)


def is_same(one: object, other: object) -> bool:
    """Compare class and form of every part too, not only whether they are equal.

    ``True == 1`` and ``Decimal("1.0") == Decimal("1.00")``, but a field may well
    treat them otherwise.
    """
    waiting = [(one, other)]
    # A value can hold itself. Kept with the values, so no number is used again.
    seen: dict[tuple[int, int], tuple[object, object]] = {}
    while waiting:
        first, second = waiting.pop()
        both = id(first), id(second)
        # By identity as well: a number that is none isn't equal to itself.
        if first is second or both in seen:
            continue
        seen[both] = first, second
        # A class or a choice is itself only, whatever is called equal.
        if type(first) is not type(second) or _is_one(first):
            return False
        pairs = _pairs(first, second)
        if pairs is None and _differ(first, second):
            return False
        waiting += pairs or ()
    return True
