"""The good walk and the check that every row uses."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from outside_walks import Surface, Walk


class NotAsExpected(Exception):
    """Something shown here did not behave as it should."""


def expect(actual: object, expected: object) -> None:
    if actual != expected:
        raise NotAsExpected(f"expected {expected!r}, got {actual!r}")


STARTED = datetime(2026, 5, 3, 7, 30, tzinfo=UTC)
KEY = UUID(int=1)

# A walk as it arrives from outside.
GIVEN: dict[str, object] = {
    "title": "Morning loop",
    "steps": 6200,
    "kilometres": Decimal("4.5"),
    "dog_came": True,
    "day": date(2026, 5, 3),
    "started": STARTED,
    "key": KEY,
    "surface": Surface.GRASS,
    "remark": "Muddy at the gate",
}

WALK = Walk(
    title="Morning loop",
    steps=6200,
    kilometres=Decimal("4.5"),
    dog_came=True,
    day=date(2026, 5, 3),
    started=STARTED,
    key=KEY,
    surface=Surface.GRASS,
    remark="Muddy at the gate",
)
