"""One required yes or no."""

from dataclasses import dataclass
from typing import final

from dotmac_core.fields import Absence, Accepted, Rejected, absence

type BooleanFault = Absence


@final
@dataclass(frozen=True, slots=True)
class BooleanField:
    """Accept ``True`` and ``False``, unchanged, and nothing else."""

    def validate(self, value: object) -> Accepted[bool] | Rejected[BooleanFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not bool:
            return absence(value)
        return Accepted(value)
