"""What the type checkers must accept. Read by them, never run."""

from typing import assert_never, assert_type

from dotmac_core.fields import (
    MISSING,
    Accepted,
    ForbiddenCharacter,
    IsEmpty,
    IsMissing,
    IsNull,
    Rejected,
    TooLong,
    TooShort,
    ValueFault,
    WrongType,
)
from dotmac_core.text_field import TextField

name = TextField(required=True, min_length=2, max_length=100)
assert_type(name, TextField)
assert_type(name.max_length, int)
assert_type(name.validate("Ada"), Accepted[str] | Rejected)
assert_type(name.validate(MISSING), Accepted[str] | Rejected)


def shout(value: object) -> str:
    """Use an accepted value as text, without a check of one's own."""
    outcome = name.validate(value)
    if isinstance(outcome, Accepted):
        assert_type(outcome.value, str)
        return outcome.value.upper()
    return ", ".join(told(error) for error in outcome.errors)


def told(error: ValueFault) -> str:
    """Handle every fault there is; a new one is a type error here."""
    match error:
        case IsMissing() | IsNull() | WrongType() | IsEmpty():
            return "needed"
        case ForbiddenCharacter(position=position):
            return f"character {position}"
        case TooShort(minimum=limit) | TooLong(maximum=limit):
            assert_type(limit, int)
            return f"limit {limit}"
        case _:
            assert_never(error)
