"""Every small datetime field: limits in UTC, and moments in and out of it."""

from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
from functools import partial
from itertools import product
from operator import ne
from typing import Any, final, override

from apart import NOTHINGS, apart, gives, namesake, said, several, twice
from fixed import again, read, told_apart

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
            if gives(ne, answer, "DefinitionError: maximum: is below minimum"):
                wrong.append((low, high, answer))
            continue
        if gives(ne, answer, "made"):
            wrong.append((low, high, answer))
            continue
        one = gives(DateTimeField, **limits)
        if apart(one) != (DateTimeField, apart(low), apart(high)):
            wrong.append((low, high, "what was made"))
        if read(one, "value_type") is not datetime:
            wrong.append((low, high, read(one, "value_type")))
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
    told_apart(
        *gives(
            twice,
            partial(DateTimeField, minimum=at(1), maximum=at(2)),
            partial(DateTimeField, minimum=None, maximum=at(2)),
            partial(DateTimeField, minimum=at(1), maximum=None),
            partial(DateTimeField, minimum=at(2), maximum=at(2)),
            partial(DateTimeField, minimum=at(1), maximum=at(1)),
        )
    )
    told_apart(*gives(twice, NotUtc, IsNull))
    again(
        "DefinitionError: minimum: must be a datetime in UTC",
        partial(DateTimeField, minimum=at(1, None)),
        partial(DateTimeField, minimum=at(1)),
    )


GOOD_LIMITS: dict[str, Any] = {"minimum": at(1)}


@final
class Named(tzinfo):
    """Another author's time zone that says all that UTC says."""

    @override
    def utcoffset(self, _when: datetime | None) -> timedelta:
        return timedelta(0)

    @override
    def tzname(self, _when: datetime | None) -> str:
        return "UTC"

    @override
    def dst(self, _when: datetime | None) -> None:
        return None


Named.__name__ = "timezone"


def test_a_limit_of_nothing_or_of_another_class_is_said_and_refused() -> None:
    for setting in ("minimum", "maximum"):
        words = f"DefinitionError: {setting}: must be a datetime in UTC"
        for bad in (
            *NOTHINGS,
            namesake(datetime)(2026, 1, 1, tzinfo=UTC),
            at(1, Named()),
        ):
            again(
                words,
                partial(DateTimeField, **(GOOD_LIMITS | {setting: bad})),
                partial(DateTimeField, **GOOD_LIMITS),
            )


def test_a_value_of_another_class_is_refused() -> None:
    one = gives(DateTimeField)
    for bad in (*NOTHINGS, namesake(datetime)(2026, 1, 1, tzinfo=UTC)):
        claim_1_8 = apart(gives(one.validate, bad))
        assert claim_1_8 == (Rejected, several((WrongType,)))
