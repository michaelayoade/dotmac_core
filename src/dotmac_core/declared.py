"""How a field is declared in a record."""

from dataclasses import dataclass
from inspect import currentframe
from types import CodeType
from typing import Self, final, overload

from dotmac_core.fields import MISSING, Field, FieldType, Missing


@final
@dataclass(frozen=True, slots=True)
class Declared[T]:
    """A field of a record, and what holds when its value is left out.

    It tells the type checkers which type the value has in a record.
    """

    field: Field[object, object]
    default: object
    #: The piece of code in which it was declared.
    place: CodeType | None

    @overload
    def __get__(self, record: None, owner: type[object]) -> Self:
        """On the class: the declaration itself."""

    @overload
    def __get__(self, record: object, owner: type[object]) -> T:
        """On a record: the value."""

    def __get__(self, record: object, owner: type[object]) -> Self | T:
        """Give the declaration itself on the class."""
        if record is None:
            return self
        msg = "only a record holds values"
        raise AttributeError(msg)

    def __set__(self, record: object, value: T) -> None:
        """Refuse: a record is never changed."""
        msg = "a value can't be set"
        raise AttributeError(msg)


def calling_code() -> CodeType | None:
    """Give the piece of code that called the function that asks."""
    here = currentframe()
    asking = here and here.f_back
    caller = asking and asking.f_back
    return caller and caller.f_code


@overload
def field[T, F](kind: FieldType[T, F]) -> Declared[T]:
    """Declare a field that must be given."""


@overload
def field[T, F](kind: FieldType[T, F], *, default: T) -> Declared[T]:
    """Declare a field that may be left out."""


def field[T, F](
    kind: FieldType[T, F], *, default: T | Missing = MISSING
) -> Declared[T]:
    """Declare a field, directly in the class of its record."""
    return Declared(kind, default, calling_code())
