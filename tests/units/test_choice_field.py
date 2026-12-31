from collections.abc import Callable
from copy import copy, deepcopy
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum, Flag, FlagBoundary, IntEnum, IntFlag, StrEnum
from operator import eq, getitem, ne
from pickle import dumps, loads
from uuid import UUID

import pytest
from fixed import assert_fixed, gives, refuses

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


def field() -> ChoiceField[State]:
    return gives(ChoiceField, choices=State)


@pytest.mark.parametrize("value", [State.OPEN, State.SHUT, State.CLOSED])
def test_a_choice_is_accepted_unchanged(value: State) -> None:
    outcome = gives(field().validate, value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, lambda: gives(IsMissing)),
        (None, lambda: gives(IsNull)),
        ("open", lambda: gives(WrongType)),
        ("OPEN", lambda: gives(WrongType)),
        ("", lambda: gives(WrongType)),
        (Other.OPEN, lambda: gives(WrongType)),
        (State, lambda: gives(WrongType)),
        (Pretender(), lambda: gives(WrongType)),
    ],
    ids=[
        "Missing-IsMissing",
        "NoneType-IsNull",
        "str-WrongType0",
        "str-WrongType1",
        "str-WrongType2",
        "Other-WrongType",
        "EnumType-WrongType",
        "Pretender-WrongType",
    ],
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    error = gives(error)
    claim = gives(eq, gives(field().validate, value), gives(Rejected, (error,)))
    assert claim


def test_of_flags_only_what_has_a_name_is_a_choice() -> None:
    day = gives(ChoiceField, choices=Days)
    for named in (Days.NONE, Days.MONDAY, Days.WEEKEND):
        claim_1_8 = gives(eq, gives(day.validate, named), gives(Accepted, named))
        assert claim_1_8
    claim = gives(
        eq,
        gives(day.validate, Days.MONDAY | Days.SUNDAY),
        gives(Rejected, (gives(WrongType),)),
    )
    assert claim


def test_a_list_with_only_a_zero_flag_has_a_choice() -> None:
    claim = gives(
        eq,
        gives(gives(ChoiceField, choices=Nothing).validate, Nothing.NONE),
        gives(Accepted, Nothing.NONE),
    )
    assert claim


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
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    refused = refuses(DefinitionError, ChoiceField, **{"choices": State, **rules})
    assert refused.setting == setting
    assert str(refused) == f"{setting}: {rule}"


def test_everything_is_said_and_named() -> None:
    refuses(TypeError, ChoiceField)
    refuses(TypeError, ChoiceField, State)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    claim = gives(eq, gives(ChoiceField, choices=State), field())
    assert claim
    claim_2 = gives(ne, gives(ChoiceField, choices=Other), field())
    assert claim_2


# The choices are those of the moment of declaration.


def open_or_shut() -> type[Enum]:
    return Enum("Door", {"OPEN": "open", "SHUT": "shut"})


@pytest.mark.parametrize("added", [MISSING, None, "loose", State.OPEN])
def test_what_is_added_afterwards_is_no_choice(added: object) -> None:
    door = open_or_shut()
    declared = gives(ChoiceField, choices=door)
    before = gives(declared.validate, added)
    door._member_map_["MORE"] = added
    claim = gives(eq, gives(declared.validate, added), before)
    assert claim
    assert isinstance(before, Rejected)


def test_what_is_taken_out_afterwards_stays_a_choice() -> None:
    door = open_or_shut()
    declared = gives(ChoiceField, choices=door)
    kept = door["OPEN"]
    door._member_map_.clear()
    claim = gives(eq, gives(declared.validate, kept), gives(Accepted, kept))
    assert claim


class Unhashable(Enum):
    A = 1

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def test_a_field_can_be_a_key_whatever_its_choices_are() -> None:
    declared = gives(ChoiceField, choices=Unhashable)
    held = gives(dict, ((declared, 1),))
    claim = gives(getitem, held, gives(ChoiceField, choices=Unhashable))
    assert claim == 1


