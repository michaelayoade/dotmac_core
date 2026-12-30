"""One required identifier of 128 bits."""

from dataclasses import dataclass
from typing import Literal, final
from uuid import UUID

from dotmac_core.fields import Absence, Accepted, Rejected, absence, check_required

type UuidFault = Absence


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UuidField:
    """Accept a UUID, unchanged, and nothing else."""

    required: Literal[True]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        check_required(self.required)

    def validate(self, value: object) -> Accepted[UUID] | Rejected[UuidFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not UUID:
            return absence(value)
        return Accepted(value)
