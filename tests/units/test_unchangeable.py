"""What a value carries, by the one definition that says whether it can change."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from enum import Enum
from operator import eq
from typing import ClassVar, override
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


#: How often a value may be asked, before the walk that has no end is stopped.
PATIENCE = 100


@dataclass(frozen=True)
class Counted:
    """Says how often its parts were looked at, and stops who asks for ever."""

    one: object = 1

    asked: ClassVar[list[str]] = []

    @override
    def __getattribute__(self, name: str) -> object:
        Counted.asked.append(name)
        if len(Counted.asked) > PATIENCE:
            # ``gives`` makes an assertion of it, before a test that has no end.
            raise RuntimeError(name)
        return super().__getattribute__(name)


def looks() -> int:
    return Counted.asked.count("__dict__")


def test_what_stands_in_many_places_is_looked_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Counted, "asked", [])
    shared = Counted()
    pair = (shared, shared)
    claim = gives(cannot_change, (pair, pair))
    assert claim is True
    claim = looks() == 1
    assert claim, looks()


def test_a_value_that_holds_itself_ends_the_walk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Counted, "asked", [])
    loop = Counted()
    object.__setattr__(loop, "one", loop)
    claim = gives(cannot_change, loop)
    assert claim is True
    claim = looks() == 1
    assert claim, looks()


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
