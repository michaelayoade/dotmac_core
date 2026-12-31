"""What happens when the data, or somebody else's kind of field, is wrong."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from common import GIVEN, WALK, NotAsExpected, expect
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    FieldType,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.kinds import KindWithSettings, Kinds, WrongSetting
from dotmac_core.record import record_from
from dotmac_core.schema import Record, Refused
from outside_walks import Walk
from outside_walks.duration import DurationField, DurationSettings


class Trimming(dict[str, object]):
    """Like some web forms: `[name]` answers a text without its outer spaces."""

    @override
    def __getitem__(self, name: str) -> object:
        value = super().__getitem__(name)
        return value.strip() if isinstance(value, str) else value


def show_wrong_shapes() -> None:
    number_as_key: dict[object, object] = {name: value for name, value in GIVEN.items()}
    number_as_key[1] = "a key that is no text"
    shapes: tuple[object, ...] = (
        ["title", "Morning loop"],
        "title=Morning loop",
        6200,
        None,
        number_as_key,
    )
    for shape in shapes:
        expect(record_from(Walk, shape), Rejected((WrongType(),)))

    form = Trimming({**GIVEN, "title": "  Morning loop  "})
    expect(record_from(Walk, form), Accepted(WALK))


def badly_written(validate: Callable[[object], object]) -> FieldType[str, Absence]:
    """A text kind from somebody whose code no type checker ever saw."""

    @dataclass(frozen=True, slots=True, kw_only=True)
    class BadField(FieldType[str, Absence]):
        @property
        @override
        def value_type(self) -> type[str]:
            return str

        @override
        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return absence(value)

    def instead(_: object, value: object) -> object:
        # Null and missing are answered properly: only real values go wrong.
        if value is None or value is MISSING:
            return absence(value)
        return validate(value)

    # Put in place this way, the wrong answers get past the type checkers.
    setattr(BadField, "validate", instead)
    return BadField()


def fail(_: object) -> object:
    raise ValueError("somebody else's mistake")


NULL = badly_written(lambda _: Accepted(None))
NUMBER = badly_written(lambda _: Accepted(5))
SILENT = badly_written(lambda _: None)
RAISING = badly_written(fail)


class GivesNull(Record):
    note: Declared[str] = field(NULL)


class GivesNumber(Record):
    note: Declared[str] = field(NUMBER)


class GivesNothing(Record):
    note: Declared[str] = field(SILENT)


class Raises(Record):
    note: Declared[str] = field(RAISING)


def make_fails(settings: DurationSettings) -> DurationField:
    raise ValueError("somebody else's mistake")


def show_wrong_kinds() -> None:
    wrong_type = Rejected((Refused("note", (WrongType(),)),))
    for record in (GivesNull, GivesNumber, GivesNothing, Raises):
        expect(record_from(record, {"note": "a text"}), wrong_type)

    kinds = Kinds((KindWithSettings("walks.failing", DurationSettings, make_fails),))
    built = kinds.build("walks.failing", {"longest_minutes": 1})
    if not isinstance(built, Rejected):
        raise NotAsExpected(f"expected a refusal, got {built!r}")
    # The wording of `rule` may change, so only the setting is compared.
    expect(
        [one.setting for one in built.errors if isinstance(one, WrongSetting)],
        ["settings"],
    )
    expect(len(built.errors), 1)
