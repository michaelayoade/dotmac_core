"""What every field shares: the answers to a value, and a wrong definition."""

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final, Protocol, Self, final, overload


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


class Field[T, F](Protocol):
    """What a field is to everything that is built with it."""

    @property
    @abstractmethod
    def value_type(self) -> type[object]:
        """The type of a value that is there."""

    @abstractmethod
    def basic(self) -> "Field[object, object]":
        """Give the field without the parts around it."""

    @abstractmethod
    def validate(self, value: object) -> Accepted[T] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""


class InRecord[T]:
    """Tell the type checkers which type a field's value has in a record."""

    __slots__ = ()

    @overload
    def __get__(self, record: None, owner: type[object]) -> Self:
        """On the class: the field itself."""

    @overload
    def __get__(self, record: object, owner: type[object]) -> T:
        """On a record: the value."""

    def __get__(self, record: object, owner: type[object]) -> Self | T:
        """Give the field itself on the class."""
        if record is None:
            return self
        msg = "only a record holds values"
        raise AttributeError(msg)

    def __set__(self, record: object, value: T) -> None:
        """Refuse: a record is never changed."""
        msg = "a value can't be set"
        raise AttributeError(msg)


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
