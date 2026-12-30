"""One required moment, in UTC."""

from dataclasses import dataclass
from datetime import UTC, datetime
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


@final
@dataclass(frozen=True, slots=True)
class NotUtc:
    """The time has no zone, or another one than UTC."""


type DateTimeFault = Absence | NotUtc | TooSmall[datetime] | TooLarge[datetime]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DateTimeField(InRecord[datetime]):
    """Accept a moment in UTC between two limits, unchanged, and nothing else."""

    minimum: datetime | None = None
    maximum: datetime | None = None

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        for setting, limit in (("minimum", self.minimum), ("maximum", self.maximum)):
            if limit is not None and (
                type(limit) is not datetime or limit.tzinfo is not UTC
            ):
                raise DefinitionError(setting, "must be a datetime in UTC")
        check_order(self.minimum, self.maximum)

    @property
    def value_type(self) -> type[datetime]:
        """The type of an accepted value."""
        return datetime

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[datetime] | Rejected[DateTimeFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not datetime:
            return absence(value)
        if value.tzinfo is not UTC:
            return Rejected((NotUtc(),))
        errors = outside(value, self.minimum, self.maximum)
        return Rejected(errors) if errors else Accepted(value)
