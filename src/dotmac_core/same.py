"""Whether two values are the same, where Python takes some for equal."""

from collections.abc import Callable
from dataclasses import Field, dataclass, fields, is_dataclass
from decimal import Decimal
from itertools import zip_longest
from typing import Final, TypeGuard

# The same function, with a result that has to be looked at before it is used.
part_of: Final[Callable[[object, str], object]] = getattr
_CLASS: Final[type[object]] = type
#: Stands where one of two values has no part. No value can hold it.
_NOTHING: Final = object()


@dataclass
class Data:
    """Stands for any data class."""


def is_data(value: object) -> TypeGuard[Data]:
    """Say whether it is a value of a data class."""
    return is_dataclass(value) and not isinstance(value, _CLASS)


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
    if is_data(one):
        parts: tuple[Field[object], ...] = fields(one)
        names = [part.name for part in parts if part.compare]
        return [(part_of(one, name), part_of(other, name)) for name in names]
    return None


def _differ(one: object, other: object) -> bool:
    if type(one) is Decimal:  # it shows all it says, and some can't be compared
        return repr(one) != repr(other)
    # A whole number has one form only, and a very long one can't be shown.
    return one != other or (type(one) is not int and repr(one) != repr(other))


def is_same(one: object, other: object) -> bool:
    """Compare class and form of every part too, not only whether they are equal.

    ``True == 1`` and ``Decimal("1.0") == Decimal("1.00")``, but a field may well
    treat them otherwise.
    """
    waiting = [(one, other)]
    while waiting:
        first, second = waiting.pop()
        # By identity as well: a number that is none isn't equal to itself.
        if first is second:
            continue
        if type(first) is not type(second):
            return False
        pairs = _pairs(first, second)
        if pairs is None and _differ(first, second):
            return False
        waiting += pairs or ()
    return True
