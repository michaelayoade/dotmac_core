"""Take an answer apart into plain things, for the worlds (DEC-023).

The expected answer is never made with a class or function of the program. An
answer becomes nested tuples: a data class is its class and then each field, a
tuple is told apart by its length and place, and everything else is its class
and how it is written, so ``1``, ``1.0`` and ``True`` differ.
"""

from dataclasses import fields, is_dataclass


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
