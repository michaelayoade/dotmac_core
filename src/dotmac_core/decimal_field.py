"""One required exact decimal number."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Final, Self, final

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    InRecord,
    Rejected,
    TooLarge,
    TooSmall,
    absence,
    check_order,
    check_whole,
    outside,
)

MOST_DIGITS: Final = 1000


@final
@dataclass(frozen=True, slots=True)
class NotFinite:
    """The value is infinite, or not a number."""


@final
@dataclass(frozen=True, slots=True)
class TooManyWholeDigits:
    """There are more digits before the decimal point than allowed."""

    maximum: int
    actual: int


@final
@dataclass(frozen=True, slots=True)
class TooManyPlaces:
    """There are more decimal places than allowed."""

    maximum: int
    actual: int


type DigitFault = NotFinite | TooManyWholeDigits | TooManyPlaces
type DecimalFault = Absence | DigitFault | TooSmall[Decimal] | TooLarge[Decimal]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DecimalField(InRecord[Decimal]):
    """Accept a decimal number that fits, never rounded, and nothing else."""

    max_digits: int
    decimal_places: int
    minimum: Decimal | None = None
    maximum: Decimal | None = None

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        check_whole("max_digits", self.max_digits)
        if not 1 <= self.max_digits <= MOST_DIGITS:
            raise DefinitionError(setting="max_digits", rule="must be 1 to 1000")
        check_whole("decimal_places", self.decimal_places)
        if not 0 <= self.decimal_places <= self.max_digits:
            raise DefinitionError(
                setting="decimal_places", rule="must be 0 to max_digits"
            )
        self._check_limit("minimum", self.minimum)
        self._check_limit("maximum", self.maximum)
        check_order(self.minimum, self.maximum)

    @property
    def value_type(self) -> type[Decimal]:
        """The type of an accepted value."""
        return Decimal

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[Decimal] | Rejected[DecimalFault]:
        """Say whether the value may be used, and if not, everything wrong."""
        if type(value) is not Decimal:
            return absence(value)
        errors: tuple[DecimalFault, ...] = self._digit_faults(value)
        if value.is_finite():  # anything else can't be compared
            errors += outside(value, self.minimum, self.maximum)
        return Rejected(errors) if errors else Accepted(value)

    def _check_limit(self, setting: str, limit: object) -> None:
        if limit is None:
            return
        if type(limit) is not Decimal:
            raise DefinitionError(setting, "must be a Decimal")
        if self._digit_faults(limit):
            raise DefinitionError(setting, "must fit the digits of the field")

    def _digit_faults(self, number: Decimal) -> tuple[DigitFault, ...]:
        # Counted from the digits: calculating could round.
        _, digits, exponent = number.as_tuple()
        if not isinstance(exponent, int):
            return (NotFinite(),)
        if not any(digits):
            return ()
        # Zeros at the end are only writing.
        ending = next(at for at, digit in enumerate(reversed(digits)) if digit)
        errors: list[DigitFault] = []
        whole = len(digits) + exponent
        places = -(exponent + ending)
        most = self.max_digits - self.decimal_places
        if whole > most:
            errors.append(TooManyWholeDigits(maximum=most, actual=whole))
        if places > self.decimal_places:
            errors.append(TooManyPlaces(maximum=self.decimal_places, actual=places))
        return tuple(errors)
