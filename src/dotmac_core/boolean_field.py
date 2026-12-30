"""One required yes or no."""

from dataclasses import dataclass
from typing import Self, final

from dotmac_core.fields import Absence, Accepted, InRecord, Rejected, absence

type BooleanFault = Absence


@final
@dataclass(frozen=True, slots=True)
class BooleanField(InRecord[bool]):
    """Accept ``True`` and ``False``, unchanged, and nothing else."""

    @property
    def value_type(self) -> type[bool]:
        """The type of an accepted value."""
        return bool

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[bool] | Rejected[BooleanFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not bool:
            return absence(value)
        return Accepted(value)
