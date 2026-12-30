"""One line of required text."""

from dataclasses import dataclass
from typing import Final, Self, final
from unicodedata import category

from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    InRecord,
    Rejected,
    absence,
    check_whole,
)

#: Control characters, half characters, and breaks of a line or paragraph.
_FORBIDDEN: Final = frozenset({"Cc", "Cs", "Zl", "Zp"})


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


type TextFault = Absence | IsEmpty | ForbiddenCharacter | TooShort | TooLong


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TextField(InRecord[str]):
    """Accept text of an allowed length, unchanged, and nothing else."""

    max_length: int
    min_length: int = 1

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        for setting, limit in (
            ("min_length", self.min_length),
            ("max_length", self.max_length),
        ):
            check_whole(setting, limit)
            if limit < 1:
                raise DefinitionError(setting, "must be 1 or more")
        if self.max_length < self.min_length:
            raise DefinitionError(setting="max_length", rule="is below min_length")

    @property
    def value_type(self) -> type[str]:
        """The type of an accepted value."""
        return str

    def basic(self) -> Self:
        """Give the field itself: nothing is around it."""
        return self

    def validate(self, value: object) -> Accepted[str] | Rejected[TextFault]:
        """Say whether the value may be used, and if not, everything wrong."""
        # A subclass could answer differently each time it is asked.
        if type(value) is not str:
            return absence(value)
        if not value.strip():
            return Rejected((IsEmpty(),))
        errors = self._faults(value)
        return Rejected(errors) if errors else Accepted(value)

    def _faults(self, text: str) -> tuple[TextFault, ...]:
        errors: list[TextFault] = []
        for position, character in enumerate(text):
            if category(character) in _FORBIDDEN:
                errors.append(ForbiddenCharacter(position))
                break
        if len(text) < self.min_length:
            errors.append(TooShort(minimum=self.min_length, actual=len(text)))
        if len(text) > self.max_length:
            errors.append(TooLong(maximum=self.max_length, actual=len(text)))
        return tuple(errors)
