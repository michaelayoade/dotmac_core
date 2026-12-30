from dataclasses import FrozenInstanceError
from enum import StrEnum

import pytest

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    ForbiddenCharacter,
    IsEmpty,
    IsMissing,
    IsNull,
    Rejected,
    TooLong,
    TooShort,
    WrongType,
)
from dotmac_core.text_field import TextField

NAME = TextField(required=True, min_length=2, max_length=5)


class Loud(str):
    __slots__ = ()


class Choice(StrEnum):
    ONE = "one"


@pytest.mark.parametrize(
    "value",
    ["ab", "abcde", " ab ", "a b", "Ọlá", "李小龙", "😀😀", "e\u0301"],
)
def test_text_within_the_rules_is_accepted_unchanged(value: str) -> None:
    outcome = NAME.validate(value)
    assert outcome == Accepted(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "errors"),
    [
        (MISSING, (IsMissing(),)),
        (None, (IsNull(),)),
        (12, (WrongType(),)),
        (True, (WrongType(),)),
        (b"abc", (WrongType(),)),
        (["a", "b"], (WrongType(),)),
        (Loud("abc"), (WrongType(),)),
        (Choice.ONE, (WrongType(),)),
        ("", (IsEmpty(),)),
        (" ", (IsEmpty(),)),
        ("   ", (IsEmpty(),)),
        ("\t\n", (IsEmpty(),)),
        ("\u00a0\u3000", (IsEmpty(),)),
        ("a", (TooShort(minimum=2, actual=1),)),
        ("😀", (TooShort(minimum=2, actual=1),)),
        ("abcdef", (TooLong(maximum=5, actual=6),)),
        ("a\x00b", (ForbiddenCharacter(position=1),)),
        ("ab\n", (ForbiddenCharacter(position=2),)),
        ("\tab", (ForbiddenCharacter(position=0),)),
        ("ab\x7f", (ForbiddenCharacter(position=2),)),
        ("ab\x85", (ForbiddenCharacter(position=2),)),
        ("a\ud800b", (ForbiddenCharacter(position=1),)),
        ("a\u2028b", (ForbiddenCharacter(position=1),)),
        ("a\u2029b", (ForbiddenCharacter(position=1),)),
        ("a\x00\x01", (ForbiddenCharacter(position=1),)),
        ("\x00", (ForbiddenCharacter(0), TooShort(minimum=2, actual=1))),
        ("ab\ncdef", (ForbiddenCharacter(2), TooLong(maximum=5, actual=7))),
    ],
)
def test_other_values_are_refused_with_their_reasons(
    value: object, errors: tuple[object, ...]
) -> None:
    assert NAME.validate(value) == Rejected(errors)


def test_the_shortest_length_is_one_unless_said_otherwise() -> None:
    assert TextField(required=True, max_length=1).validate("a") == Accepted("a")


def test_an_error_never_shows_the_value() -> None:
    assert "secret" not in repr(NAME.validate("secret\x00"))


@pytest.mark.parametrize(
    ("rules", "reason"),
    [
        ({"required": False, "max_length": 5}, "required"),
        ({"required": 1, "max_length": 5}, "required"),
        ({"min_length": 0, "max_length": 5}, "min_length"),
        ({"min_length": -1, "max_length": 5}, "min_length"),
        ({"min_length": 3, "max_length": 2}, "max_length"),
        ({"max_length": 0}, "max_length"),
        ({"min_length": True, "max_length": 5}, "min_length"),
        ({"min_length": "2", "max_length": 5}, "min_length"),
        ({"max_length": True}, "max_length"),
        ({"max_length": 5.0}, "max_length"),
        ({"max_length": None}, "max_length"),
    ],
)
def test_a_wrong_definition_is_refused(rules: dict[str, object], reason: str) -> None:
    with pytest.raises(DefinitionError) as refused:
        TextField(**{"required": True, **rules})
    assert refused.value.setting == reason
    assert str(refused.value).startswith(f"{reason}: ")


@pytest.mark.parametrize("rules", [{}, {"required": True}, {"max_length": 5}])
def test_nothing_needed_is_guessed(rules: dict[str, object]) -> None:
    with pytest.raises(TypeError):
        TextField(**rules)


def test_the_shortest_and_longest_may_be_the_same() -> None:
    exact = TextField(required=True, min_length=2, max_length=2)
    assert exact.validate("ab") == Accepted("ab")


def test_a_definition_cannot_be_changed() -> None:
    with pytest.raises(FrozenInstanceError):
        NAME.max_length = 9
    assert NAME == TextField(required=True, min_length=2, max_length=5)
    assert NAME != TextField(required=True, min_length=2, max_length=6)
    assert repr(NAME) == "TextField(required=True, min_length=2, max_length=5)"
