"""Take an answer apart into plain things, for the worlds (DEC-023).

The expected answer is never made with a class or function of the program. An
answer becomes nested tuples: a data class is its class and then each field, a
tuple is told apart by its length and place, and everything else is its class
and how it is written, so ``1``, ``1.0`` and ``True`` differ.
"""

from collections.abc import Callable
from dataclasses import fields, is_dataclass

from fixed import said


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


def refused_each_time(
    words: str, bad: Callable[[], object], good: Callable[[], object]
) -> list[object]:
    """Make the refused call twice, a good one, and the refused one twice again."""
    calls = (bad, bad, good, bad, bad)
    answers = [said(call) for call in calls]
    expected = [words, words, "made", words, words]
    return [] if answers == expected else [(words, answers)]
