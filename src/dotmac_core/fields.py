"""What every field shares: the answers to a value, and a wrong definition."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Final, final


@final
class Missing(Enum):
    """The type of ``MISSING``."""

    MISSING = auto()


#: No value was given at all, which is something else than an empty one.
MISSING: Final = Missing.MISSING


@final
@dataclass(frozen=True, slots=True)
class IsMissing:
    """No value was given."""


@final
@dataclass(frozen=True, slots=True)
class IsNull:
    """The value is ``None``."""


@final
@dataclass(frozen=True, slots=True)
class WrongType:
    """The value is not of the field's type."""


#: What can be wrong with a value before its field looks at it.
type Absence = IsMissing | IsNull | WrongType


@final
@dataclass(frozen=True, slots=True)
class TooSmall[T]:
    """The value is below the lowest allowed."""

    minimum: T


@final
@dataclass(frozen=True, slots=True)
class TooLarge[T]:
    """The value is above the highest allowed."""

    maximum: T


@final
@dataclass(frozen=True, slots=True)
class Accepted[T]:
    """The value obeys the field, and has its type."""

    value: T


@final
@dataclass(frozen=True, slots=True)
class Rejected[F]:
    """The value does not obey the field, and why. The value itself is not kept."""

    errors: tuple[F, ...]


@final
class DefinitionError(ValueError):
    """A field is defined wrongly: a fault of the program, not of a person."""

    def __init__(self, setting: str, rule: str) -> None:
        """Name the setting and the rule that it breaks."""
        super().__init__(f"{setting}: {rule}")
        self.setting: Final = setting


def absence(value: object) -> Rejected[Absence]:
    """Say why a value that is not of the field's type is refused."""
    if value is MISSING:
        return Rejected((IsMissing(),))
    if value is None:
        return Rejected((IsNull(),))
    return Rejected((WrongType(),))


def check_required(required: object) -> None:
    """Refuse a field that says anything but ``required=True``."""
    if required is not True:
        raise DefinitionError(setting="required", rule="must be True")


def check_whole(setting: str, limit: object) -> None:
    """Refuse a limit that is not exactly a whole number."""
    if type(limit) is not int:
        raise DefinitionError(setting, "must be a whole number")
