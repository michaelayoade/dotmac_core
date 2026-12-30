"""What every field shares: the answers to a value, and a wrong definition."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final, Protocol, Self, TypeGuard, final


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


# The same function, with a result that has to be looked at before it is used.
_part_of: Final[Callable[[object, str, object], object]] = getattr
_types: Final[Callable[[object, str, tuple[()]], tuple[object, ...]]] = getattr


def before_brackets(written: object) -> object:
    """Give the class before the brackets, if there are any."""
    return _part_of(written, "__origin__", None)


def in_brackets(written: object) -> tuple[object, ...]:
    """Give the types between the brackets."""
    return _types(written, "__args__", ())


def needs_brackets(kind: object) -> bool:
    """Say whether a type doesn't tell what is inside its values."""
    bare = kind is tuple or kind is frozenset
    return bare or _types(kind, "__parameters__", ()) != ()


def _is_said_of(written: object, kind: type[object]) -> TypeGuard[type[object]]:
    return before_brackets(written) is kind


class Field[T, F](Protocol):
    """What a field is to everything that is built with it."""

    @property
    @abstractmethod
    def value_type(self) -> type[object]:
        """The type of a value that is there."""

    @property
    @abstractmethod
    def written_type(self) -> type[object]:
        """The type as a declaration says it, with its brackets if it has any."""

    @property
    @abstractmethod
    def basic(self) -> "Field[object, object]":
        """The field without the parts around it."""

    @abstractmethod
    def validate(self, value: object) -> Accepted[T] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""


class FieldType[T, F](ABC):
    """What every kind of field stands on, from here or from elsewhere.

    ``accepts`` takes a ``T`` and ``validate`` gives one. So the type checkers
    keep ``T`` exact: a field of ``str`` is never one of ``str | None``.
    """

    __slots__ = ()

    @property
    @abstractmethod
    def value_type(self) -> type[object]:
        """The type of a value that is there."""

    @property
    def written_type(self) -> type[object]:
        """The type as a declaration says it, taken from ``FieldType[...]``.

        A kind that is made in another way, and has brackets, says it itself.
        """
        for base in _types(type(self), "__orig_bases__", ()):
            for written in in_brackets(base)[:1]:
                if _is_said_of(written, self.value_type):
                    return written
        return self.value_type

    @property
    def basic(self) -> Field[object, object]:
        """The field itself: nothing is around it."""
        return self

    @abstractmethod
    def validate(self, value: object) -> Accepted[T] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""

    def accepts(self, value: T) -> bool:
        """Say whether a value of the right type obeys."""
        return isinstance(self.validate(value), Accepted)


def absence(value: object) -> Rejected[Absence]:
    """Say why a value that is not of the field's type is refused."""
    if value is MISSING:
        return Rejected((IsMissing(),))
    if value is None:
        return Rejected((IsNull(),))
    return Rejected((WrongType(),))


def check_whole(setting: str, limit: object) -> None:
    """Refuse a limit that is not exactly a whole number."""
    if type(limit) is not int:
        raise DefinitionError(setting, "must be a whole number")


class Ordered(Protocol):
    """A type whose values stand in an order."""

    @abstractmethod
    def __lt__(self, other: Self, /) -> bool:
        """Say whether this value comes before the other."""


def check_order[T: Ordered](minimum: T | None, maximum: T | None) -> None:
    """Refuse limits that no value can meet."""
    if minimum is not None and maximum is not None and maximum < minimum:
        raise DefinitionError(setting="maximum", rule="is below minimum")


def outside[T: Ordered](
    value: T, minimum: T | None, maximum: T | None
) -> tuple[TooSmall[T] | TooLarge[T], ...]:
    """Say which limit the value breaks, if any; a limit may be left out."""
    if minimum is not None and value < minimum:
        return (TooSmall(minimum),)
    if maximum is not None and maximum < value:
        return (TooLarge(maximum),)
    return ()
