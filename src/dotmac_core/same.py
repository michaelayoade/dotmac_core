"""Whether two values are the same, where Python takes some for equal."""

from collections.abc import Callable
from dataclasses import Field, dataclass, fields, is_dataclass
from decimal import Decimal
from itertools import zip_longest
from types import UnionType
from typing import Final, Literal, TypeGuard, Union

from dotmac_core.fields import before_brackets, in_brackets, is_class
from dotmac_core.unchangeable import all_on

# The same function, with a result that has to be looked at before it is used.
part_of: Final[Callable[[object, str], object]] = getattr
_CLASS: Final[type[object]] = type
#: Stands where one of two values has no part. No value can hold it.
_NOTHING: Final = object()
_attribute: Final[Callable[[object, str, object], object]] = getattr
_UNION: Final[object] = Union
_LITERAL: Final[object] = Literal
#: All that a type with brackets says, such as ``Annotated`` or ``*tuple[int]``.
_SAID: Final = ("__origin__", "__args__", "__unpacked__")

type _Pairs = list[tuple[object, object]] | None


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


def _pairs(one: object, other: object) -> _Pairs:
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
        return is_same(one, other)
    note, its = (_attribute(side, "__metadata__", None) for side in (one, other))
    return _all_same(note, its, _pairs_in_a_note) and all(
        is_same_type(_attribute(one, name, None), _attribute(other, name, None))
        for name in _SAID
    )


def _is_dict(value: object) -> TypeGuard[dict[object, object]]:
    return type(value) is dict


def _is_changing_set(value: object) -> TypeGuard[set[object]]:
    return type(value) is set


def _agree(one: object, other: object) -> bool:
    try:
        return one == other
    except RecursionError:  # it holds itself; what it carries decides
        return True


def _pairs_in_a_note(one: object, other: object) -> _Pairs:
    """As ``_pairs``, and what only a note beside a type may hold.

    A note that isn't looked into is compared by Python's own ``==``.
    """
    if is_union(one) or before_brackets(one) is not None:
        return [(is_same_type(one, other), True)]
    if is_data(one):  # its own word, and all it carries, not its fields only
        return [(_agree(one, other), True), (all_on(one), all_on(other))]
    if _is_list(one) and _is_list(other):
        return list(zip_longest(one, other, fillvalue=_NOTHING))
    if _is_dict(one) and _is_dict(other):  # the names first, in any order
        held = [(value, other.get(name, _NOTHING)) for name, value in one.items()]
        return [(frozenset(one), frozenset(other)), *held]
    if _is_changing_set(one) and _is_changing_set(other):
        return [(frozenset(one), frozenset(other))]
    return _pairs(one, other)


def _all_same(
    one: object, other: object, pairs_in: Callable[[object, object], _Pairs]
) -> bool:
    waiting = [(one, other)]
    # A list can hold itself. Kept with the values, so no number is used again.
    seen: dict[tuple[int, int], tuple[object, object]] = {}
    while waiting:
        first, second = waiting.pop()
        both = id(first), id(second)
        # By identity as well: a number that is none isn't equal to itself.
        if first is second or both in seen:
            continue
        seen[both] = first, second
        # A class is itself only, whatever its metaclass calls equal. A union has
        # two classes of Python; which one says nothing.
        unions = is_union(first) and is_union(second)
        if is_class(first) or (type(first) is not type(second) and not unions):
            return False
        pairs = pairs_in(first, second)
        if pairs is None and _differ(first, second):
            return False
        waiting += pairs or ()
    return True


def is_same(one: object, other: object) -> bool:
    """Compare class and form of every part too, not only whether they are equal.

    ``True == 1`` and ``Decimal("1.0") == Decimal("1.00")``, but a field may well
    treat them otherwise.
    """
    return _all_same(one, other, _pairs)
