from datetime import UTC, date, datetime, timedelta, timezone
from operator import eq, ne
from zoneinfo import ZoneInfo

import pytest
from fixed import assert_fixed, gives, refuses

from dotmac_core.datetime_field import DateTimeField, NotUtc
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

LAGOS = timezone(timedelta(hours=1))
FIRST = datetime(2026, 1, 1, tzinfo=UTC)
LAST = datetime(2026, 12, 31, tzinfo=UTC)


def field() -> DateTimeField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return gives(DateTimeField, minimum=FIRST, maximum=LAST)


@pytest.mark.parametrize(
    "value", [FIRST, datetime(2026, 6, 30, 12, 5, 7, 9, tzinfo=UTC), LAST]
)
def test_a_value_within_the_limits_is_accepted_unchanged(value: datetime) -> None:
    outcome = gives(field().validate, value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, lambda: gives(IsMissing)),
        (None, lambda: gives(IsNull)),
        ("2026-06-30T00:00:00Z", lambda: gives(WrongType)),
        (date(2026, 6, 30), lambda: gives(WrongType)),
        (datetime(2026, 6, 30), lambda: gives(NotUtc)),
        (datetime(2026, 6, 30, tzinfo=LAGOS), lambda: gives(NotUtc)),
        (datetime(2026, 6, 30, tzinfo=ZoneInfo("UTC")), lambda: gives(NotUtc)),
        (FIRST - timedelta(microseconds=1), lambda: gives(TooSmall, minimum=FIRST)),
        (LAST + timedelta(microseconds=1), lambda: gives(TooLarge, maximum=LAST)),
    ],
    ids=lambda one: str(gives(one) if callable(one) else one),
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    error = gives(error)
    claim = gives(eq, gives(field().validate, value), gives(Rejected, (error,)))
    assert claim


@pytest.mark.parametrize(
    "value", [datetime.min.replace(tzinfo=UTC), datetime.max.replace(tzinfo=UTC)]
)
def test_without_limits_every_value_is_accepted(value: datetime) -> None:
    claim = gives(
        eq, gives(gives(DateTimeField).validate, value), gives(Accepted, value)
    )
    assert claim


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"minimum": date(2026, 6, 30)}, "minimum", "must be a datetime in UTC"),
        ({"minimum": "2026"}, "minimum", "must be a datetime in UTC"),
        ({"minimum": datetime(2026, 6, 30)}, "minimum", "must be a datetime in UTC"),
        (
            {"minimum": datetime(2026, 6, 30, tzinfo=LAGOS)},
            "minimum",
            "must be a datetime in UTC",
        ),
        (
            {"minimum": datetime(2026, 6, 30, tzinfo=ZoneInfo("UTC"))},
            "minimum",
            "must be a datetime in UTC",
        ),
        ({"maximum": date(2026, 6, 30)}, "maximum", "must be a datetime in UTC"),
        ({"maximum": "2026"}, "maximum", "must be a datetime in UTC"),
        ({"maximum": datetime(2026, 6, 30)}, "maximum", "must be a datetime in UTC"),
        (
            {"maximum": datetime(2026, 6, 30, tzinfo=LAGOS)},
            "maximum",
            "must be a datetime in UTC",
        ),
        (
            {"maximum": datetime(2026, 6, 30, tzinfo=ZoneInfo("UTC"))},
            "maximum",
            "must be a datetime in UTC",
        ),
        ({"minimum": LAST, "maximum": FIRST}, "maximum", "is below minimum"),
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    refused = refuses(DefinitionError, DateTimeField, **rules)
    assert refused.setting == setting
    assert str(refused) == f"{setting}: {rule}"


def test_the_first_and_last_may_be_the_same() -> None:
    exact = gives(DateTimeField, minimum=FIRST, maximum=FIRST)
    claim = gives(eq, gives(exact.validate, FIRST), gives(Accepted, FIRST))
    assert claim


def test_settings_are_always_named() -> None:
    moment = datetime(2026, 1, 1, tzinfo=UTC)
    refuses(TypeError, DateTimeField, moment)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    claim = gives(eq, gives(DateTimeField, minimum=FIRST, maximum=LAST), field())
    assert claim
    claim_2 = gives(ne, gives(DateTimeField, minimum=FIRST), field())
    assert claim_2


def test_the_answer_cannot_be_changed() -> None:
    assert_fixed(gives(NotUtc))


class Later(datetime):
    """An honest subclass, which is not exactly a ``datetime``."""


@pytest.mark.parametrize("setting", ["minimum", "maximum"])
def test_a_limit_is_exactly_a_datetime(setting: str) -> None:
    later = Later(2026, 1, 1, tzinfo=UTC)
    wrong = refuses(DefinitionError, DateTimeField, **{setting: later})
    assert str(wrong) == f"{setting}: must be a datetime in UTC"
