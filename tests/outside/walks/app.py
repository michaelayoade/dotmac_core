"""Shows what outside_walks can do, and stops if anything isn't as it should be."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import final, override

from common import GIVEN, KEY, STARTED, WALK, NotAsExpected, expect
from dotmac_core.conformance import problems
from dotmac_core.datetime_field import NotUtc
from dotmac_core.decimal_field import NotFinite, TooManyPlaces, TooManyWholeDigits
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
    absence,
)
from dotmac_core.kinds import BUILT_IN, KindWithSettings, Kinds, UnknownKind, WrongSetting
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Refused,
    Schema,
    UnknownField,
    schema_of,
)
from dotmac_core.text_field import (
    ForbiddenCharacter,
    IsEmpty,
    TextField,
    TooLong,
    TooShort,
)
from dotmac_core.values import Value
from outside_walks import Surface, Walk
from outside_walks.duration import (
    DurationField,
    DurationSettings,
    LastsTooLong,
    duration_from,
)
from outside_walks.photos import Photos
from outside_walks.weather import Weather
from wrong import show_wrong_kinds, show_wrong_shapes


def show_records() -> None:
    answer = record_from(Walk, GIVEN)
    expect(answer, Accepted(WALK))
    if not isinstance(answer, Accepted):
        raise NotAsExpected("the walk was rejected")
    expect(values_of(answer.value), values_of(WALK))
    expect(WALK.surface, Surface.GRASS)
    expect(WALK.kilometres, Decimal("4.5"))


def refused_walk(changes: dict[str, object], name: str, fault: object) -> None:
    """Change some of a good walk, and expect exactly one fault in one field."""
    answer = record_from(Walk, {**GIVEN, **changes})
    expect(answer, Rejected((Refused(name, (fault,)),)))


def show_field_faults() -> None:
    without_title = {name: value for name, value in GIVEN.items() if name != "title"}
    expect(
        record_from(Walk, without_title),
        Rejected((Refused("title", (IsMissing(),)),)),
    )
    print("fault IsMissing")

    one_field: list[tuple[str, str, object, object]] = [
        ("IsNull", "title", None, IsNull()),
        ("WrongType", "steps", "3", WrongType()),
        ("TooSmall", "steps", 0, TooSmall(1)),
        ("TooLarge", "steps", 100_001, TooLarge(100_000)),
        ("IsEmpty", "remark", "  ", IsEmpty()),
        ("ForbiddenCharacter", "title", "ab\ncd", ForbiddenCharacter(2)),
        ("TooShort", "title", "a", TooShort(minimum=2, actual=1)),
        ("TooLong", "title", "a" * 41, TooLong(maximum=40, actual=41)),
        ("NotFinite", "kilometres", Decimal("NaN"), NotFinite()),
        (
            "TooManyWholeDigits",
            "kilometres",
            Decimal("1234"),
            TooManyWholeDigits(maximum=3, actual=4),
        ),
        (
            "TooManyPlaces",
            "kilometres",
            Decimal("4.55"),
            TooManyPlaces(maximum=1, actual=2),
        ),
        ("NotUtc", "started", datetime(2026, 5, 3, 7, 30), NotUtc()),
    ]
    for label, name, value, fault in one_field:
        refused_walk({name: value}, name, fault)
        print(f"fault {label}")


def show_schema_faults() -> None:
    expect(
        record_from(Walk, {**GIVEN, "steps": None, "day": None}),
        Rejected((Refused("steps", (IsNull(),)), Refused("day", (IsNull(),)))),
    )
    print("fault Refused")
    expect(
        record_from(Walk, {**GIVEN, "shoes": "boots"}),
        Rejected((UnknownField("shoes"),)),
    )
    print("fault UnknownField")


def show_kind_faults() -> None:
    kinds = Kinds(BUILT_IN)
    expect(kinds.build("colour", {}), Rejected((UnknownKind("colour"),)))
    print("fault UnknownKind")

    answer = kinds.build("integer", {"minimum": 5, "maximum": 1})
    if not isinstance(answer, Rejected):
        raise NotAsExpected("limits the wrong way round were accepted")
    # The wording of `rule` may change, so only the setting is compared.
    expect(
        [one.setting for one in answer.errors if isinstance(one, WrongSetting)],
        ["maximum"],
    )
    expect(len(answer.errors), 1)
    print("fault WrongSetting")


def show_errors() -> None:
    try:
        Walk(
            title="",
            steps=6200,
            kilometres=Decimal("4.5"),
            day=date(2026, 5, 3),
            started=STARTED,
            key=KEY,
            surface=Surface.PATH,
            remark=None,
        )
    except RecordError as error:
        expect(error.errors, (Refused("title", (IsEmpty(),)),))
        print("fault RecordError")
    else:
        raise NotAsExpected("an empty title was accepted")

    try:
        TextField(max_length=0)
    except DefinitionError as error:
        expect(error.setting, "max_length")
        print("fault DefinitionError")
    else:
        raise NotAsExpected("a text of no length was accepted")


def show_refusals() -> None:
    show_field_faults()
    show_schema_faults()
    show_kind_faults()
    show_errors()


def show_defaults() -> None:
    given = {name: value for name, value in GIVEN.items() if name != "dog_came"}
    answer = record_from(Walk, {**given, "remark": None})
    if not isinstance(answer, Accepted):
        raise NotAsExpected("the walk was rejected")
    walk = answer.value
    expect(walk.dog_came, False)
    expect(walk.remark, None)
    by_name = {one.name: one for one in values_of(walk).items}
    expect(by_name["dog_came"], Value("dog_came", False, given=False))
    expect(by_name["remark"], Value("remark", None, given=True))


class Rest(Record):
    pause: Declared[timedelta] = field(DurationField(longest=timedelta(hours=1)))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ForgetfulDurationField(FieldType[timedelta, Absence]):
    """Broken on purpose: it accepts every length of time, however long."""

    @property
    @override
    def value_type(self) -> type[timedelta]:
        return timedelta

    @override
    def validate(self, value: object) -> Accepted[timedelta] | Rejected[Absence]:
        return Accepted(value) if type(value) is timedelta else absence(value)


def show_own_kind() -> None:
    answer = record_from(Rest, {"pause": timedelta(minutes=10)})
    expect(answer, Accepted(Rest(pause=timedelta(minutes=10))))
    expect(
        record_from(Rest, {"pause": timedelta(hours=2)}),
        Rejected((Refused("pause", (LastsTooLong(timedelta(hours=1)),)),)),
    )
    good = (timedelta(0), timedelta(hours=1))
    wrong = (timedelta(hours=2), timedelta(seconds=-1))
    kind = DurationField(longest=timedelta(hours=1))
    expect(problems(kind, good=good, wrong=wrong), ())

    # The wording of a problem isn't promised: expect one line for the one wrong value.
    found = problems(ForgetfulDurationField(), good=good, wrong=wrong[:1])
    expect(len(found), 1)
    print(f"problem found: {found[0]}")


def show_stored_built_in() -> None:
    """A built-in kind, chosen and set by an application's administrator."""
    stored: dict[str, object] = {
        "kind": "integer",
        "settings": {"minimum": 0, "maximum": 12},
        "null": False,
    }
    built = Kinds(BUILT_IN).build(stored["kind"], stored["settings"], null=stored["null"])
    if not isinstance(built, Accepted):
        raise NotAsExpected("the stored field could not be built")
    own = Schema("Own", (Member("stiles", built.value),))
    full = schema_of(Walk).extended("own", own)

    answer = record_from(Walk, {**GIVEN, "own.stiles": 4}, full)
    if not isinstance(answer, Accepted):
        raise NotAsExpected("the walk was rejected")
    stiles: int | None = values_of(answer.value).read("own.stiles", int)
    expect(stiles, 4)
    expect(
        record_from(Walk, {**GIVEN, "own.stiles": 13}, full),
        Rejected((Refused("own.stiles", (TooLarge(12),)),)),
    )


