"""What the two files of crossed access promises share (K11a, K11b)."""

from datetime import UTC, datetime, timedelta, timezone
from typing import Final
from zoneinfo import ZoneInfo


class Moment(datetime):
    """A moment of another class."""


def not_utc(at: datetime) -> dict[str, datetime]:
    """Give the same instant as things that aren't a ``datetime`` in UTC."""
    zones = {
        "a zone of offset zero": timezone(timedelta(0), "Z"),
        "UTC by its name in a database": ZoneInfo("UTC"),
        "a place at offset zero": ZoneInfo("Africa/Abidjan"),
        "another offset": timezone(timedelta(hours=1)),
    }
    made = {name: at.astimezone(zone) for name, zone in zones.items()}
    made["no zone"] = at.replace(tzinfo=None)
    made["a subclass"] = Moment.fromisoformat(at.isoformat())
    return made


#: One microsecond, and moments that have some, so that no cut of them can hide.
TICK: Final = timedelta(microseconds=1)
START: Final = datetime(2026, 3, 1, 12, 0, 0, 5, tzinfo=UTC)
END: Final = datetime(2026, 3, 1, 13, 0, 0, 700_000, tzinfo=UTC)
FIRST: Final = datetime.min.replace(tzinfo=UTC)
LAST: Final = datetime.max.replace(tzinfo=UTC)
#: What a time stamp of zero says: long past, and no special year.
EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
