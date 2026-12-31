"""What a value carries, by the one definition that says whether it can change."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from enum import Enum
from operator import eq
from typing import override
from uuid import UUID

import pytest
from fixed import assert_fixed, gives, said

from dotmac_core.unchangeable import Spelling, cannot_change, carried


class State(Enum):
    OPEN = "open"


@dataclass(frozen=True)
class Held:
    one: int = 1

    def __post_init__(self) -> None:
        object.__setattr__(self, "beside", 2)


class Slots:
    __slots__ = ("filled", "left_out")

    def __init__(self) -> None:
        self.filled = 1


class Marked(frozenset[object]):
    """Not exactly a frozen set: what is put on it counts."""


def marked() -> object:
    one = Marked((1,))
    one.__dict__["mark"] = 2
    return one


def spelled() -> object:
    one = object.__new__(Spelling)
    object.__setattr__(one, "alias", int)
    return one


def named(name: str) -> object:
    one = type(name, (), {})()
    one.__dict__["mark"] = 2
    return one


class Claims:
    def __init__(self) -> None:
        self.mark = 2

    @property
    @override
    def __class__(self) -> type:
        return Spelling


KEY = UUID(int=7)
ZONE = timezone(timedelta(hours=1), "west")


@pytest.mark.parametrize(
    ("value", "held"),
    [
        (frozenset((3, "a")), {3: 3, "a": "a"}),
        (("a", "a"), {0: "a", 1: "a"}),
        (KEY, {0: 7, 1: KEY.is_safe}),
        (ZONE, {0: timedelta(hours=1), 1: "west"}),
        (datetime(2026, 1, 1, tzinfo=UTC), {0: UTC}),
        (Held(), {"one": 1, "beside": 2}),
        (Slots(), {"filled": 1}),
        (marked(), {"mark": 2}),
        (named("frozenset"), {"mark": 2}),
        (named("Spelling"), {"mark": 2}),
        (Claims(), {"mark": 2}),
        (spelled(), {"alias": int}),
        (State.OPEN, {}),
        (Held, {}),
        (1, {}),
    ],
    ids=[
        "frozen set",
        "tuple",
        "uuid",
        "zone",
        "moment",
        "data",
        "slots",
        "own frozen set",
        "named frozen set",
        "named spelling",
        "calls itself",
        "spelling",
        "choice",
        "class",
        "number",
    ],
)
def test_what_each_value_carries(value: object, held: dict[object, object]) -> None:
    claim = gives(eq, gives(carried, value), held)
    assert claim


def test_only_link_makes_a_spelling() -> None:
    answer = said(Spelling)
    assert answer == "TypeError: only Link makes a spelling"


def test_a_spelling_stays_as_it_is_and_is_not_looked_into() -> None:
    """``Link`` judged what is in it, so a list in it is not judged again."""
    one = object.__new__(Spelling)
    object.__setattr__(one, "alias", [])
    answer = gives(cannot_change, one)
    assert answer is True
    assert_fixed(one)
