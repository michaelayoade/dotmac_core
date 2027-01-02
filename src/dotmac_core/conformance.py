"""What a kind of field has to prove, for the tests of the package that makes it."""

from collections.abc import Callable, Iterator
from dataclasses import Field, fields, replace
from functools import partial
from typing import Final

from dotmac_core.fields import (
    MISSING,
    Accepted,
    Caught,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    NoAnswer,
    Rejected,
    WrongType,
    ask,
    is_tuple_of_faults,
)
from dotmac_core.same import Data, is_data, is_same, is_set, is_tuple, part_of
from dotmac_core.schema import check_kind
from dotmac_core.unchangeable import cannot_change, carried

#: How a class says no to a part; anything else is a fault of the class, and is seen.
_ORDINARY: Final = (
    ArithmeticError,
    AssertionError,
    AttributeError,
    LookupError,
    ReferenceError,  # something that the value holds is gone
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


def _in_tuple(value: tuple[object, ...], at: int, other: object) -> object:
    return (*value[:at], other, *value[at + 1 :])


def _in_set(value: frozenset[object], part: object, other: object) -> object:
    return (value - {part}) | {other}


def _added_to_set(value: frozenset[object], other: object) -> object:
    return value | {other}


def _in_data(value: Data, name: str, other: object) -> object:
    return replace(value, **{name: other})


#: What stands in a place, and how to make the whole again with something else there.
type _Place = tuple[object, Callable[[object], object]]


def _places(value: object) -> list[_Place]:
    """Give every place in a value, and how to make it with something else there.

    Where something is added there is no part yet; ``None`` is given for it, and
    putting that back adds ``None``.
    """
    if is_tuple(value):
        found = enumerate((*value, None))
        return [(part, partial(_in_tuple, value, at)) for at, part in found]
    if is_set(value):
        inside = [(part, partial(_in_set, value, part)) for part in value]
        return [*inside, (None, partial(_added_to_set, value))]
    if is_data(value):
        parts: tuple[Field[object], ...] = fields(value)
        return [
            (part_of(value, one.name), partial(_in_data, value, one.name))
            for one in parts
        ]
    return []


def _all_in(value: object) -> Iterator[object]:
    """Give the value and everything inside it, each once."""
    waiting = [value]
    # Kept with the values themselves: a number is used again once one is gone.
    seen: dict[int, object] = {}
    while waiting:
        one = waiting.pop()
        if id(one) in seen:
            continue
        seen[id(one)] = one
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


class _Untried:
    """Stands for a place where nothing else can be tried."""

    def __init__(self, of: type[object]) -> None:
        self.of = of  # the class whose value can't be made again


def _beside(one: object, other: object) -> list[tuple[object, object]]:
    """Pair what two values carry, by name; what only one carries is like nothing."""
    mine, theirs = carried(one), carried(other)
    unlike = object()
    return [
        (mine.get(name, unlike), theirs.get(name, unlike)) for name in mine | theirs
    ]


def _is_whole(made: object, whole: object) -> bool:
    """Say whether two values are the same in all they carry, however deep.

    ``is_same`` looks at what a class calls equal. What a value carries beside that,
    a field or not, is what ``cannot_change`` sees; it is asked about for itself.
    """
    waiting = [(made, whole)]
    # Kept with the values themselves: a number is used again once one is gone.
    seen: dict[tuple[int, int], tuple[object, object]] = {}
    while waiting:
        one, other = waiting.pop()
        if (id(one), id(other)) in seen:
            continue
        seen[id(one), id(other)] = (one, other)
        if not is_same(one, other):
            return False
        waiting += _beside(one, other)
    return True


def _can_be_made_again(
    whole: object, part: object, put: Callable[[object], object]
) -> bool:
    """Say whether putting the part that stands there back gives the same whole.

    Only a data class can fail: a tuple or a set is made of its parts alone.
    """
    if not is_data(whole):
        return True
    try:
        return _is_whole(put(part), whole)
    except _ORDINARY:
        return False


def _broken(value: object) -> Iterator[object]:
    """Give the value with an unknown object inside, in every place, however deep.

    ``_Untried`` stands for a place where the whole can't even be made as it is.
    A refusal there would say nothing about the unknown object.
    """
    unknown = object()
    # Each with the places to it and the wholes around it, itself the last.
    waiting: list[
        tuple[object, tuple[Callable[[object], object], ...], tuple[object, ...]]
    ] = [(value, (), (value,))]
    while waiting:
        whole, around, wholes = waiting.pop()
        for part, put in _places(whole):
            puts = (put, *around)
            if not _can_be_made_again(whole, part, put):
                yield _Untried(type(whole))
            # A whole around it was entered already; the place is still broken.
            if not any(part is one for one in wholes):
                waiting.append((part, puts, (*wholes, part)))
            made = _made(puts, unknown)
            # A class may also make something good of it.
            if any(one is unknown for one in _all_in(made)):
                yield made


def _told(none: NoAnswer) -> str:
    return f"raised {none.raised}" if none.raised else "gave no answer"


def _unfit(errors: object) -> str:
    """Say why what a refusal holds is no tuple of faults; empty if it is one."""
    if is_tuple_of_faults(errors):
        return ""
    if is_tuple(errors):
        return "refused without a fault"
    if issubclass(type(errors), tuple):
        return "faults in a tuple class of their own: give a plain tuple"
    return "a fault that can change"


def _unheard[T, F](answer: Accepted[T] | Rejected[F] | NoAnswer) -> str:
    """Say how an answer about something broken is none; empty if it is one."""
    if isinstance(answer, NoAnswer):
        return _told(answer)
    return _unfit(answer.errors) if isinstance(answer, Rejected) else ""


def _is_unchanged(answered: object, value: object) -> bool:
    """Say whether a good value came back as it was; not where a part is gone."""
    try:
        return is_same(answered, value)
    except ReferenceError:  # a gone part can't be compared
        return False


def _good_problems[T, F](
    kind: FieldType[T, F], value: T, named: tuple[type[object], ...]
) -> Iterator[str]:
    answer = ask(kind, value)
    if isinstance(answer, NoAnswer):
        yield _told(answer)
    elif isinstance(answer, Rejected):
        yield "refused"
    elif not _is_unchanged(answer.value, value):
        yield "changed"
    elif not cannot_change(answer.value):
        yield "can change"
    others = tuple(_broken(value))
    for one in others:
        if isinstance(one, _Untried) and not any(one.of is of for of in named):
            said = "can't be tried with something else inside"
            yield f"{said}: {one.of.__qualname__}"
    made = (one for one in others if not isinstance(one, _Untried))
    answers = [ask(kind, one) for one in made]
    if any(isinstance(one, Accepted) for one in answers):
        yield "accepted with something else inside"
    for one in answers:
        if said := _unheard(one):
            yield f"{said} with something else inside"


def _needless(
    good: tuple[object, ...], named: tuple[type[object], ...]
) -> Iterator[str]:
    """Name every class that is named although no good value needs it."""
    held = [part for value in good for part in _all_in(value)]
    for of in named:
        ones = [one for one in held if type(one) is of]
        if not ones:
            why = "no good value holds one"
        elif all(
            _can_be_made_again(one, *place) for one in ones for place in _places(one)
        ):
            why = "every place of it can be made again"
        else:
            continue
        yield f"named in not_made_again, but {why}: {of.__qualname__}"


def _is_refusal(answer: object, fault: object) -> bool:
    """Say whether it is that refusal; a fault that raises when compared isn't."""
    with Caught():
        return answer == Rejected((fault,))
    return False


def _wrong_problem[T, F](kind: FieldType[T, F], value: object) -> str:
    answer = ask(kind, value)
    if isinstance(answer, NoAnswer):
        return _told(answer)
    if isinstance(answer, Accepted):
        return "accepted"
    if said := _unfit(answer.errors):
        return said
    return "" if cannot_change(answer.errors) else "a fault that can change"


def problems[T, F](
    kind: FieldType[T, F],
    *,
    good: tuple[T, ...],
    wrong: tuple[object, ...],
    not_made_again: tuple[type[object], ...] = (),
) -> tuple[str, ...]:
    """Name every broken rule that can be tried; an honest kind gives nothing.

    Inside ``Nullable``, the field that it holds is the one to give.

    ``not_made_again`` names the data classes whose values can't be made again from
    their parts. What can go wrong inside such a value, the author shows in ``wrong``.
    """
    try:
        value_type = check_kind("value", kind).value_type
    except DefinitionError as refused:
        return (str(refused),)
    found = [
        f"no {name} value is shown"
        for name, shown in (("good", good), ("wrong", wrong))
        if not shown
    ]
    owed: list[tuple[str, object, object]] = [*_NOT_THERE]
    owed += [
        (type(value).__name__, value, WrongType())
        for value in _FOREIGN
        if type(value) is not value_type
    ]
    for name, value, fault in owed:
        answer = ask(kind, value)
        if isinstance(answer, NoAnswer):
            found.append(f"{name}: {_told(answer)}")
        # Said first: comparing would ask a class of its own.
        elif isinstance(answer, Rejected) and (said := _unfit(answer.errors)):
            found.append(f"{name}: {said}")
        elif not _is_refusal(answer, fault):
            found.append(f"{name}: {type(fault).__name__} is expected")
    for number, one in enumerate(good, 1):
        said_of = _good_problems(kind, one, not_made_again)
        found += [f"good value {number}: {said}" for said in said_of]
    for number, bad in enumerate(wrong, 1):
        said = _wrong_problem(kind, bad)
        found += [f"wrong value {number}: {said}"] if said else []
    found += _needless(good, not_made_again)
    return tuple(one for at, one in enumerate(found) if one not in found[:at])
