from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from fixed import assert_fixed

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
    return DateTimeField(minimum=FIRST, maximum=LAST)


@pytest.mark.parametrize(
    "value", [FIRST, datetime(2026, 6, 30, 12, 5, 7, 9, tzinfo=UTC), LAST]
)
def test_a_value_within_the_limits_is_accepted_unchanged(value: datetime) -> None:
    outcome = field().validate(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (MISSING, IsMissing()),
        (None, IsNull()),
        ("2026-06-30T00:00:00Z", WrongType()),
        (date(2026, 6, 30), WrongType()),
        (datetime(2026, 6, 30), NotUtc()),
        (datetime(2026, 6, 30, tzinfo=LAGOS), NotUtc()),
        (datetime(2026, 6, 30, tzinfo=ZoneInfo("UTC")), NotUtc()),
        (FIRST - timedelta(microseconds=1), TooSmall(minimum=FIRST)),
        (LAST + timedelta(microseconds=1), TooLarge(maximum=LAST)),
    ],
    ids=str,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    assert field().validate(value) == Rejected((error,))


@pytest.mark.parametrize(
    "value", [datetime.min.replace(tzinfo=UTC), datetime.max.replace(tzinfo=UTC)]
)
def test_without_limits_every_value_is_accepted(value: datetime) -> None:
    assert DateTimeField().validate(value) == Accepted(value)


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
    with pytest.raises(DefinitionError) as refused:
        DateTimeField(**rules)
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


def test_the_first_and_last_may_be_the_same() -> None:
    exact = DateTimeField(minimum=FIRST, maximum=FIRST)
    assert exact.validate(FIRST) == Accepted(FIRST)


def test_settings_are_always_named() -> None:
    moment = datetime(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(TypeError):
        DateTimeField(moment)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(field())
    assert DateTimeField(minimum=FIRST, maximum=LAST) == field()
    assert DateTimeField(minimum=FIRST) != field()


def test_the_answer_cannot_be_changed() -> None:
    assert_fixed(NotUtc())


class Later(datetime):
    """An honest subclass, which is not exactly a ``datetime``."""


@pytest.mark.parametrize("setting", ["minimum", "maximum"])
def test_a_limit_is_exactly_a_datetime(setting: str) -> None:
    later = Later(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(DefinitionError) as wrong:
        DateTimeField(**{setting: later})
    assert str(wrong.value) == f"{setting}: must be a datetime in UTC"
