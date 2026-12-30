"""What the type checkers must accept. Read by them, never run."""

from decimal import Decimal
from typing import assert_never, assert_type

from dotmac_core.decimal_field import (
    DecimalFault,
    DecimalField,
    NotFinite,
    TooManyPlaces,
    TooManyWholeDigits,
)
from dotmac_core.fields import (
    MISSING,
    Accepted,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
)
from dotmac_core.integer_field import (
    IntegerFault,
    IntegerField,
)
from dotmac_core.text_field import (
    ForbiddenCharacter,
    IsEmpty,
    TextFault,
    TextField,
    TooLong,
    TooShort,
)

name = TextField(required=True, min_length=2, max_length=100)
assert_type(name, TextField)
assert_type(name.max_length, int)
assert_type(name.validate("Ada"), Accepted[str] | Rejected[TextFault])
assert_type(name.validate(MISSING), Accepted[str] | Rejected[TextFault])

quantity = IntegerField(required=True, minimum=0)
assert_type(quantity.validate(3), Accepted[int] | Rejected[IntegerFault])

rate = DecimalField(required=True, max_digits=5, decimal_places=2)
assert_type(rate.validate(Decimal(1)), Accepted[Decimal] | Rejected[DecimalFault])


def shout(value: object) -> str:
    """Use an accepted value as text, without a check of one's own."""
    outcome = name.validate(value)
    if isinstance(outcome, Accepted):
        assert_type(outcome.value, str)
        return outcome.value.upper()
    return ", ".join(told(error) for error in outcome.errors)


def double(value: object) -> int:
    """Calculate with an accepted value."""
    outcome = quantity.validate(value)
    if isinstance(outcome, Accepted):
        assert_type(outcome.value, int)
        return outcome.value * 2
    return sum(limit(error) for error in outcome.errors)


def told(error: TextFault) -> str:
    """Handle every fault of text; a new one is a type error here."""
    match error:
        case IsMissing() | IsNull() | WrongType() | IsEmpty():
            return "needed"
        case ForbiddenCharacter(position=position):
            return f"character {position}"
        case TooShort(minimum=length) | TooLong(maximum=length):
            assert_type(length, int)
            return f"limit {length}"
        case _:
            assert_never(error)


def limit(error: IntegerFault) -> int:
    """Handle every fault of a number; those of text can't be among them."""
    match error:
        case IsMissing() | IsNull() | WrongType():
            return 0
        case TooSmall(minimum=end) | TooLarge(maximum=end):
            assert_type(end, int)
            return end
        case _:
            assert_never(error)


def nearest(error: DecimalFault) -> Decimal | int:
    """Handle every fault of a decimal number, each with its own type."""
    match error:
        case IsMissing() | IsNull() | WrongType() | NotFinite():
            return 0
        case TooManyWholeDigits(maximum=digits) | TooManyPlaces(maximum=digits):
            assert_type(digits, int)
            return digits
        case TooSmall(minimum=end) | TooLarge(maximum=end):
            assert_type(end, Decimal)
            return end
        case _:
            assert_never(error)