def show_from_data() -> None:
    show_stored_built_in()

    kinds = Kinds(
        (*BUILT_IN, KindWithSettings("walks.duration", DurationSettings, duration_from))
    )
    # What an application would have stored.
    stored: dict[str, object] = {
        "kind": "walks.duration",
        "settings": {"longest_minutes": 30},
        "null": False,
    }
    built = kinds.build(stored["kind"], stored["settings"], null=stored["null"])
    if not isinstance(built, Accepted):
        raise NotAsExpected("the stored field could not be built")
    own = Schema("Own", (Member("rested", built.value),))
    full = schema_of(Walk).extended("own", own)

    answer = record_from(Walk, {**GIVEN, "own.rested": timedelta(minutes=20)}, full)
    if not isinstance(answer, Accepted):
        raise NotAsExpected("the walk was rejected")
    rested = values_of(answer.value).read_by("own.rested", DurationField())
    expect(rested, timedelta(minutes=20))
    expect(
        record_from(Walk, {**GIVEN, "own.rested": timedelta(hours=1)}, full),
        Rejected((Refused("own.rested", (LastsTooLong(timedelta(minutes=30)),)),)),
    )


def show_strangers() -> None:
    walk = schema_of(Walk)
    weather = schema_of(Weather)
    photos = schema_of(Photos)
    given: dict[str, object] = {
        **GIVEN,
        "weather.note": "Light rain",
        "weather.degrees": 11,
        "photos.taken": 3,
        "photos.note": "Two are blurred",
    }
    first = record_from(
        Walk, given, walk.extended("weather", weather).extended("photos", photos)
    )
    second = record_from(
        Walk, given, walk.extended("photos", photos).extended("weather", weather)
    )
    if not isinstance(first, Accepted) or not isinstance(second, Accepted):
        raise NotAsExpected("the walk was rejected")
    expect(first.value, second.value)
    for record in (first.value, second.value):
        sky: Weather = part_of(record, "weather", Weather)
        pictures: Photos = part_of(record, "photos", Photos)
        expect(sky, Weather(note="Light rain", degrees=11))
        expect(pictures, Photos(taken=3, note="Two are blurred"))


def main() -> None:
    for row, show in (
        ("records", show_records),
        ("refusals", show_refusals),
        ("defaults", show_defaults),
        ("own-kind", show_own_kind),
        ("strangers", show_strangers),
        ("from-data", show_from_data),
        ("wrong-shapes", show_wrong_shapes),
        ("wrong-kinds", show_wrong_kinds),
    ):
        show()
        print(f"shown {row}")


if __name__ == "__main__":
    main()
