from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum, EnumType, Flag, IntEnum, StrEnum
from typing import Self
from uuid import UUID

import pytest
from fixed import assert_fixed

from dotmac_core.choice_field import ChoiceField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Missing,
    Rejected,
    WrongType,
)


class State(StrEnum):
    OPEN = "open"
    SHUT = "shut"
    CLOSED = "shut"


class Other(StrEnum):
    OPEN = "open"


class Empty(Enum):
    pass


class Days(Flag):
    NONE = 0
    MONDAY = 1
    SATURDAY = 2
    SUNDAY = 4
    WEEKEND = 6


class Nothing(Flag):
    NONE = 0


class Pretender:
    @property
    def __class__(self) -> type:
        return State


class LooksAlike:
    """Has members of its own type, but Python's Enum didn't make it."""

    __members__: dict[str, object]


LooksAlike.__members__ = {"ONE": LooksAlike()}


class SaysItIs(type):
    @property
    def __class__(cls) -> type:
        return EnumType


class AlsoFalse(metaclass=SaysItIs):
    __members__: dict[str, object]


AlsoFalse.__members__ = {"ONE": AlsoFalse()}


def field() -> ChoiceField[State]:
    return ChoiceField(choices=State)


@pytest.mark.parametrize("value", [State.OPEN, State.SHUT, State.CLOSED])
def test_a_choice_is_accepted_unchanged(value: State) -> None:
    outcome = field().validate(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, IsMissing()),
        (None, IsNull()),
        ("open", WrongType()),
        ("OPEN", WrongType()),
        ("", WrongType()),
        (Other.OPEN, WrongType()),
        (State, WrongType()),
        (Pretender(), WrongType()),
    ],
    ids=lambda one: type(one).__name__,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    assert field().validate(value) == Rejected((error,))


def test_of_flags_only_what_has_a_name_is_a_choice() -> None:
    day = ChoiceField(choices=Days)
    for named in (Days.NONE, Days.MONDAY, Days.WEEKEND):
        assert day.validate(named) == Accepted(named)
    assert day.validate(Days.MONDAY | Days.SUNDAY) == Rejected((WrongType(),))


def test_a_list_with_only_a_zero_flag_has_a_choice() -> None:
    assert ChoiceField(choices=Nothing).validate(Nothing.NONE) == Accepted(Nothing.NONE)


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"choices": Missing}, "choices", "must be an enumeration with choices"),
        ({"choices": Empty}, "choices", "must be an enumeration with choices"),
        ({"choices": ["a"]}, "choices", "must be an enumeration with choices"),
        ({"choices": State.OPEN}, "choices", "must be an enumeration with choices"),
        ({"choices": [State.OPEN]}, "choices", "must be an enumeration with choices"),
        ({"choices": type(None)}, "choices", "must be an enumeration with choices"),
        ({"choices": str}, "choices", "must be an enumeration with choices"),
        ({"choices": None}, "choices", "must be an enumeration with choices"),
        ({"choices": LooksAlike}, "choices", "must be an enumeration with choices"),
        ({"choices": AlsoFalse}, "choices", "must be an enumeration with choices"),
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    with pytest.raises(DefinitionError) as refused:
        ChoiceField(**{"choices": State, **rules})
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


def test_everything_is_said_and_named() -> None:
    with pytest.raises(TypeError):
        ChoiceField()
    with pytest.raises(TypeError):
        ChoiceField(State)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    assert ChoiceField(choices=State) == field()
    assert ChoiceField(choices=Other) != field()


# The choices are those of the moment of declaration.


def open_or_shut() -> type[Enum]:
    return Enum("Door", {"OPEN": "open", "SHUT": "shut"})


@pytest.mark.parametrize("added", [MISSING, None, "loose", State.OPEN])
def test_what_is_added_afterwards_is_no_choice(added: object) -> None:
    door = open_or_shut()
    declared = ChoiceField(choices=door)
    before = declared.validate(added)
    door._member_map_["MORE"] = added
    assert declared.validate(added) == before
    assert isinstance(before, Rejected)


def test_a_missing_value_stays_missing() -> None:
    door = open_or_shut()
    declared = ChoiceField(choices=door)
    door._member_map_["MORE"] = MISSING
    assert declared.validate(MISSING) == Rejected((IsMissing(),))


