"""Accepted values, and what holds them."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import final, overload
from uuid import UUID

from dotmac_core.fields import (
    Accepted,
    Caught,
    FieldType,
    KeepsIdentity,
    judge,
    named,
    needs_brackets,
)


@final
@dataclass(frozen=True, slots=True)
class Value:
    """An accepted value, and whether somebody gave it or it was filled in."""

    name: str
    value: object
    given: bool


@final
@dataclass(frozen=True, slots=True)
class Values:
    """The accepted values of all fields, in the order of the schema."""

    items: tuple[Value, ...]

    def of(self, name: str) -> object:
        """Give the value of a field."""
        for item in self.items:
            if item.name == name:
                return item.value
        raise KeyError(name)

    @overload
    def read(self, name: str, kind: type[bool]) -> bool | None:
        """Give yes or no."""

    @overload
    def read(self, name: str, kind: type[int]) -> int | None:
        """Give a whole number."""

    @overload
    def read(self, name: str, kind: type[str]) -> str | None:
        """Give text."""

    @overload
    def read(self, name: str, kind: type[Decimal]) -> Decimal | None:
        """Give a decimal number."""

    @overload
    def read(self, name: str, kind: type[datetime]) -> datetime | None:
        """Give a moment."""

    @overload
    def read(self, name: str, kind: type[date]) -> date | None:
        """Give a day."""

    @overload
    def read(self, name: str, kind: type[UUID]) -> UUID | None:
        """Give a key."""

    @overload
    def read(self, name: str, kind: type[object]) -> object:
        """Give something of another class."""

    def read(self, name: str, kind: type[object]) -> object:
        """Give a value of exactly this class, or null.

        The type checkers know the classes of our own kinds. Of any other they are
        promised nothing: ``read_by`` proves its type.
        """
        if needs_brackets(kind):
            msg = f"{named(kind)} doesn't say what is inside: use read_by"
            raise TypeError(msg)
        value = self.of(name)
        if value is None or type(value) is kind:
            return value
        msg = f"{name} is not of type {named(kind)}"
        raise TypeError(msg)

    def read_by[T, F](self, name: str, kind: FieldType[T, F]) -> T | None:
        """Give a value of the type that a kind of field proves again."""
        value = self.of(name)
        if value is None:
            return None
        # The reader's own kind, never judged: asked now, as a declaration asks it.
        with Caught():
            value_type = kind.value_type
            if not needs_brackets(kind.written_type, value_type):
                answer = judge(kind, value)
                if isinstance(answer, Accepted) and type(answer.value) is value_type:
                    return answer.value
        msg = f"{name} is refused by {type(kind).__name__}"
        raise TypeError(msg)


class Holder(KeepsIdentity):
    """What holds accepted values. Every record is one."""

    __slots__ = ("__values__",)
    __values__: Values
