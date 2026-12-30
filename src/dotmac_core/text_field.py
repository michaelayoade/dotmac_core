"""One line of required text."""

from dataclasses import dataclass
from typing import Final, Literal, final
from unicodedata import category

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    ForbiddenCharacter,
    IsEmpty,
    IsMissing,
    IsNull,
    Rejected,
    TooLong,
    TooShort,
    ValueFault,
    WrongType,
)

#: Control characters, half characters, and breaks of a line or paragraph.
_FORBIDDEN: Final = frozenset({"Cc", "Cs", "Zl", "Zp"})


def _check_limit(setting: str, limit: object) -> None:
    if type(limit) is not int:
        raise DefinitionError(setting, "must be a whole number")
    if limit < 1:
        raise DefinitionError(setting, "must be 1 or more")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TextField:
    """Accept text of an allowed length, unchanged, and nothing else."""

    required: Literal[True]
    max_length: int
    min_length: int = 1

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        required: object = self.required
        if required is not True:
            raise DefinitionError(setting="required", rule="must be True")
        _check_limit("min_length", self.min_length)
        _check_limit("max_length", self.max_length)
        if self.max_length < self.min_length:
            raise DefinitionError(setting="max_length", rule="is below min_length")

    def validate(self, value: object) -> Accepted[str] | Rejected:
        """Say whether the value may be used, and if not, everything wrong."""
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        # A subclass could answer differently each time it is asked.
        if type(value) is not str:
            return Rejected((WrongType(),))
        if not value.strip():
            return Rejected((IsEmpty(),))
        errors = self._faults(value)
        return Rejected(errors) if errors else Accepted(value)

    def _faults(self, text: str) -> tuple[ValueFault, ...]:
        errors: list[ValueFault] = []
        for position, character in enumerate(text):
            if category(character) in _FORBIDDEN:
                errors.append(ForbiddenCharacter(position))
                break
        if len(text) < self.min_length:
            errors.append(TooShort(minimum=self.min_length, actual=len(text)))
        if len(text) > self.max_length:
            errors.append(TooLong(maximum=self.max_length, actual=len(text)))
        return tuple(errors)
