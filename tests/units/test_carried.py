"""A value is judged by all that it carries, not only by its declared parts."""

from dataclasses import dataclass, field
from enum import Enum
from functools import cached_property
from operator import eq
from typing import ClassVar, override
from uuid import UUID
from weakref import proxy

import pytest
from fixed import gives, refuses, said

from dotmac_core.choice_field import ChoiceField
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.schema import Member
from dotmac_core.unchangeable import cannot_change, makes_unchangeable
from dotmac_core.uuid_field import UuidField


@dataclass(frozen=True)
class Plain:
    x: int = 1

    @property
    def seen(self) -> list[int]:
        """Is new each time, and stays outside."""
        return []


@dataclass(frozen=True)
class Remembers:
    x: int = 1

    @cached_property
    def seen(self) -> list[int]:
        return []


@dataclass(frozen=True)
class Inherits(Remembers):
    y: int = 1


class Remembered(cached_property):
    """Another one of the same sort."""


@dataclass(frozen=True)
class RemembersToo:
    seen = Remembered(lambda _: [])


@dataclass(frozen=True)
class Adds:
    """Puts something on itself that isn't declared."""

    more: object = field(default=(), repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "extra", self.more)
        object.__setattr__(self, "more", ())


class Slot:
    __slots__ = ("_kept",)


@dataclass(frozen=True, slots=True)
class AddsInSlot(Slot):
    """The same, in a slot of its base; it may be left empty."""

    more: object = ()

    def __post_init__(self) -> None:
        if self.more:
            object.__setattr__(self, "_kept", self.more)
            object.__setattr__(self, "more", ())


PATIENCE = 1000


@dataclass(frozen=True)
class Itself:
    """Knows itself, and says so when it is asked for ever."""

    asked: ClassVar[list[str]] = []

    def __post_init__(self) -> None:
        object.__setattr__(self, "me", self)

    def __getattribute__(self, name: str) -> object:
        Itself.asked.append(name)
        if len(Itself.asked) > PATIENCE:
            # ``gives`` makes an assertion of it, before a test that has no end.
            raise RuntimeError(name)
        return super().__getattribute__(name)


class Late(Enum):
    A = 1

    @cached_property
    def seen(self) -> list[int]:
        return []


class Fine(Enum):
    A = 1

    def __init__(self, number: int) -> None:
        self.extra = (number,)
        self.me = self


@dataclass(frozen=True)
class Of(FieldType[object, Absence]):
    kind: type[object]

    @override
    @property
    def value_type(self) -> type[object]:
        return self.kind

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[Absence]:
        return Accepted(value) if type(value) is self.kind else absence(value)


@dataclass(frozen=True)
class KindThatRemembers(Of):
    @cached_property
    def seen(self) -> list[int]:
        return []


@pytest.mark.parametrize(
    "kind",
    [Remembers, Inherits, RemembersToo],
    ids=lambda one: one.__name__,
)
def test_a_class_that_changes_later_makes_no_values(kind: type[object]) -> None:
    claim = not gives(makes_unchangeable, kind)
    assert claim
    of = Of(kind)
    refused = refuses(DefinitionError, Member, "a", of)
    assert str(refused) == "a: must have values that can't change"


@pytest.mark.parametrize(
    "value",
    [Remembers(), Adds([]), Adds(([],)), AddsInSlot([1])],
    ids=str,
)
def test_what_is_carried_can_change(value: object) -> None:
    claim = not gives(cannot_change, value)
    assert claim
    claim_2 = not gives(cannot_change, (value,))
    assert claim_2


@pytest.mark.parametrize(
    "value",
    [Plain(), Adds((1,)), AddsInSlot(), AddsInSlot((1,)), Itself(), Fine.A],
    ids=str,
)
def test_what_is_carried_cannot_change(value: object) -> None:
    claim = gives(cannot_change, value)
    assert claim is True
    claim_2 = gives(
        eq,
        gives(gives(Member, "a", Of(type(value))).validate, value),
        gives(Accepted, value),
    )
    assert claim_2


def test_a_record_refuses_what_carries_a_list() -> None:
    member = gives(Member, "a", Of(Adds))
    claim = gives(
        eq, gives(member.validate, Adds([])), gives(Rejected, (gives(WrongType),))
    )
    assert claim


def test_a_kind_that_remembers_is_refused() -> None:
    kind_that_remembers = KindThatRemembers(int)
    refused = refuses(DefinitionError, Member, "a", kind_that_remembers)
    assert str(refused) == "a: must be a field that can't change"


def test_what_a_choice_remembers_is_its_own() -> None:
    members = (
        gives(Member, "a", gives(ChoiceField, choices=Late)),
        gives(Member, "a", Of(Late)),
    )
    Late.A.seen.append(1)
    for member in members:
        claim = gives(eq, gives(member.validate, Late.A), gives(Accepted, Late.A))
        assert claim
    # A declaration made from now on judges what has been kept by then.
    refused = said(ChoiceField, choices=Late)
    claim = refused.startswith("DefinitionError")
    assert claim, refused


class Owner:
    """Is gone at once."""


def test_a_reference_to_what_is_gone_gets_an_answer() -> None:
    gone = proxy(Owner())
    claim = not gives(cannot_change, gone)
    assert claim
    answer = gives(
        gives(Member, "a", gives(UuidField)).validate, UUID(int=0, is_safe=gone)
    )
    claim_2 = gives(eq, answer, gives(Rejected, (gives(WrongType),)))
    assert claim_2
