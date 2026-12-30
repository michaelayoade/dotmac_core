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


@final
@dataclass(frozen=True, slots=True)
class IsEmpty:
    """The text is empty, or holds only white space."""


@final
@dataclass(frozen=True, slots=True)
class ForbiddenCharacter:
    """The first character that one line of text can't hold, counted from 0."""

    position: int


@final
@dataclass(frozen=True, slots=True)
class TooShort:
    """The text has fewer characters than allowed."""

    minimum: int
    actual: int


@final
@dataclass(frozen=True, slots=True)
class TooLong:
    """The text has more characters than allowed."""

    maximum: int
    actual: int


type ValueFault = (
    IsMissing | IsNull | WrongType | IsEmpty | ForbiddenCharacter | TooShort | TooLong
)


@final
@dataclass(frozen=True, slots=True)
class Accepted[T]:
    """The value obeys the field, and has its type."""

    value: T


@final
@dataclass(frozen=True, slots=True)
class Rejected:
    """The value does not obey the field. The value itself is not kept."""

    errors: tuple[ValueFault, ...]


@final
class DefinitionError(ValueError):
    """A field is defined wrongly: a fault of the program, not of a person."""

    def __init__(self, setting: str, rule: str) -> None:
        """Name the setting and the rule that it breaks."""
        super().__init__(f"{setting}: {rule}")
        self.setting: Final = setting
