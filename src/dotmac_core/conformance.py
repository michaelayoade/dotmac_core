"""What a kind of field has to prove, for the tests of the package that makes it."""

from collections.abc import Callable, Iterator
from dataclasses import Field, dataclass, fields, is_dataclass, replace
from functools import partial
from itertools import zip_longest
from typing import Final, TypeGuard

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.schema import check_kind
from dotmac_core.unchangeable import cannot_change

_part_of: Final[Callable[[object, str], object]] = getattr
_CLASS: Final[type[object]] = type
#: How a class says no to a part; anything else is a fault of the class, and is seen.
_ORDINARY: Final = (
    ArithmeticError,
    AssertionError,
    AttributeError,
    LookupError,
    TypeError,
    ValueError,
)

#: What every kind says before it looks at its own rule.
_NOT_THERE: Final = (
    ("nothing given", MISSING, IsMissing()),
    ("null", None, IsNull()),
)
#: Of other classes, those too that Python takes for one another.
_FOREIGN: Final[tuple[object, ...]] = (
    object(),
    *(kind(number) for kind in (bool, int, float) for number in (0, 1)),
    "",
    b"",
    (),
)


@dataclass
class _Data:
    """Stands for any data class."""


def _is_data(value: object) -> TypeGuard[_Data]:
    return is_dataclass(value) and not isinstance(value, _CLASS)


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _is_set(value: object) -> TypeGuard[frozenset[object]]:
    return type(value) is frozenset


def _in_tuple(value: tuple[object, ...], at: int, other: object) -> object:
    return (*value[:at], other, *value[at + 1 :])


def _in_set(value: frozenset[object], part: object, other: object) -> object:
    return (value - {part}) | {other}


def _in_data(value: _Data, name: str, other: object) -> object:
    return replace(value, **{name: other})


#: What stands in a place, and how to make the whole again with something else there.
type _Place = tuple[object, Callable[[object], object]]


def _places(value: object) -> list[_Place]:
    """Give every place in a value; ``None`` stands where something is added."""
    if _is_tuple(value):
        found = enumerate((*value, None))
        return [(part, partial(_in_tuple, value, at)) for at, part in found]
    if _is_set(value):
        inside = [(part, partial(_in_set, value, part)) for part in value]
        return [*inside, (None, partial(_in_set, value, MISSING))]
    if _is_data(value):
        parts: tuple[Field[object], ...] = fields(value)
        return [
            (_part_of(value, one.name), partial(_in_data, value, one.name))
            for one in parts
        ]
    return []


def _all_in(value: object) -> Iterator[object]:
    """Give the value and everything inside it."""
    waiting = [value]
    while waiting:
        one = waiting.pop()
        yield one
        waiting += [part for part, _ in _places(one)]


def _made(puts: tuple[Callable[[object], object], ...], unknown: object) -> object:
    made = unknown
    try:
        for put in puts:
            made = put(made)
    except _ORDINARY:
        return None  # the class refuses it itself
    return made


def _broken(value: object) -> Iterator[object]:
    """Give the value with an unknown object inside, in every place, however deep."""
    unknown = object()
    waiting: list[tuple[object, tuple[Callable[[object], object], ...]]] = [(value, ())]
    while waiting:
        whole, around = waiting.pop()
        for part, put in _places(whole):
            puts = (put, *around)
            waiting.append((part, puts))
            made = _made(puts, unknown)
            # A class may also make something good of it.
            if any(one is unknown for one in _all_in(made)):
                yield made


def _pairs(one: object, other: object) -> list[tuple[object, object]] | None:
    """Give what has to be the same inside two values; ``None`` for simple ones."""
    if _is_tuple(one) and _is_tuple(other):
        return list(zip_longest(one, other, fillvalue=MISSING))
    if _is_set(one) and _is_set(other):
        same = {part: part for part in other}
        inside = [(part, same.get(part, MISSING)) for part in one]
        return [(len(one), len(other)), *inside]
    if _is_data(one):
        parts: tuple[Field[object], ...] = fields(one)
        names = [part.name for part in parts if part.compare]
        return [(_part_of(one, name), _part_of(other, name)) for name in names]
    return None


def _is_same(one: object, other: object) -> bool:
    # ``True == 1``, and a number that is none isn't equal to itself.
    waiting = [(one, other)]
    while waiting:
        first, second = waiting.pop()
        if first is second:
            continue
        if type(first) is not type(second):
            return False
        pairs = _pairs(first, second)
        if pairs is None and first != second:
            return False
        waiting += pairs or ()
    return True


def _good_problems[T, F](kind: FieldType[T, F], value: T) -> Iterator[str]:
    answer = kind.validate(value)
    if isinstance(answer, Rejected):
        yield "refused"
    elif not _is_same(answer.value, value):
        yield "changed"
    elif not cannot_change(answer.value):
        yield "can change"
    others = _broken(value)
    if any(isinstance(kind.validate(one), Accepted) for one in others):
        yield "accepted with something else inside"


def _wrong_problem[T, F](kind: FieldType[T, F], value: object) -> str:
    answer = kind.validate(value)
    if isinstance(answer, Accepted):
        return "accepted"
    if not answer.errors:
        return "refused without a fault"
    return "" if cannot_change(answer.errors) else "a fault that can change"


def problems[T, F](
    kind: FieldType[T, F], *, good: tuple[T, ...], wrong: tuple[object, ...]
) -> tuple[str, ...]:
    """Name every rule that the kind breaks; an honest one gives nothing."""
    try:
        check_kind("value", kind)
    except DefinitionError as refused:
        return (str(refused),)
    found = [
        f"no {name} value is shown"
        for name, shown in (("good", good), ("wrong", wrong))
        if not shown
    ]
    found += [
        f"{name}: {type(fault).__name__} is expected"
        for name, value, fault in _NOT_THERE
        if kind.validate(value) != Rejected((fault,))
    ]
    found += [
        f"{type(value).__name__}: WrongType is expected"
        for value in _FOREIGN
        if type(value) is not kind.value_type
        and kind.validate(value) != Rejected((WrongType(),))
    ]
    for number, one in enumerate(good, 1):
        found += [f"good value {number}: {said}" for said in _good_problems(kind, one)]
    for number, bad in enumerate(wrong, 1):
        said = _wrong_problem(kind, bad)
        found += [f"wrong value {number}: {said}"] if said else []
    return tuple(one for at, one in enumerate(found) if one not in found[:at])
