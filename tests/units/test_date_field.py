from datetime import UTC, date, datetime

import pytest
from dotmac_core.date_field import DateField
from fixed import assert_fixed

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

FIRST = date(2026, 1, 1)
LAST = date(2026, 12, 31)


def field() -> DateField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return DateField(required=True, minimum=FIRST, maximum=LAST)


@pytest.mark.parametrize("value", [FIRST, date(2026, 6, 30), LAST])
def test_a_value_within_the_limits_is_accepted_unchanged(value: date) -> None:
    outcome = field().validate(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, IsMissing()),
        (None, IsNull()),
        ("2026-06-30", WrongType()),
        (20260630, WrongType()),
        (datetime(2026, 6, 30, tzinfo=UTC), WrongType()),
        (date(2025, 12, 31), TooSmall(minimum=FIRST)),
        (date(2027, 1, 1), TooLarge(maximum=LAST)),
    ],
    ids=str,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    assert field().validate(value) == Rejected((error,))


@pytest.mark.parametrize("value", [date.min, date.max])
def test_without_limits_every_value_is_accepted(value: date) -> None:
    assert DateField(required=True).validate(value) == Accepted(value)


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"required": False}, "required", "must be True"),
        ({"minimum": datetime(2026, 6, 30, tzinfo=UTC)}, "minimum", "must be a date"),
        ({"minimum": "2026-06-30"}, "minimum", "must be a date"),
        ({"maximum": datetime(2026, 6, 30, tzinfo=UTC)}, "maximum", "must be a date"),
        ({"maximum": "2026-06-30"}, "maximum", "must be a date"),
        ({"minimum": LAST, "maximum": FIRST}, "maximum", "is below minimum"),
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    with pytest.raises(DefinitionError) as refused:
        DateField(**{"required": True, **rules})
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


def test_the_first_and_last_may_be_the_same() -> None:
    exact = DateField(required=True, minimum=FIRST, maximum=FIRST)
    assert exact.validate(FIRST) == Accepted(FIRST)


def test_required_is_always_said_and_named() -> None:
    with pytest.raises(TypeError):
        DateField()
    with pytest.raises(TypeError):
        DateField(True)  # noqa: FBT003


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    assert DateField(required=True, minimum=FIRST, maximum=LAST) == field()
    assert DateField(required=True, minimum=FIRST) != field()
