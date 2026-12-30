"""Accepted values, and what holds them."""

from dataclasses import dataclass
from typing import TypeGuard, final

from dotmac_core.fields import Accepted, FieldType, needs_brackets


def _is_exactly[T](value: object, kind: type[T]) -> TypeGuard[T]:
    return type(value) is kind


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

    def read[T](self, name: str, kind: type[T]) -> T | None:
        """Give a value of a field that the type checkers don't know."""
        if needs_brackets(kind):
            msg = f"{kind.__name__} doesn't say what is inside: use read_by"
            raise TypeError(msg)
        value = self.of(name)
        if value is None or _is_exactly(value, kind):
            return value
        msg = f"{name} is not of type {kind.__name__}"
        raise TypeError(msg)

    def read_by[T, F](self, name: str, kind: FieldType[T, F]) -> T | None:
        """Give a value of the type that a kind of field proves again."""
        value = self.of(name)
        if value is None:
            return None
        answer = kind.validate(value)
        if isinstance(answer, Accepted):
            return answer.value
        msg = f"{name} is refused by {type(kind).__name__}"
        raise TypeError(msg)


class Holder:
    """What holds accepted values. Every record is one."""

    __slots__ = ("__values__",)
    __values__: Values
