"""One required identifier of 128 bits."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

from dotmac_core.fields import Absence, Accepted, Rejected, absence

type UuidFault = Absence


@final
@dataclass(frozen=True, slots=True)
class UuidField:
    """Accept a UUID, unchanged, and nothing else."""

    def validate(self, value: object) -> Accepted[UUID] | Rejected[UuidFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not UUID:
            return absence(value)
        return Accepted(value)
