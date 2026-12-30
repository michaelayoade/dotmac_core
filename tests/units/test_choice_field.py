from enum import Enum, Flag, StrEnum

import pytest
from fixed import assert_fixed

from dotmac_core.choice_field import ChoiceField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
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
    MONDAY = 1
    TUESDAY = 2


class Pretender:
    @property
    def __class__(self) -> type:
        return State


def field() -> ChoiceField[State]:
    return ChoiceField(required=True, choices=State)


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


def test_a_combination_is_not_a_choice() -> None:
    day = ChoiceField(required=True, choices=Days)
    assert day.validate(Days.MONDAY) == Accepted(Days.MONDAY)
    assert day.validate(Days.MONDAY | Days.TUESDAY) == Rejected((WrongType(),))


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"required": False}, "required", "must be True"),
        ({"choices": Empty}, "choices", "must be an enumeration with choices"),
        ({"choices": ["a"]}, "choices", "must be an enumeration with choices"),
        ({"choices": State.OPEN}, "choices", "must be an enumeration with choices"),
        ({"choices": [State.OPEN]}, "choices", "must be an enumeration with choices"),
        ({"choices": type(None)}, "choices", "must be an enumeration with choices"),
        ({"choices": str}, "choices", "must be an enumeration with choices"),
        ({"choices": None}, "choices", "must be an enumeration with choices"),
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    with pytest.raises(DefinitionError) as refused:
        ChoiceField(**{"required": True, "choices": State, **rules})
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


def test_everything_is_said_and_named() -> None:
    with pytest.raises(TypeError):
        ChoiceField(required=True)
    with pytest.raises(TypeError):
        ChoiceField(choices=State)
    with pytest.raises(TypeError):
        ChoiceField(True, State)  # noqa: FBT003


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    assert ChoiceField(required=True, choices=State) == field()
    assert ChoiceField(required=True, choices=Other) != field()
