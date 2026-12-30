"""What the type checkers must accept. Read by them, never run."""

from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from typing import assert_never, assert_type
from uuid import UUID

from dotmac_core.boolean_field import BooleanFault, BooleanField
from dotmac_core.choice_field import ChoiceFault, ChoiceField
from dotmac_core.date_field import DateFault, DateField
from dotmac_core.datetime_field import DateTimeFault, DateTimeField, NotUtc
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
    Field,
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
from dotmac_core.nullable import Nullable
from dotmac_core.text_field import (
    ForbiddenCharacter,
    IsEmpty,
    TextFault,
    TextField,
    TooLong,
    TooShort,
)
from dotmac_core.uuid_field import UuidFault, UuidField

name = TextField(min_length=2, max_length=100)
assert_type(name, TextField)
assert_type(name.max_length, int)
assert_type(name.validate("Ada"), Accepted[str] | Rejected[TextFault])
assert_type(name.validate(MISSING), Accepted[str] | Rejected[TextFault])

quantity = IntegerField(minimum=0)
assert_type(quantity.validate(3), Accepted[int] | Rejected[IntegerFault])

rate = DecimalField(max_digits=5, decimal_places=2)
assert_type(rate.validate(Decimal(1)), Accepted[Decimal] | Rejected[DecimalFault])
active = BooleanField()
assert_type(active.validate(value=False), Accepted[bool] | Rejected[BooleanFault])
born = DateField(minimum=date(1900, 1, 1))
assert_type(born.validate(None), Accepted[date] | Rejected[DateFault])
seen = DateTimeField(minimum=datetime(1900, 1, 1, tzinfo=UTC))
assert_type(seen.validate(None), Accepted[datetime] | Rejected[DateTimeFault])
key = UuidField()
assert_type(key.validate(None), Accepted[UUID] | Rejected[UuidFault])

nickname = Nullable(TextField(max_length=9))
assert_type(nickname, Nullable[str, TextFault])
assert_type(nickname.validate(None), Accepted[str | None] | Rejected[TextFault])


class State(Enum):
    """A list of choices."""

    OPEN = "open"
    CLOSED = "closed"


state = ChoiceField(choices=State)
assert_type(state, ChoiceField[State])
assert_type(state.validate(None), Accepted[State] | Rejected[ChoiceFault])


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


def when(error: DateTimeFault | DateFault) -> date:
    """Handle every fault of a day or a moment."""
    match error:
        case IsMissing() | IsNull() | WrongType() | NotUtc():
            return date(1900, 1, 1)
        case TooSmall(minimum=end) | TooLarge(maximum=end):
            return end
        case _:
            assert_never(error)


class Parent:
    """Something wide."""


class Child(Parent):
    """Something narrow."""


# An answer is only read, so a narrow one is taken where a wide one is asked. This
# has to hold on every version of Python: each gives a data class other methods.
def wider_answer(answer: Accepted[Child]) -> Accepted[Parent]:
    """Take the answer as a wider one."""
    return answer


def wider_refusal(answer: Rejected[Child]) -> Rejected[Parent]:
    """Take the refusal as a wider one."""
    return answer


def wider_low(fault: TooSmall[Child]) -> TooSmall[Parent]:
    """Take the lower limit as a wider one."""
    return fault


def wider_high(fault: TooLarge[Child]) -> TooLarge[Parent]:
    """Take the upper limit as a wider one."""
    return fault


kinds: tuple[Field[object, object], ...] = (name, quantity, nickname, state)
