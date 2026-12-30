"""One required yes or no."""

from dataclasses import dataclass
from typing import Literal, final

from dotmac_core.fields import Absence, Accepted, Rejected, absence, check_required

type BooleanFault = Absence


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class BooleanField:
    """Accept ``True`` and ``False``, unchanged, and nothing else."""

    required: Literal[True]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        check_required(self.required)

    def validate(self, value: object) -> Accepted[bool] | Rejected[BooleanFault]:
        """Say whether the value may be used, and if not, why."""
        if type(value) is not bool:
            return absence(value)
        return Accepted(value)
