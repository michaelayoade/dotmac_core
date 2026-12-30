"""Two values are the same if class, value and form are."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest

from dotmac_core.same import is_same


@dataclass(frozen=True)
class Quiet:
    """Doesn't show what it holds."""

    held: object = field(repr=False)


#: Equal, and in another order inside.
ONE_WAY, OTHER_WAY = frozenset([0, 8]), frozenset([8, 0])

#: More digits than Python is willing to show.
LONG = 5000

NOON = datetime(2026, 1, 1, 12, tzinfo=UTC)
LATER = timezone(timedelta(hours=1))


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (Decimal("1.0"), Decimal("1.00")),
        (0.0, -0.0),
        (0j, -0j),
        (1, True),
        (NOON, NOON.astimezone(LATER)),
        (time(1), time(1, fold=1)),
        (timezone(timedelta(hours=1), "WAT"), LATER),
        ("a", "b"),
        (Quiet(1), Quiet(held=True)),
    ],
    ids=repr,
)
def test_what_is_equal_may_be_something_else(one: object, other: object) -> None:
    assert not is_same(one, other)
    assert not is_same((one,), (other,))
    assert not is_same(frozenset({one}), frozenset({other}))


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (Decimal("1.0"), Decimal("1.0")),
        (NOON, datetime(2026, 1, 1, 12, tzinfo=UTC)),
        (("a", (1,)), ("a", (int("1"),))),
        (float("nan"),) * 2,
        (10**LONG, 10**LONG),
        (ONE_WAY, OTHER_WAY),
        ((ONE_WAY,), (OTHER_WAY,)),
        (Quiet(ONE_WAY), Quiet(OTHER_WAY)),
    ],
    ids=lambda one: type(one).__name__,
)
def test_what_is_made_again_is_the_same(one: object, other: object) -> None:
    assert is_same(one, other)


def test_the_order_in_a_set_is_no_difference() -> None:
    assert repr(ONE_WAY) != repr(OTHER_WAY)
    assert ONE_WAY == OTHER_WAY


@pytest.mark.parametrize("text", ["sNaN", "NaN", "-0", "1.50"])
def test_a_decimal_is_the_same_by_what_it_shows(text: str) -> None:
    """``sNaN`` can't be compared by Python at all."""
    assert is_same(Decimal(text), Decimal(text))
    assert not is_same(Decimal(text), Decimal(1))
    assert not is_same(Decimal(1), Decimal(text))
