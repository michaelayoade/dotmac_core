"""Parts around a field: no value is allowed, or a missing one has a default."""

from dataclasses import KW_ONLY, dataclass
from typing import final

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    Field,
    InRecord,
    Rejected,
)


def _check_inside[T, F](field: Field[T, F], *, answers: bool) -> None:
    if answers:
        raise DefinitionError(setting="field", rule="already answers a missing value")
    try:
        field.validate(MISSING)
    except (AttributeError, TypeError) as fault:
        raise DefinitionError(setting="field", rule="must be a field") from fault


@final
@dataclass(frozen=True, slots=True)
class Optional[T, F](InRecord[T | None]):
    """Accept that there is no value; for every other value the field decides."""

    field: Field[T, F]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        inside: object = self.field
        _check_inside(self.field, answers=isinstance(inside, (Optional, WithDefault)))

    @property
    def value_type(self) -> type[object]:
        """The type of a value that is there."""
        return self.field.value_type

    def basic(self) -> Field[object, object]:
        """Give the field without the parts around it."""
        return self.field.basic()

    def validate(self, value: object) -> Accepted[T | None] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""
        if value is None or value is MISSING:
            return Accepted(None)
        return self.field.validate(value)


@final
@dataclass(frozen=True, slots=True)
class WithDefault[T, F](InRecord[T]):
    """Take the default when nothing is given; otherwise the field decides."""

    field: Field[T, F]
    _: KW_ONLY
    default: T

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        inside: object = self.field
        _check_inside(self.field, answers=isinstance(inside, WithDefault))
        if self.default is MISSING or isinstance(
            self.field.validate(self.default), Rejected
        ):
            raise DefinitionError(
                setting="default", rule="must be a value that the field accepts"
            )

    @property
    def value_type(self) -> type[object]:
        """The type of a value that is there."""
        return self.field.value_type

    def basic(self) -> Field[object, object]:
        """Give the field without the parts around it."""
        return self.field.basic()

    def validate(self, value: object) -> Accepted[T] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""
        if value is MISSING:
            return Accepted(self.default)
        return self.field.validate(value)
