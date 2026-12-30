from collections import deque
from collections.abc import Callable, Iterator
from copy import copy, deepcopy
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum, EnumType, Flag, FlagBoundary, IntEnum, IntFlag, StrEnum
from functools import cached_property
from pickle import dumps, loads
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


def forged(*bases: type) -> type:
    """A class of the right maker, but nothing was made by it."""
    names = {"_member_type_": object, "_member_map_": {}}
    made = type.__new__(EnumType, "Forged", bases, names)
    made._member_map_["ONE"] = object.__new__(made)
    return made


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
        ({"choices": forged()}, "choices", "must be an enumeration with choices"),
        ({"choices": forged(Enum)}, "choices", "must hold only what can't change"),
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


def test_the_order_in_which_attributes_were_set_does_not_matter() -> None:
    door = open_or_shut()
    door["OPEN"].first = "one"
    door["OPEN"].second = "two"
    declared = ChoiceField(choices=door)
    del door["OPEN"].first
    door["OPEN"].first = "one"
    assert ChoiceField(choices=door) == declared
    door["OPEN"].first, door["OPEN"].second = "two", "one"
    assert ChoiceField(choices=door) != declared


def test_content_under_another_name_is_other_content() -> None:
    door = open_or_shut()
    door["OPEN"].label = "x"
    declared = ChoiceField(choices=door)
    door["OPEN"].title = door["OPEN"].label
    del door["OPEN"].label
    assert ChoiceField(choices=door) != declared


@pytest.mark.parametrize("base", [Flag, IntFlag])
@pytest.mark.parametrize("boundary", FlagBoundary)
def test_calculating_with_flags_changes_no_choice(
    base: type[Flag], boundary: FlagBoundary
) -> None:
    class Bits(base, boundary=boundary):
        A = 1
        C = 4

    before = ChoiceField(choices=Bits)
    for one in Bits:
        assert ~one is not one
        assert one | Bits.A in (one, Bits.A | Bits.C)
        for declared in (before, ChoiceField(choices=Bits)):
            assert declared.validate(one) == Accepted(one)
            assert declared == before


def test_another_name_for_the_class_changes_nothing() -> None:
    door = open_or_shut()
    declared = ChoiceField(choices=door)
    door.__name__ = "Gate"
    assert ChoiceField(choices=door) == declared


class Unhashable(Enum):
    A = 1
    B = 2

    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = None


def test_equality_does_not_ask_the_choices() -> None:
    declared = ChoiceField(choices=Unhashable)
    assert hash(declared) == hash(ChoiceField(choices=Unhashable))
    assert declared == ChoiceField(choices=Unhashable)
    kept = dict(Unhashable._member_map_)
    Unhashable._member_map_.pop("A")
    Unhashable._member_map_["C"] = kept["B"]
    changed = ChoiceField(choices=Unhashable)
    Unhashable._member_map_.clear()
    Unhashable._member_map_.update(kept)
    assert declared != changed


@pytest.mark.parametrize("again", [copy, deepcopy, lambda one: loads(dumps(one))])  # noqa: S301
def test_a_copy_is_as_good(again: Callable[[object], object]) -> None:
    assert again(field()) == field()
    assert again(field()).validate(State.OPEN) == Accepted(State.OPEN)


@pytest.mark.parametrize("name", ["_value_", "label"])
def test_a_choice_whose_content_is_replaced_is_no_longer_that_choice(name: str) -> None:
    class Door(Enum):
        OPEN = 1
        SHUT = 2

        def __init__(self, _: int) -> None:
            self.label = "x"

    declared = ChoiceField(choices=Door)
    before = getattr(Door.OPEN, name)
    setattr(Door.OPEN, name, [])
    assert declared.validate(Door.OPEN) == Rejected((WrongType(),))
    assert declared.validate(Door.SHUT) == Accepted(Door.SHUT)
    setattr(Door.OPEN, name, before)
    assert declared.validate(Door.OPEN) == Accepted(Door.OPEN)
    delattr(Door.OPEN, name)
    assert declared.validate(Door.OPEN) == Rejected((WrongType(),))


@pytest.mark.parametrize("name", ["_inverted_", "__objclass__"])
def test_pythons_own_names_cannot_take_something_else_later(name: str) -> None:
    class Two(Flag):
        A = 1
        B = 2

    declared = ChoiceField(choices=Two)
    assert ~Two.A is Two.B
    before = getattr(Two.A, name)
    setattr(Two.A, name, [])
    assert declared.validate(Two.A) == Rejected((WrongType(),))
    setattr(Two.A, name, before)
    assert declared.validate(Two.A) == Accepted(Two.A)


@pytest.mark.parametrize("again", [copy, deepcopy])
def test_a_copy_judges_like_the_original(again: Callable[[object], object]) -> None:
    door = open_or_shut()
    declared = ChoiceField(choices=door)
    door["OPEN"]._value_ = "other"
    assert again(declared) == declared
    assert again(declared).validate(door["OPEN"]) == Rejected((WrongType(),))


def test_a_deleted_attribute_is_noticed_whatever_it_was() -> None:
    door = open_or_shut()
    door["OPEN"].label = MISSING
    declared = ChoiceField(choices=door)
    assert declared.validate(door["OPEN"]) == Accepted(door["OPEN"])
    del door["OPEN"].label
    assert declared.validate(door["OPEN"]) == Rejected((WrongType(),))


