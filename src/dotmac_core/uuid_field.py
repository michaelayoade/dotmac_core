"""One required identifier of 128 bits."""

from dataclasses import dataclass
from typing import final, override
from uuid import UUID

from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence

type UuidFault = Absence


@final
@dataclass(frozen=True, slots=True)
class UuidField(FieldType[UUID, UuidFault]):
    """Accept a UUID, unchanged, and nothing else."""

    @property
    @override
    def value_type(self) -> type[UUID]:
        """The type of an accepted value."""
        return UUID

    @override
    def validate(self, value: object) -> Accepted[UUID] | Rejected[UuidFault]:
        """Say whether the value may be used, and if not, why."""
        # Python makes a UUID of ``1.5`` too, and can't show it afterwards.
        if type(value) is not UUID or type(value.int) is not int:
            return absence(value)
        return Accepted(value)
