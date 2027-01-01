"""How a field is declared in a record."""

from abc import abstractmethod
from dataclasses import dataclass
from dataclasses import field as part
from inspect import currentframe
from typing import Final, Protocol, Self, TypeGuard, final, overload, override

from dotmac_core.fields import (
    MISSING,
    DefinitionError,
    Field,
    FieldType,
    KeepsIdentity,
    Missing,
    shown,
)
from dotmac_core.values import Holder


@final
@dataclass(frozen=True, slots=True)
class Declaration[Given, Taken](KeepsIdentity):
    """A field of a record, and what holds when its value is left out.

    It tells the type checkers which type the value has in a record: the type that
    is given and the one that is taken. Both are the same, and by naming them apart
    every type checker also sees that ``tuple[int, ...]`` isn't ``tuple[int, int]``.
    """

    field: Field[object, object]
    default: object
    #: The one run of a class statement in which it was declared, if any.
    place: object
    #: Python fills this in when the class is made.
    name: str = ""
    #: The class of its values as its member keeps it: written once, by the class
    #: that was made of this declaration.
    _of: type[object] | None = part(init=False, repr=False, compare=False, default=None)
    #: Who claimed it: set by the class that is being made of it, in one step.
    _claim: dict[str, object] = part(
        init=False, repr=False, compare=False, default_factory=dict[str, object]
    )

    def __set_name__(self, owner: type[object], name: str) -> None:
        """Learn the first name; the class that is made writes the one it uses."""
        if not self.name:
            object.__setattr__(self, "name", name)

    @overload
    def __get__(self, record: None, owner: type[object]) -> Self:
        """On the class: the declaration itself."""

    @overload
    def __get__(self, record: object, owner: type[object]) -> Given:
        """On a record: the value."""

    def __get__(self, record: object, owner: type[object]) -> Self | Given:
        """Give the declaration itself on the class, and the value on a record."""
        if record is None:
            return self
        if isinstance(record, Holder):
            value = record.__values__.of(self.name)
            if self._is_mine(value):
                return value
        msg = "only a record holds values"
        raise AttributeError(msg)

    def _is_mine(self, value: object) -> TypeGuard[Given]:
        # Its field accepted it before; this proves the type to the type checkers.
        return value is None or type(value) is self._of

    def __set__(self, record: object, value: Taken) -> None:
        """Refuse: a record is never changed."""
        msg = "a value can't be set"
        raise AttributeError(msg)


#: What a record says: ``name: Declared[str] = field(...)``.
type Declared[T] = Declaration[T, T]


def is_declared(value: object) -> TypeGuard[Declaration[object, object]]:
    """Say whether something is a declaration."""
    return type(value) is Declaration


def check_name(name: object) -> None:
    """Refuse a name that can't be that of a field or a source."""
    if (
        type(name) is not str
        or not name.isascii()
        or not name.isidentifier()
        or name.startswith("_")
    ):
        rule = "must be ASCII letters, digits and _, starting with a letter"
        raise DefinitionError(shown(name), rule)


@final
class Body(dict[str, object]):
    """What one run of a class statement fills. Its place is like no other."""

    def __init__(self) -> None:
        """Take a place."""
        self.place: Final = object()

    @override
    def __setitem__(self, name: str, value: object) -> None:
        """Refuse a second declaration, which would hide the first."""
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
    return Declaration(kind, default, _place(here and here.f_back))
