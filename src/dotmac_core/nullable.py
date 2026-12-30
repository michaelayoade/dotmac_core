"""A part around a field: ``None`` is an answer too."""

from dataclasses import dataclass
from typing import final, override

from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    Field,
    FieldType,
    Rejected,
    derives,
)


def _check_inside(inside: object) -> None:
    if derives(type(inside), Nullable):
        raise DefinitionError(setting="field", rule="already accepts null")
    if not derives(type(inside), FieldType):
        raise DefinitionError(setting="field", rule="must be a field")


@final
@dataclass(frozen=True, slots=True)
class Nullable[T, F](FieldType[T | None, F]):
    """Accept null when it is said; for everything else the field decides."""

    field: FieldType[T, F]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        _check_inside(self.field)

    @property
    @override
    def value_type(self) -> type[object]:
        """The type of a value that is there."""
        return self.field.value_type

    @property
    @override
    def written_type(self) -> type[object]:
        """The type as a declaration says it, before ``| None``."""
        return self.field.written_type

    @property
    @override
    def basic(self) -> Field[object, object]:
        """The field without this part around it."""
        return self.field.basic

    @override
    def validate(self, value: object) -> Accepted[T | None] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""
        return Accepted(None) if value is None else self.field.validate(value)
