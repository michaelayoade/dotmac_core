"""What a kind of field has to prove, for the tests of the package that makes it."""

from collections.abc import Callable, Iterator
from dataclasses import Field, dataclass, fields, is_dataclass, replace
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

#: What every kind says before it looks at its own rule.
_NOT_THERE: Final = (
    ("nothing given", MISSING, IsMissing()),
    ("null", None, IsNull()),
)
#: Of other classes, those too that Python takes for one another.
_FOREIGN: Final = tuple(
    kind() for kind in (object, bool, int, float, str, bytes, tuple[object])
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


def _with(value: _Data, name: str, other: object) -> tuple[object, ...]:
    try:
        made = replace(value, **{name: other})
    except (TypeError, ValueError):
        return ()  # the class refuses it itself
    # A class may also make something good of it.
    return (made,) if _part_of(made, name) is other else ()


def _broken(value: object) -> Iterator[object]:
    """Give the value with an unknown object inside, in every place, however deep."""
    if _is_tuple(value):
        yield (*value, object())
        for place, part in enumerate(value):
            for other in (object(), *_broken(part)):
                yield (*value[:place], other, *value[place + 1 :])
    elif _is_set(value):
        yield value | {object()}
        for part in value:
            for other in (object(), *_broken(part)):
                yield (value - {part}) | {other}
    elif _is_data(value):
        parts: tuple[Field[object], ...] = fields(value)
        for one in parts:
            for other in (object(), *_broken(_part_of(value, one.name))):
                yield from _with(value, one.name, other)


def _is_same(one: object, other: object) -> bool:
    # ``True == 1``, and a number that is none isn't equal to itself.
    return one is other or (type(one) is type(other) and one == other)


def _good_problems[T, F](kind: FieldType[T, F], value: T) -> Iterator[str]:
    answer = kind.validate(value)
    if isinstance(answer, Rejected):
        yield "refused"
    elif not _is_same(answer.value, value):
        yield "changed"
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
    return tuple(found)
