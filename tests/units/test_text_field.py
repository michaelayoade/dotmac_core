from dataclasses import FrozenInstanceError, fields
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


def name_field() -> TextField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return TextField(required=True, min_length=2, max_length=5)


class Loud(str):
    __slots__ = ()


class Choice(StrEnum):
    ONE = "one"


@pytest.mark.parametrize(
    "value",
    ["ab", "abcde", " ab ", "a b", "Ọlá", "李小龙", "😀😀", "e\u0301"],
)
def test_text_within_the_rules_is_accepted_unchanged(value: str) -> None:
    outcome = name_field().validate(value)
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
    assert name_field().validate(value) == Rejected(errors)


def test_the_shortest_length_is_one_unless_said_otherwise() -> None:
    assert TextField(required=True, max_length=1).validate("a") == Accepted("a")


def test_an_error_never_shows_the_value() -> None:
    assert "secret" not in repr(name_field().validate("secret\x00"))


ANSWERS = [
    IsMissing(),
    IsNull(),
    WrongType(),
    IsEmpty(),
    ForbiddenCharacter(position=0),
    TooShort(minimum=2, actual=1),
    TooLong(maximum=5, actual=6),
    Accepted("ab"),
    Rejected((IsNull(),)),
]


@pytest.mark.parametrize("answer", ANSWERS, ids=lambda one: type(one).__name__)
def test_an_answer_cannot_be_changed(answer: object) -> None:
    assert_fixed(answer)


def test_a_definition_cannot_be_changed() -> None:
    assert_fixed(name_field())


def assert_fixed(answer: object) -> None:
    for name in ["extra", *(field.name for field in fields(answer))]:
        with pytest.raises((FrozenInstanceError, TypeError)):
            setattr(answer, name, 1)
    assert not hasattr(answer, "__dict__")


WHOLE = "must be a whole number"


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"required": False, "max_length": 5}, "required", "must be True"),
        ({"required": 1, "max_length": 5}, "required", "must be True"),
        ({"min_length": 0, "max_length": 5}, "min_length", "must be 1 or more"),
        ({"min_length": -1, "max_length": 5}, "min_length", "must be 1 or more"),
        ({"min_length": 3, "max_length": 2}, "max_length", "is below min_length"),
        (
            {"min_length": 10**5000, "max_length": 1},
            "max_length",
            "is below min_length",
        ),
        ({"max_length": 0}, "max_length", "must be 1 or more"),
        ({"min_length": True, "max_length": 5}, "min_length", WHOLE),
        ({"min_length": "2", "max_length": 5}, "min_length", WHOLE),
        ({"max_length": True}, "max_length", WHOLE),
        ({"max_length": 5.0}, "max_length", WHOLE),
        ({"max_length": None}, "max_length", WHOLE),
    ],
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    with pytest.raises(DefinitionError) as refused:
        TextField(**{"required": True, **rules})
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


@pytest.mark.parametrize("rules", [{}, {"required": True}, {"max_length": 5}])
def test_nothing_needed_is_guessed(rules: dict[str, object]) -> None:
    with pytest.raises(TypeError):
        TextField(**rules)


def test_settings_are_always_named() -> None:
    with pytest.raises(TypeError):
        TextField(True, 5)  # noqa: FBT003


def test_the_shortest_and_longest_may_be_the_same() -> None:
    exact = TextField(required=True, min_length=2, max_length=2)
    assert exact.validate("ab") == Accepted("ab")


def test_equal_definitions_are_equal() -> None:
    assert TextField(required=True, min_length=2, max_length=5) == name_field()
    assert TextField(required=True, min_length=2, max_length=6) != name_field()