def test_what_python_or_a_program_adds_later_does_not_matter() -> None:
    class Late(Flag):
        A = 1
        B = 2

        @cached_property
        def more(self) -> list[int]:
            return [1]

    declared = ChoiceField(choices=Late)
    assert Late.A.more == [1]
    assert ~Late.A is Late.B
    assert declared.validate(Late.A) == Accepted(Late.A)


def test_the_opposite_of_a_flag_is_filled_in_by_python() -> None:
    class Two(Flag):
        A = 1
        B = 2

    Two.A._inverted_ = None
    declared = ChoiceField(choices=Two)
    assert ~Two.A is Two.B
    assert Two.A._inverted_ is Two.B
    assert declared.validate(Two.A) == Accepted(Two.A)


def test_missing_is_no_choice_even_in_disguise() -> None:
    door = open_or_shut()
    door._member_map_["MORE"] = MISSING
    MISSING.__class__ = door
    try:
        with pytest.raises(DefinitionError):
            ChoiceField(choices=door)
    finally:
        MISSING.__class__ = Missing


def test_choices_may_know_each_other() -> None:
    door = open_or_shut()
    door["OPEN"].opposite = door["SHUT"]
    door["SHUT"].opposite = door["OPEN"]
    declared = ChoiceField(choices=door)
    assert declared.validate(door["OPEN"]) == Accepted(door["OPEN"])
    door["SHUT"]._value_ = []
    assert declared.validate(door["OPEN"]) == Rejected((WrongType(),))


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


def identifier() -> type[Enum]:
    """Python lets a program take the number out of it."""
    return Enum("Wrong", {"A": UUID(int=1)})


def flag_with_a_list_as_its_opposite() -> type[Enum]:
    made = Flag("Wrong", {"A": 1})
    made["A"]._inverted_ = []
    return made


def of_an_opposite_that_is_no_flag() -> type[Enum]:
    class Side(Enum):
        LEFT = []  # noqa: RUF012
        RIGHT = 1

        def __init__(self, value: object) -> None:
            if value == 1:
                self._inverted_ = type(self).LEFT

    return Enum("Wrong", {"A": Side.RIGHT})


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


def shows_only_a_part(base: type, whole: object) -> type[Enum]:
    class Wrong(base, Enum):
        A = 1

        def __new__(cls, value: int) -> Self:
            made = base.__new__(cls, whole)
            made._value_ = value
            return made

        def __iter__(self) -> Iterator[object]:
            return iter(())

    return Wrong


def tuple_that_shows_a_part() -> type[Enum]:
    return shows_only_a_part(tuple, (1, []))


def set_that_shows_a_part() -> type[Enum]:
    return shows_only_a_part(frozenset, {(1, data()["A"])})


def under_pythons_own_name(name: str) -> type[Enum]:
    class Wrong(Enum):
        A = 1

        def __init__(self, _: int) -> None:
            setattr(self, name, [])

    return Wrong


def opposite() -> type[Enum]:
    return under_pythons_own_name("_inverted_")


def owner() -> type[Enum]:
    return under_pythons_own_name("__objclass__")


def hides_what_it_holds() -> type[Enum]:
    class Wrong(Enum):
        A = ["x"]  # noqa: RUF012

        @property
        def __dict__(self) -> dict[str, object]:
            return {"_value_": 1}

    return Wrong


def answers_for_itself() -> type[Enum]:
    class Wrong(Enum):
        A = ["x"]  # noqa: RUF012

        def __getattribute__(self, name: str) -> object:
            if name == "__dict__":
                return {"_value_": 1}
            return super().__getattribute__(name)

    return Wrong


def is_a_tuple_with_a_list() -> type[Enum]:
    class Wrong(tuple, Enum):
        __slots__ = ()
        A = (1, ["x"])

        def __new__(cls, *values: object) -> Self:
            made = tuple.__new__(cls, values)
            made._value_ = 1
            return made

    return Wrong


@pytest.mark.parametrize(
    "made",
    [
        opposite,
        owner,
        hides_what_it_holds,
        answers_for_itself,
        is_a_tuple_with_a_list,
        tuple_that_shows_a_part,
        set_that_shows_a_part,
        listed,
        deep_inside,
        data,
        set_later,
        flag_with_a_list_as_its_opposite,
        of_an_opposite_that_is_no_flag,
        identifier,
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


class Pair(tuple, Enum):
    __slots__ = ()
    A = (1, 2)
    B = (1, (2, "x"))


class Group(frozenset, Enum):
    A = frozenset({1, 2})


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


class Side(Enum):
    """No flag: this name means nothing special here."""

    LEFT = 1

    def __init__(self, _: int) -> None:
        self._inverted_ = "right"


FIXED = Enum(
    "FIXED",
    {
        "NONE": None,
        "YES": True,
        "HALF": 0.5,
        "RAW": b"x",
        "RATE": Decimal("0.075"),
        "DAY": date(2026, 1, 1),
        "BARE": object(),
        "PLAIN": Side.LEFT,
        "OTHER": State.OPEN,
        "MORE": (1, "x", (None, frozenset({2, State.SHUT}))),
    },
)


@pytest.mark.parametrize(
    "choices", [FIXED, Level, Described, Days, Nothing, State, Pair, Group]
)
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
