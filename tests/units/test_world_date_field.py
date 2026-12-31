"""Every small date field: no limit, one, both, and values around them."""

from datetime import UTC, date, datetime
from functools import partial
from itertools import product

from apart import alike, apart, refused_each_time, several
from fixed import gives, said

from dotmac_core.date_field import DateField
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

DAYS = [date(1, 1, 1), *(date(2026, 1, day) for day in range(1, 8)), date(9999, 12, 31)]
LIMITS = (None, date(2026, 1, 2), date(2026, 1, 4), date(2026, 1, 6))


def test_every_pair_of_limits_and_every_day() -> None:  # noqa: C901, PLR0912  # one world
    wrong = []
    for low, high in product(LIMITS, LIMITS):
        limits = {}
        if low is not None:
            limits["minimum"] = low
        if high is not None:
            limits["maximum"] = high
        answer = said(DateField, **limits)
        if low is not None and high is not None and high < low:
            if answer != "DefinitionError: maximum: is below minimum":
                wrong.append((low, high, answer))
            continue
        if answer != "made":
            wrong.append((low, high, answer))
            continue
        one = gives(DateField, **limits)
        if apart(one) != (DateField, apart(low), apart(high)):
            wrong.append((low, high, "what was made"))
        if one.value_type is not date:
            wrong.append((low, high, one.value_type))
        for day in DAYS:
            expected = (Accepted, apart(day))
            if low is not None and day < low:
                expected = (Rejected, several((TooSmall, apart(low))))
            elif high is not None and day > high:
                expected = (Rejected, several((TooLarge, apart(high))))
            if apart(gives(one.validate, day)) != expected:
                wrong.append((low, high, day))
        for value, fault in (
            (MISSING, IsMissing),
            (None, IsNull),
            (datetime(2026, 1, 3, tzinfo=UTC), WrongType),
            ("2026-01-03", WrongType),
        ):
            if apart(gives(one.validate, value)) != (Rejected, several((fault,))):
                wrong.append((low, high, value))
    assert not wrong, wrong[:3]


def test_every_limit_that_is_no_day() -> None:
    wrong = []
    for name, bad in product(
        ("minimum", "maximum"), (datetime(2026, 1, 1, tzinfo=UTC), "2026-01-01", 1)
    ):
        answer = said(DateField, **{name: bad})
        if answer != f"DefinitionError: {name}: must be a date":
            wrong.append((name, bad, answer))
    assert not wrong, wrong


def test_limits_told_apart_and_refused_again() -> None:
    first, second = date(2026, 1, 1), date(2026, 1, 2)
    wrong = alike(
        partial(DateField, minimum=first, maximum=second),
        partial(DateField, minimum=None, maximum=second),
        partial(DateField, minimum=first, maximum=None),
        partial(DateField, minimum=second, maximum=second),
        partial(DateField, minimum=first, maximum=first),
    )
    wrong += refused_each_time(
        "DefinitionError: maximum: is below minimum",
        partial(DateField, minimum=second, maximum=first),
        partial(DateField, minimum=first, maximum=second),
    )
    assert not wrong, wrong
