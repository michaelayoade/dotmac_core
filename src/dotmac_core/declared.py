"""How a field is declared in a record."""

from abc import abstractmethod
from dataclasses import dataclass
from inspect import currentframe
from typing import Final, Protocol, Self, TypeGuard, final, overload, override

from dotmac_core.fields import MISSING, DefinitionError, Field, FieldType, Missing


@final
@dataclass(frozen=True, slots=True)
class Declared[T]:
    """A field of a record, and what holds when its value is left out.

    It tells the type checkers which type the value has in a record.
    """

    field: Field[object, object]
    default: object
    #: The one run of a class statement in which it was declared, if any.
    place: object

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


def is_declared(value: object) -> TypeGuard[Declared[object]]:
    """Say whether something is a declaration."""
    return type(value) is Declared


def check_name(name: object) -> None:
    """Refuse a name that can't be that of a field or a source."""
    if (
        type(name) is not str
        or not name.isascii()
        or not name.isidentifier()
        or name.startswith("_")
    ):
        rule = "must be ASCII letters, digits and _, starting with a letter"
        raise DefinitionError(str(name), rule)


@final
class Body(dict[str, object]):
    """What one run of a class statement fills. Its place is like no other."""

    def __init__(self) -> None:
        """Take a place."""
        self.place: Final = object()

    @override
    def __setitem__(self, name: str, value: object) -> None:
        """Refuse a wrong name, and a second declaration that hides the first."""
        if is_declared(value):
            check_name(name)
        if name in self and (is_declared(value) or is_declared(self[name])):
            raise DefinitionError(name, "must be there once")
        super().__setitem__(name, value)


class _Running(Protocol):
    @property
    @abstractmethod
    def f_locals(self) -> object:
        """The names that a running piece of code has."""


def _place(running: _Running | None) -> object:
    names = running and running.f_locals
    return names.place if isinstance(names, Body) else None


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
    here = currentframe()
    return Declared(kind, default, _place(here and here.f_back))
