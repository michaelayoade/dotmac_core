from enum import IntEnum

import pytest

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField, TooLarge, TooSmall
from tests.units.fixed import assert_fixed

LOWEST = -9223372036854775808
HIGHEST = 9223372036854775807


class Choice(IntEnum):
    ONE = 1


def field() -> IntegerField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return IntegerField(required=True, minimum=-2, maximum=5)


@pytest.mark.parametrize("value", [-2, -1, 0, 1, 5])
def test_a_number_within_the_limits_is_accepted_unchanged(value: int) -> None:
    outcome = field().validate(value)
    assert outcome == Accepted(value)
    assert isinstance(outcome, Accepted)
    assert type(outcome.value) is int


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, IsMissing()),
        (None, IsNull()),
        (True, WrongType()),
        (False, WrongType()),
        (2.0, WrongType()),
        ("2", WrongType()),
        ("", WrongType()),
        (Choice.ONE, WrongType()),
        (-3, TooSmall(minimum=-2)),
        (6, TooLarge(maximum=5)),
        (-(10**5000), TooSmall(minimum=-2)),
        (10**5000, TooLarge(maximum=5)),
    ],
    ids=lambda one: type(one).__name__,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    assert field().validate(value) == Rejected((error,))


def test_without_limits_a_number_has_64_bits() -> None:
    whole = IntegerField(required=True)
    assert whole.validate(LOWEST) == Accepted(LOWEST)
    assert whole.validate(HIGHEST) == Accepted(HIGHEST)
    assert whole.validate(LOWEST - 1) == Rejected((TooSmall(minimum=LOWEST),))
    assert whole.validate(HIGHEST + 1) == Rejected((TooLarge(maximum=HIGHEST),))


WHOLE = "must be a whole number"
BITS = "must fit in 64 bits"


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"required": False}, "required", "must be True"),
        ({"required": 1}, "required", "must be True"),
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
    with pytest.raises(DefinitionError) as refused:
        IntegerField(**{"required": True, **rules})
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


def test_required_is_always_said_and_settings_are_named() -> None:
    with pytest.raises(TypeError):
        IntegerField()
    with pytest.raises(TypeError):
        IntegerField(True)  # noqa: FBT003


def test_the_lowest_and_highest_may_be_the_same() -> None:
    exact = IntegerField(required=True, minimum=2, maximum=2)
    assert exact.validate(2) == Accepted(2)


@pytest.mark.parametrize("answer", [TooSmall(minimum=1), TooLarge(maximum=1)])
def test_an_answer_cannot_be_changed(answer: object) -> None:
    assert_fixed(answer)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    assert IntegerField(required=True, minimum=-2, maximum=5) == field()
    assert IntegerField(required=True, minimum=-2, maximum=6) != field()
