"""What a kind of field has to prove, for the tests of the package that makes it."""

from collections.abc import Callable, Iterator
from dataclasses import Field, dataclass, fields, is_dataclass, replace
from itertools import zip_longest
from typing import Final, TypeGuard, Unpack

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
    before_brackets,
    in_brackets,
)
from dotmac_core.schema import check_kind
from dotmac_core.unchangeable import cannot_change

_part_of: Final[Callable[[object, str, object], object]] = getattr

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
    return is_dataclass(value)


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _is_set(value: object) -> TypeGuard[frozenset[object]]:
    return type(value) is frozenset


def _with(value: _Data, name: str, other: object) -> tuple[object, ...]:
    try:
        return (replace(value, **{name: other}),)
    except (TypeError, ValueError):
        return ()  # the class refuses it itself


def _in_data(value: _Data) -> Iterator[object]:
    parts: tuple[Field[object], ...] = fields(value)
    for one in parts:
        written: object = one.type
        for other in _instead(_part_of(value, one.name, None), written):
            yield from _with(value, one.name, other)


def _is_open(one: object) -> bool:
    """Say whether it stands for any number of types: ``...`` or ``*tuple[...]``."""
    unpacked = _part_of(one, "__unpacked__", None) or before_brackets(one) is Unpack
    return one is ... or bool(unpacked)


def _in_tuple(value: tuple[object, ...], written: object) -> Iterator[object]:
    said = in_brackets(written)
    any_length = any(map(_is_open, said))
    types = said[:1] * len(value) if ... in said else said[: len(value)]
    for place, (part, one) in enumerate(zip_longest(value, types)):
        for other in _instead(part, one):
            yield (*value[:place], other, *value[place + 1 :])
    if before_brackets(written) is tuple and not any_length:
        yield (*value, *(value[-1:] or (object(),)))
        if value:
            yield value[:-1]


def _in_set(value: frozenset[object], written: object) -> Iterator[object]:
    yield value | {object()}
    for part in value:
        for one in in_brackets(written) or (None,):
            for other in _instead(part, one):
                yield (value - {part}) | {other}


def _broken(value: object, written: object) -> Iterator[object]:
    """Give the value with something unknown inside, in every place."""
    if _is_tuple(value):
        yield from _in_tuple(value, written)
    elif _is_set(value):
        yield from _in_set(value, written)
    elif _is_data(value):
        yield from _in_data(value)


def _instead(part: object, written: object) -> Iterator[object]:
    """Give what may not stand in the place of a part, however deep."""
    yield object()
    yield from _broken(part, written)


def _good_problems[T, F](kind: FieldType[T, F], value: T) -> Iterator[str]:
    answer = kind.validate(value)
    if isinstance(answer, Rejected):
        yield "refused"
    elif answer.value is not value and answer.value != value:
        yield "changed"
    others = _broken(value, kind.written_type)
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
