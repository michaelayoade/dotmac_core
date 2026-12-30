"""One required day of the calendar."""

from dataclasses import dataclass
from datetime import date
from typing import Self, final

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
    outside,
)

type DateFault = Absence | TooSmall[date] | TooLarge[date]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DateField(InRecord[date]):
    """Accept a day between two limits, unchanged, and nothing else."""

    minimum: date | None = None
    maximum: date | None = None

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        for setting, limit in (("minimum", self.minimum), ("maximum", self.maximum)):
            if limit is not None and type(limit) is not date:
                raise DefinitionError(setting, "must be a date")
        check_order(self.minimum, self.maximum)

    @property
    def value_type(self) -> type[date]:
        """The type of an accepted value."""
        return date

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[date] | Rejected[DateFault]:
        """Say whether the value may be used, and if not, why."""
        # A ``datetime`` is a kind of ``date`` in Python, and not a day here.
        if type(value) is not date:
            return absence(value)
        errors = outside(value, self.minimum, self.maximum)
        return Rejected(errors) if errors else Accepted(value)
