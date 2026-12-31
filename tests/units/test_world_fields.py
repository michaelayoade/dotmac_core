"""Every small written type and every limit: what says too little, what is outside.

A written type is built from a description. It says too little exactly if the paper
says so of the whole, or some part of it, however deep, is one that is gone.
"""

from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
from typing import (  # noqa: UP035  # one of them is the old way of saying a tuple
    Generic,
    Tuple,
    TypeVar,
    final,
    override,
)

from fixed import gives, said

from dotmac_core.fields import (
    Accepted,
    FieldType,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
    check_order,
    in_brackets,
    needs_brackets,
    outside,
    shown,
)

T = TypeVar("T")


class Box(Generic[T]):  # noqa: UP046  # the old way, for both versions
    pass


class Told:
    """What says what is between its brackets."""

    def __init__(self, *parts: object) -> None:
        self.__args__ = parts


class Gone:
    """What says something that is no tuple: it says no type."""

    __args__: list[object] = []  # noqa: RUF012


#: Each with whether it says what is inside its values.
TYPES: dict[str, tuple[Callable[[], object], bool]] = {
    "tuple": (lambda: tuple, False),
    "Tuple": (lambda: Tuple, False),  # noqa: UP006  # the other way of saying it
    "empty tuple": (lambda: tuple[()], True),
    "pair": (lambda: tuple[int, str], True),
    "set": (lambda: frozenset, False),
    "set of": (lambda: frozenset[int], True),
    "int": (lambda: int, True),
    "open box": (lambda: Box, False),
    "box": (lambda: Box[int], True),
    "generic box": (lambda: Box[T], False),
}


def test_every_written_type_and_every_part_that_is_gone() -> None:
    wrong = [
        label
        for label, (made, says) in TYPES.items()
        if gives(needs_brackets, made()) is says
    ]
    for place, deep in product(range(3), (False, True)):
        parts: list[object] = [int, str, bytes]
        parts[place] = Told(int, Gone()) if deep else Gone()
        if not gives(needs_brackets, Told(*parts)):
            wrong.append(f"gone {place} {deep}")
        parts[place] = Told(int, str) if deep else int
        if gives(needs_brackets, Told(*parts)):
            wrong.append(f"told {place} {deep}")
        if gives(in_brackets, Told(*parts)) != tuple(parts):
            wrong.append(f"parts {place} {deep}")
    once = Told(int)
    if gives(needs_brackets, Told(once, once, once)):
        wrong.append("twice")
    assert not wrong, wrong


def test_every_pair_of_limits_and_every_value() -> None:
    limits = (None, 2, 4)
    wrong = []
    for minimum, maximum, value in product(limits, limits, range(1, 6)):
        if minimum is not None and maximum is not None and maximum < minimum:
            answer = said(check_order, minimum, maximum)
            if answer != "DefinitionError: maximum: is below minimum":
                wrong.append((minimum, maximum, answer))
            continue
        if said(check_order, minimum, maximum) != "made":
            wrong.append((minimum, maximum))
        expected: tuple[object, ...] = ()
        if minimum is not None and value < minimum:
            expected = (TooSmall(minimum),)
        elif maximum is not None and value > maximum:
            expected = (TooLarge(maximum),)
        if gives(outside, value, minimum, maximum) != expected:
            wrong.append((minimum, maximum, value))
    assert not wrong, wrong[:3]


@final
@dataclass(frozen=True, slots=True)
class Plain(FieldType[int, WrongType]):
    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(1)


@final
@dataclass(frozen=True, slots=True)
class OfText(FieldType[str | None, WrongType]):
    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[WrongType]:
        return Accepted("a")


@final
@dataclass(frozen=True, slots=True)
class OfEither(FieldType[int | str, WrongType]):
    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(1)


@final
@dataclass(frozen=True, slots=True)
class OfBoxes(FieldType[tuple[int, str], WrongType]):
    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[int, str]] | Rejected[WrongType]:
        return Rejected((WrongType(),))


def test_what_each_kind_writes_and_how_a_name_is_shown() -> None:
    written = {
        "plain": (Plain(), int),
        "nullable": (OfText(), str),
        "either": (OfEither(), int | str),
        "pair": (OfBoxes(), tuple[int, str]),
    }
    wrong = [
        label
        for label, (kind, expected) in written.items()
        if kind.written_type != expected
    ]
    names = (("a", "a"), (None, "None"), (7, "7"), (10**5000, "int"), ([], "list"))
    wrong += [type(n).__name__ for n, text in names if gives(shown, n) != text]
    assert not wrong, wrong
