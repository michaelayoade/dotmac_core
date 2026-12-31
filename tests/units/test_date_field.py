from datetime import UTC, date, datetime
from operator import eq, ne

import pytest
from fixed import assert_fixed, gives, refuses

from dotmac_core.date_field import DateField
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
    return gives(DateField, minimum=FIRST, maximum=LAST)


@pytest.mark.parametrize("value", [FIRST, date(2026, 6, 30), LAST])
def test_a_value_within_the_limits_is_accepted_unchanged(value: date) -> None:
    outcome = gives(field().validate, value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, lambda: gives(IsMissing)),
        (None, lambda: gives(IsNull)),
        ("2026-06-30", lambda: gives(WrongType)),
        (20260630, lambda: gives(WrongType)),
        (datetime(2026, 6, 30, tzinfo=UTC), lambda: gives(WrongType)),
        (date(2025, 12, 31), lambda: gives(TooSmall, minimum=FIRST)),
        (date(2027, 1, 1), lambda: gives(TooLarge, maximum=LAST)),
    ],
    ids=lambda one: str(gives(one) if callable(one) else one),
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    error = gives(error)
    claim = gives(eq, gives(field().validate, value), gives(Rejected, (error,)))
    assert claim


@pytest.mark.parametrize("value", [date.min, date.max])
def test_without_limits_every_value_is_accepted(value: date) -> None:
    claim = gives(eq, gives(gives(DateField).validate, value), gives(Accepted, value))
    assert claim


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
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
    refused = refuses(DefinitionError, DateField, **rules)
    assert refused.setting == setting
    assert str(refused) == f"{setting}: {rule}"


def test_the_first_and_last_may_be_the_same() -> None:
    exact = gives(DateField, minimum=FIRST, maximum=FIRST)
    claim = gives(eq, gives(exact.validate, FIRST), gives(Accepted, FIRST))
    assert claim


def test_settings_are_always_named() -> None:
    day = date(2026, 1, 1)
    refuses(TypeError, DateField, day)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    claim = gives(eq, gives(DateField, minimum=FIRST, maximum=LAST), field())
    assert claim
    claim_2 = gives(ne, gives(DateField, minimum=FIRST), field())
    assert claim_2
