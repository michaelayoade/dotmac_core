"""Every small datetime field: limits in UTC, and moments in and out of it."""

from datetime import UTC, date, datetime, timedelta, timezone
from functools import partial
from itertools import product

from apart import alike, apart, refused_each_time, several
from fixed import gives, said

from dotmac_core.datetime_field import DateTimeField, NotUtc
from dotmac_core.fields import (
    MISSING,
    Accepted,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
)


def at(hour: int, zone: timezone | None = UTC) -> datetime:
    return datetime(2026, 1, 1, hour, tzinfo=zone)


LIMITS = (None, at(2), at(4), at(6))
MOMENTS = [at(hour) for hour in range(1, 8)]
#: No zone, another one, and one that says the same as UTC without being it.
ELSEWHERE = [
    at(hour, zone)
    for zone in (None, timezone(timedelta(hours=1)), timezone(timedelta(0), "x"))
    for hour in (1, 4, 7)
]


def test_every_pair_of_limits_and_every_moment() -> None:  # noqa: C901, PLR0912  # one world
    wrong = []
    for low, high in product(LIMITS, LIMITS):
        limits = {}
        if low is not None:
            limits["minimum"] = low
        if high is not None:
            limits["maximum"] = high
        answer = said(DateTimeField, **limits)
        if low is not None and high is not None and high < low:
            if answer != "DefinitionError: maximum: is below minimum":
                wrong.append((low, high, answer))
            continue
        if answer != "made":
            wrong.append((low, high, answer))
            continue
        one = gives(DateTimeField, **limits)
        if apart(one) != (DateTimeField, apart(low), apart(high)):
            wrong.append((low, high, "what was made"))
        if one.value_type is not datetime:
            wrong.append((low, high, one.value_type))
        for moment in MOMENTS:
            expected = (Accepted, apart(moment))
            if low is not None and moment < low:
                expected = (Rejected, several((TooSmall, apart(low))))
            elif high is not None and moment > high:
                expected = (Rejected, several((TooLarge, apart(high))))
            if apart(gives(one.validate, moment)) != expected:
                wrong.append((low, high, moment))
        for moment in ELSEWHERE:
            answer = gives(one.validate, moment)
            if apart(answer) != (Rejected, several((NotUtc,))):
                wrong.append((low, high, moment))
        for value, fault in (
            (MISSING, IsMissing),
            (None, IsNull),
            (date(2026, 1, 1), WrongType),
            ("2026-01-01", WrongType),
        ):
            if apart(gives(one.validate, value)) != (Rejected, several((fault,))):
                wrong.append((low, high, value))
    assert not wrong, wrong[:3]


def test_every_limit_that_is_no_moment_in_utc() -> None:
    bad_ones = [date(2026, 1, 1), at(1, None), at(1, timezone(timedelta(hours=1)))]
    bad_ones.append(at(1, timezone(timedelta(0), "x")))
    wrong = []
    for name, bad in product(("minimum", "maximum"), bad_ones):
        answer = said(DateTimeField, **{name: bad})
        if answer != f"DefinitionError: {name}: must be a datetime in UTC":
            wrong.append((name, bad, answer))
    assert not wrong, wrong


def test_limits_told_apart_and_refused_again() -> None:
    wrong = alike(
        partial(DateTimeField, minimum=at(1), maximum=at(2)),
        partial(DateTimeField, minimum=None, maximum=at(2)),
        partial(DateTimeField, minimum=at(1), maximum=None),
        partial(DateTimeField, minimum=at(2), maximum=at(2)),
        partial(DateTimeField, minimum=at(1), maximum=at(1)),
    )
    wrong += alike(NotUtc, IsNull)
    wrong += refused_each_time(
        "DefinitionError: minimum: must be a datetime in UTC",
        partial(DateTimeField, minimum=at(1, None)),
        partial(DateTimeField, minimum=at(1)),
    )
    assert not wrong, wrong
