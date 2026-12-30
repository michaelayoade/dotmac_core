"""One required identifier of 128 bits."""

from dataclasses import dataclass
from typing import Self, final
from uuid import UUID

from dotmac_core.fields import Absence, Accepted, InRecord, Rejected, absence

type UuidFault = Absence


@final
@dataclass(frozen=True, slots=True)
class UuidField(InRecord[UUID]):
    """Accept a UUID, unchanged, and nothing else."""

    @property
    def value_type(self) -> type[UUID]:
        """The type of an accepted value."""
        return UUID

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[UUID] | Rejected[UuidFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not UUID:
            return absence(value)
        return Accepted(value)
