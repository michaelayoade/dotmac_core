"""Take an answer apart into plain things, for the worlds (DEC-023).

The expected answer is never made with a class or function of the program. An
answer becomes nested tuples: a data class is its class and then each field, a
tuple is told apart by its length and place, and everything else is its class
and how it is written, so ``1``, ``1.0`` and ``True`` differ.
"""

from collections.abc import Callable
from dataclasses import fields, is_dataclass
from decimal import Decimal

import fixed


def apart(one: object) -> object:
    if type(one) is tuple:
        return ("tuple", *(apart(part) for part in one))
    if is_dataclass(one) and not isinstance(one, type):
        inside = (apart(getattr(one, part.name)) for part in fields(one))
        return (type(one), *inside)
    return (type(one), repr(one))


def several(*parts: object) -> object:
    """Write down a tuple that is expected, part by part."""
    return ("tuple", *parts)


def alike(make: Callable[[], object], *others: Callable[[], object]) -> list[object]:
    """Say what is wrong with equality: of one thing made twice, and of others.

    Each other thing differs from it in exactly one part, or is of another class.
    Equal things are one entry of a set, with one hash; the others are two.
    """
    one, again = make(), make()
    wrong: list[object] = []
    if (one == again, again == one, one != again) != (True, True, False):
        wrong.append(("made twice", one))
    elif hash(one) != hash(again) or len({one, again}) != 1:
        wrong.append(("one entry", one))
    for number, build in enumerate(others):
        other = build()
        if (one == other, other == one, one != other) != (False, False, True):
            wrong.append((number, one, other))
        elif len({one, other}) != 2:
            wrong.append((number, "one entry", one, other))
    return wrong


def gives[**P, T](call: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> T:
    """As ``fixed.gives``; a call that refuses is made again at once.

    Refusing is answering ``Rejected``, ``False`` or lines of broken rules.
    """
    __tracebackhide__ = True
    answer = fixed.gives(call, *args, **kwargs)
    if answer is False or type(answer) is tuple or type(answer).__name__ == "Rejected":
        second = fixed.gives(call, *args, **kwargs)
        assert apart(second) == apart(answer), "the same call, another answer"
    return answer


def said[**P](call: Callable[P, object], /, *args: P.args, **kwargs: P.kwargs) -> str:
    """As ``fixed.said``; a call that raises is made again at once."""
    first = fixed.said(call, *args, **kwargs)
    if first == "made":
        return first
    second = fixed.said(call, *args, **kwargs)
    return first if second == first else f"{first}, then {second}"


#: What is said, though Python takes it for nothing.
NOTHINGS: tuple[object, ...] = (0, "", False, (), Decimal(0))


def namesake[T](of: type[T]) -> type[T]:
    """Make another author's class: the same name, and on it, but not it."""
    return type(of.__name__, (of,), {"__slots__": ()})


def authored(name: str, *bases: type, **body: object) -> type[object]:
    """Make another author's class that is only named like a known one."""
    return type(name, bases, dict(body))
