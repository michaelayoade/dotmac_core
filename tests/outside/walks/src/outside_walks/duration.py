"""A kind of our own: a length of time, not negative and not too long."""

from dataclasses import dataclass
from datetime import timedelta
from typing import final, override

from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    TooSmall,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.schema import Record


@final
@dataclass(frozen=True, slots=True)
class LastsTooLong:
    longest: timedelta


type DurationFault = Absence | TooSmall[timedelta] | LastsTooLong


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DurationField(FieldType[timedelta, DurationFault]):
    longest: timedelta = timedelta(days=1)

    def __post_init__(self) -> None:
        if self.longest < timedelta(0):
            raise DefinitionError("longest", "must not be negative")

    @property
    @override
    def value_type(self) -> type[timedelta]:
        return timedelta

    @override
    def validate(self, value: object) -> Accepted[timedelta] | Rejected[DurationFault]:
        if type(value) is not timedelta:
            return absence(value)
        if value < timedelta(0):
            return Rejected((TooSmall(timedelta(0)),))
        if value > self.longest:
            return Rejected((LastsTooLong(self.longest),))
        return Accepted(value)


class DurationSettings(Record):
    """What data may say about a DurationField."""

    longest_minutes: Declared[int] = field(IntegerField(minimum=0, maximum=10_000))


def duration_from(settings: DurationSettings) -> DurationField:
    return DurationField(longest=timedelta(minutes=settings.longest_minutes))
