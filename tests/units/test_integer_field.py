from enum import IntEnum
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
    TooLarge,
    TooSmall,
    WrongType,
)
from dotmac_core.integer_field import IntegerField

LOWEST = -9223372036854775808
HIGHEST = 9223372036854775807


class Choice(IntEnum):
    ONE = 1


def field() -> IntegerField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return gives(IntegerField, minimum=-2, maximum=5)


@pytest.mark.parametrize("value", [-2, -1, 0, 1, 5])
def test_a_number_within_the_limits_is_accepted_unchanged(value: int) -> None:
    outcome = gives(field().validate, value)
    claim = gives(eq, outcome, gives(Accepted, value))
    assert claim
    assert isinstance(outcome, Accepted)
    assert type(outcome.value) is int


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, lambda: gives(IsMissing)),
        (None, lambda: gives(IsNull)),
        (True, lambda: gives(WrongType)),
        (False, lambda: gives(WrongType)),
        (2.0, lambda: gives(WrongType)),
        ("2", lambda: gives(WrongType)),
        ("", lambda: gives(WrongType)),
        (Choice.ONE, lambda: gives(WrongType)),
        (-3, lambda: gives(TooSmall, minimum=-2)),
        (6, lambda: gives(TooLarge, maximum=5)),
        (-(10**5000), lambda: gives(TooSmall, minimum=-2)),
        (10**5000, lambda: gives(TooLarge, maximum=5)),
    ],
    ids=[
        "Missing-IsMissing",
        "NoneType-IsNull",
        "bool-WrongType0",
        "bool-WrongType1",
        "float-WrongType",
        "str-WrongType0",
        "str-WrongType1",
        "Choice-WrongType",
        "int-TooSmall0",
        "int-TooLarge0",
        "int-TooSmall1",
        "int-TooLarge1",
    ],
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    error = gives(error)
    claim = gives(eq, gives(field().validate, value), gives(Rejected, (error,)))
    assert claim


def test_without_limits_a_number_has_64_bits() -> None:
    whole = gives(IntegerField)
    claim = gives(eq, gives(whole.validate, LOWEST), gives(Accepted, LOWEST))
    assert claim
    claim_2 = gives(eq, gives(whole.validate, HIGHEST), gives(Accepted, HIGHEST))
    assert claim_2
    claim_3 = gives(
        eq,
        gives(whole.validate, LOWEST - 1),
        gives(Rejected, (gives(TooSmall, minimum=LOWEST),)),
    )
    assert claim_3
    claim_4 = gives(
        eq,
        gives(whole.validate, HIGHEST + 1),
        gives(Rejected, (gives(TooLarge, maximum=HIGHEST),)),
    )
    assert claim_4


WHOLE = "must be a whole number"
BITS = "must fit in 64 bits"


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"minimum": True}, "minimum", WHOLE),
        ({"minimum": None}, "minimum", WHOLE),
        ({"maximum": 2.0}, "maximum", WHOLE),
        ({"maximum": "2"}, "maximum", WHOLE),
        ({"minimum": LOWEST - 1}, "minimum", BITS),
        ({"minimum": HIGHEST + 1}, "minimum", BITS),
        ({"maximum": HIGHEST + 1}, "maximum", BITS),
        ({"maximum": LOWEST - 1}, "maximum", BITS),
        ({"minimum": 3, "maximum": 2}, "maximum", "is below minimum"),
    ],
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    refused = refuses(DefinitionError, IntegerField, **rules)
    assert refused.setting == setting
    assert str(refused) == f"{setting}: {rule}"


def test_settings_are_always_named() -> None:
    refuses(TypeError, IntegerField, 1)


def test_the_lowest_and_highest_may_be_the_same() -> None:
    exact = gives(IntegerField, minimum=2, maximum=2)
    claim = gives(eq, gives(exact.validate, 2), gives(Accepted, 2))
    assert claim


@pytest.mark.parametrize(
    "answer",
    [lambda: gives(TooSmall, minimum=1), lambda: gives(TooLarge, maximum=1)],
    ids=["answer0", "answer1"],
)
def test_an_answer_cannot_be_changed(answer: object) -> None:
    answer = gives(answer)
    assert_fixed(answer)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    claim = gives(eq, gives(IntegerField, minimum=-2, maximum=5), field())
    assert claim
    claim_2 = gives(ne, gives(IntegerField, minimum=-2, maximum=6), field())
    assert claim_2