def test_a_copy_judges_like_the_original() -> None:
    for make in (copy, deepcopy, lambda one: loads(dumps(one))):  # noqa: S301
        again = gives(lambda make=make: make(field()))
        claim_1_8 = gives(eq, again, gives(field))
        assert claim_1_8
        claim_2_8 = gives(
            eq, gives(again.validate, State.OPEN), gives(Accepted, State.OPEN)
        )
        assert claim_2_8


@pytest.mark.parametrize("base", [Flag, IntFlag])
@pytest.mark.parametrize("boundary", FlagBoundary)
def test_calculating_with_flags_changes_no_choice(
    base: type[Flag], boundary: FlagBoundary
) -> None:
    class Bits(base, boundary=boundary):
        A = 1
        C = 4

    before = gives(ChoiceField, choices=Bits)
    for one in Bits:
        assert ~one is not one
        for declared in (before, gives(ChoiceField, choices=Bits)):
            claim_1_12 = gives(eq, gives(declared.validate, one), gives(Accepted, one))
            assert claim_1_12


# What a choice holds can't change.


@dataclass(frozen=True)
class Data:
    size: int


def listed() -> type[Enum]:
    return Enum("Wrong", {"A": 1, "B": ["x"]})


def deep_inside() -> type[Enum]:
    return Enum("Wrong", {"A": (1, ("x", {}))})


def data() -> type[Enum]:
    return Enum("Wrong", {"A": Data(1)})


def moment() -> type[Enum]:
    """Its time zone may be a changeable object."""
    return Enum("Wrong", {"A": datetime(2026, 1, 1, tzinfo=UTC)})


def deep(value: object) -> object:
    for _ in range(5000):
        value = (value,)
    return value


def deep_down() -> type[Enum]:
    class Wrong(Enum):
        A = 1

        def __init__(self, _: int) -> None:
            self.more = deep([])

    return Wrong


class NoHash(type):  # noqa: PLW1641
    """Compares its classes, and so gives them no hash."""

    def __eq__(cls, other: object) -> bool:
        return cls is other


def no_hash() -> type[Enum]:
    """Its choice is of a class that no set can hold."""
    return Enum("Wrong", {"A": NoHash("Model", (), {})()})


def set_when_made() -> type[Enum]:
    class Wrong(Enum):
        A = 1

        def __init__(self, _: int) -> None:
            self.more = []

    return Wrong


def is_a_list() -> type[Enum]:
    class Wrong(list, Enum):
        A = "a"

    return Wrong


@pytest.mark.parametrize(
    "made",
    [listed, deep_inside, deep_down, data, moment, no_hash, set_when_made, is_a_list],
    ids=lambda one: one.__name__,
)
def test_a_choice_that_can_change_is_refused(made: Callable[[], type[Enum]]) -> None:
    choices = made()
    refused = refuses(DefinitionError, ChoiceField, choices=choices)
    assert str(refused) == "choices: must hold only what can't change"


class Level(IntEnum):
    LOW = 1


class Pair(tuple, Enum):
    __slots__ = ()
    A = (1, 2)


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


@pytest.mark.parametrize("choices", [FIXED, Level, Described, Days, Nothing, Pair])
def test_every_choice_that_cannot_change_is_taken(choices: type[Enum]) -> None:
    declared = gives(ChoiceField, choices=choices)
    for one in choices:
        claim_1_8 = gives(eq, gives(declared.validate, one), gives(Accepted, one))
        assert claim_1_8


def test_it_does_not_matter_how_deep_a_choice_holds_something() -> None:
    class Made(Enum):
        A = 1

        def __init__(self, _: int) -> None:
            self.deep = deep(1)

    claim = gives(
        eq,
        gives(gives(ChoiceField, choices=Made).validate, Made.A),
        gives(Accepted, Made.A),
    )
    assert claim


def test_the_kept_choices_are_not_shown_twice() -> None:
    claim = gives(repr, field())
    assert claim == f"ChoiceField(choices={State!r})"
