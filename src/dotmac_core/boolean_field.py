"""One required yes or no."""

from dataclasses import dataclass
from typing import final, override

from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence

type BooleanFault = Absence


@final
@dataclass(frozen=True, slots=True)
class BooleanField(FieldType[bool, BooleanFault]):
    """Accept ``True`` and ``False``, unchanged, and nothing else."""

    @property
    @override
    def value_type(self) -> type[bool]:
        """The type of an accepted value."""
        return bool

    @override
    def validate(self, value: object) -> Accepted[bool] | Rejected[BooleanFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not bool:
            return absence(value)
        return Accepted(value)
