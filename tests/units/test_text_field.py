from enum import StrEnum
from operator import eq, ne

import pytest
from fixed import assert_fixed, gives, refuses

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.text_field import (
    ForbiddenCharacter,
    IsEmpty,
    TextField,
    TooLong,
    TooShort,
)


def name_field() -> TextField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return gives(TextField, min_length=2, max_length=5)


class Loud(str):
    __slots__ = ()


class Choice(StrEnum):
    ONE = "one"


@pytest.mark.parametrize(
    "value",
    ["ab", "abcde", " ab ", "a b", "Ọlá", "李小龙", "😀😀", "e\u0301"],
)
def test_text_within_the_rules_is_accepted_unchanged(value: str) -> None:
    outcome = gives(name_field().validate, value)
    claim = gives(eq, outcome, gives(Accepted, value))
    assert claim
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "errors"),
    [
        (MISSING, lambda: (gives(IsMissing),)),
        (None, lambda: (gives(IsNull),)),
        (12, lambda: (gives(WrongType),)),
        (True, lambda: (gives(WrongType),)),
        (b"abc", lambda: (gives(WrongType),)),
        (["a", "b"], lambda: (gives(WrongType),)),
        (Loud("abc"), lambda: (gives(WrongType),)),
        (Choice.ONE, lambda: (gives(WrongType),)),
        ("", lambda: (gives(IsEmpty),)),
        (" ", lambda: (gives(IsEmpty),)),
        ("   ", lambda: (gives(IsEmpty),)),
        ("\t\n", lambda: (gives(IsEmpty),)),
        ("\u00a0\u3000", lambda: (gives(IsEmpty),)),
        ("a", lambda: (gives(TooShort, minimum=2, actual=1),)),
        ("😀", lambda: (gives(TooShort, minimum=2, actual=1),)),
        ("abcdef", lambda: (gives(TooLong, maximum=5, actual=6),)),
        ("a\x00b", lambda: (gives(ForbiddenCharacter, position=1),)),
        ("ab\n", lambda: (gives(ForbiddenCharacter, position=2),)),
        ("\tab", lambda: (gives(ForbiddenCharacter, position=0),)),
        ("ab\x7f", lambda: (gives(ForbiddenCharacter, position=2),)),
        ("ab\x85", lambda: (gives(ForbiddenCharacter, position=2),)),
        ("a\ud800b", lambda: (gives(ForbiddenCharacter, position=1),)),
        ("a\u2028b", lambda: (gives(ForbiddenCharacter, position=1),)),
        ("a\u2029b", lambda: (gives(ForbiddenCharacter, position=1),)),
        ("a\x00\x01", lambda: (gives(ForbiddenCharacter, position=1),)),
        (
            "\x00",
            lambda: (
                gives(ForbiddenCharacter, 0),
                gives(TooShort, minimum=2, actual=1),
            ),
        ),
        (
            "ab\ncdef",
            lambda: (gives(ForbiddenCharacter, 2), gives(TooLong, maximum=5, actual=7)),
        ),
    ],
    ids=[
        "Missing.MISSING-errors0",
        "None-errors1",
        "12-errors2",
        "True-errors3",
        "abc-errors4",
        "value5-errors5",
        "abc-errors6",
        "one-errors7",
        "-errors8",
        " -errors9",
        "   -errors10",
        "\t\n-errors11",
        "\xa0\u3000-errors12",
        "a-errors13",
        "\U0001f600-errors14",
        "abcdef-errors15",
        "a\x00b-errors16",
        "ab\n-errors17",
        "\tab-errors18",
        "ab\x7f-errors19",
        "ab\x85-errors20",
        "a\ud800b-errors21",
        "a\u2028b-errors22",
        "a\u2029b-errors23",
        "a\x00\x01-errors24",
        "\x00-errors25",
        "ab\ncdef-errors26",
    ],
)
def test_other_values_are_refused_with_their_reasons(
    value: object, errors: tuple[object, ...]
) -> None:
    errors = gives(errors)
    claim = gives(eq, gives(name_field().validate, value), gives(Rejected, errors))
    assert claim


def test_the_shortest_length_is_one_unless_said_otherwise() -> None:
    claim = gives(
        eq, gives(gives(TextField, max_length=1).validate, "a"), gives(Accepted, "a")
    )
    assert claim


def test_an_error_never_shows_the_value() -> None:
    claim = gives(repr, gives(name_field().validate, "secret\x00"))
    assert "secret" not in claim


ANSWERS = [
    lambda: gives(IsMissing),
    lambda: gives(IsNull),
    lambda: gives(WrongType),
    lambda: gives(IsEmpty),
    lambda: gives(ForbiddenCharacter, position=0),
    lambda: gives(TooShort, minimum=2, actual=1),
    lambda: gives(TooLong, maximum=5, actual=6),
    lambda: gives(Accepted, "ab"),
    lambda: gives(Rejected, (gives(IsNull),)),
]


@pytest.mark.parametrize("answer", ANSWERS, ids=lambda one: type(gives(one)).__name__)
def test_an_answer_cannot_be_changed(answer: object) -> None:
    answer = gives(answer)
    assert_fixed(answer)


def test_a_definition_cannot_be_changed() -> None:
    assert_fixed(name_field())


WHOLE = "must be a whole number"


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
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
    refused = refuses(DefinitionError, TextField, **rules)
    assert refused.setting == setting
    assert str(refused) == f"{setting}: {rule}"


def test_the_longest_length_is_not_guessed() -> None:
    refuses(TypeError, TextField)


def test_settings_are_always_named() -> None:
    refuses(TypeError, TextField, 5)


def test_the_shortest_and_longest_may_be_the_same() -> None:
    exact = gives(TextField, min_length=2, max_length=2)
    claim = gives(eq, gives(exact.validate, "ab"), gives(Accepted, "ab"))
    assert claim


def test_equal_definitions_are_equal() -> None:
    claim = gives(eq, gives(TextField, min_length=2, max_length=5), name_field())
    assert claim
    claim_2 = gives(ne, gives(TextField, min_length=2, max_length=6), name_field())
    assert claim_2