def test_what_is_taken_out_afterwards_stays_a_choice() -> None:
    door = open_or_shut()
    declared = ChoiceField(choices=door)
    kept = door["OPEN"]
    del door._member_map_["OPEN"]
    assert declared.validate(kept) == Accepted(kept)
    door._member_map_.clear()
    assert declared.validate(kept) == Accepted(kept)


@pytest.mark.parametrize("added", [MISSING, None, "loose", State.OPEN])
def test_something_put_in_before_is_refused(added: object) -> None:
    door = open_or_shut()
    door._member_map_["MORE"] = added
    with pytest.raises(DefinitionError) as refused:
        ChoiceField(choices=door)
    assert str(refused.value) == "choices: must be an enumeration with choices"


def test_fields_with_other_choices_are_not_equal() -> None:
    door = open_or_shut()
    declared = ChoiceField(choices=door)
    assert declared == ChoiceField(choices=door)
    assert hash(declared) == hash(ChoiceField(choices=door))
    del door._member_map_["OPEN"]
    assert declared != ChoiceField(choices=door)


# What a choice holds can't change.


@dataclass(frozen=True)
class Data:
    size: int


def listed() -> type[Enum]:
    return Enum("Wrong", {"A": 1, "B": ["x"]})


def deep_inside() -> type[Enum]:
    return Enum("Wrong", {"A": (1, frozenset({(2, 3)}), ("x", {}))})


def data() -> type[Enum]:
    return Enum("Wrong", {"A": Data(1)})


def set_later() -> type[Enum]:
    class Wrong(Enum):
        A = 1

        def __init__(self, _: int) -> None:
            self.more = []

    return Wrong


def of_a_changeable_choice() -> type[Enum]:
    return Enum("Wrong", {"A": set_later()["A"]})


def is_a_list() -> type[Enum]:
    class Wrong(list, Enum):
        A = "a"

        def __new__(cls, value: str) -> Self:
            made = list.__new__(cls)
            made._value_ = value
            return made

    return Wrong


def is_a_queue() -> type[Enum]:
    class Wrong(deque, Enum):
        A = "a"

        def __new__(cls, value: str) -> Self:
            made = deque.__new__(cls)
            made._value_ = value
            return made

    return Wrong


def with_slots() -> type[Enum]:
    class Slotted:
        __slots__ = ("more",)

    class Wrong(Slotted, Enum):
        A = 1

        def __init__(self, _: int) -> None:
            self.more = []

    return Wrong


@pytest.mark.parametrize(
    "made",
    [
        listed,
        deep_inside,
        data,
        set_later,
        of_a_changeable_choice,
        is_a_list,
        is_a_queue,
        with_slots,
    ],
    ids=lambda one: one.__name__,
)
def test_a_choice_that_can_change_is_refused(made: Callable[[], type[Enum]]) -> None:
    with pytest.raises(DefinitionError) as refused:
        ChoiceField(choices=made())
    assert str(refused.value) == "choices: must hold only what can't change"


class Level(IntEnum):
    LOW = 1


class Described(Enum):
    """Methods, properties and fixed attributes are welcome."""

    LOW = (1, "low")
    HIGH = (2, "high")

    def __init__(self, rank: int, label: str) -> None:
        self.rank = rank
        self.label = label

    @property
    def shown(self) -> str:
        return self.label.title()


FIXED = Enum(
    "FIXED",
    {
        "NONE": None,
        "YES": True,
        "HALF": 0.5,
        "RAW": b"x",
        "RATE": Decimal("0.075"),
        "DAY": date(2026, 1, 1),
        "KEY": UUID(int=1),
        "BARE": object(),
        "OTHER": State.OPEN,
        "MORE": (1, "x", (None, frozenset({2, State.SHUT}))),
    },
)


@pytest.mark.parametrize("choices", [FIXED, Level, Described, Days, Nothing, State])
def test_every_choice_that_cannot_change_is_taken(choices: type[Enum]) -> None:
    declared = ChoiceField(choices=choices)
    for one in choices:
        assert declared.validate(one) == Accepted(one)


def test_flags_that_were_used_before_are_still_taken() -> None:
    assert ~Days.MONDAY != Days.MONDAY
    assert ~Days.WEEKEND != Days.WEEKEND
    assert ChoiceField(choices=Days) == ChoiceField(choices=Days)


def test_the_kept_choices_are_not_shown_twice() -> None:
    assert repr(field()) == f"ChoiceField(choices={State!r})"
