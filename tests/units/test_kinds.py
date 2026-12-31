"""The kinds that data may choose in one application."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from configparser import ConfigParser
from copy import copy, deepcopy
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from functools import cache, partial
from operator import eq, mul
from pathlib import Path
from types import MappingProxyType
from typing import cast, override
from weakref import WeakKeyDictionary

import pytest
from fixed import anew, assert_fixed, gives, read, refuses, said
from outside import Point, PointField

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField, TooManyPlaces, TooManyWholeDigits
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.integer_field import HIGHEST, LOWEST, IntegerField
from dotmac_core.kinds import (
    BUILT_IN,
    Kind,
    Kinds,
    KindWithSettings,
    ReadyKind,
    UnknownKind,
    WrongSetting,
)
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record, Refused, Schema, UnknownField
from dotmac_core.text_field import TextFault, TextField
from dotmac_core.uuid_field import UuidField


class Text(str):
    """Text that may answer in its own way."""

    __slots__ = ()


class State(Enum):
    OPEN = "open"


@cache
def point_settings() -> type[Record]:
    class PointSettings(Record):
        highest: Declared[int] = field(gives(IntegerField, minimum=0), default=9)

    return PointSettings


def make_point(settings: Record) -> PointField:
    return PointField(highest=settings.highest)


def point() -> KindWithSettings:
    return gives(KindWithSettings, "map.point", gives(point_settings), make_point)


@cache
def home() -> ReadyKind:
    return gives(ReadyKind, "map.home", PointField(highest=1))


@cache
def choice() -> ReadyKind:
    return gives(ReadyKind, "sample.state", gives(ChoiceField, choices=State))


DAY = date(2026, 1, 1)
MOMENT = datetime(2026, 1, 1, tzinfo=UTC)
ONE = Decimal("1.5")


@pytest.mark.parametrize(
    ("code", "settings", "made"),
    [
        ("text", {"max_length": 5}, lambda: gives(TextField, max_length=5)),
        (
            "text",
            {"max_length": 5, "min_length": 2},
            lambda: gives(TextField, max_length=5, min_length=2),
        ),
        ("integer", {}, lambda: gives(IntegerField)),
        (
            "integer",
            {"minimum": LOWEST, "maximum": HIGHEST},
            lambda: gives(IntegerField),
        ),
        (
            "integer",
            {"minimum": 1, "maximum": 2},
            lambda: gives(IntegerField, minimum=1, maximum=2),
        ),
        (
            "decimal",
            {"max_digits": 5, "decimal_places": 2},
            lambda: gives(DecimalField, max_digits=5, decimal_places=2),
        ),
        (
            "decimal",
            {"max_digits": 5, "decimal_places": 0, "minimum": Decimal(1)},
            lambda: gives(
                DecimalField, max_digits=5, decimal_places=0, minimum=Decimal(1)
            ),
        ),
        (
            "decimal",
            {"max_digits": 5, "decimal_places": 1, "minimum": ONE, "maximum": ONE},
            lambda: gives(
                DecimalField, max_digits=5, decimal_places=1, minimum=ONE, maximum=ONE
            ),
        ),
        ("boolean", {}, lambda: gives(BooleanField)),
        ("uuid", {}, lambda: gives(UuidField)),
        ("date", {}, lambda: gives(DateField)),
        (
            "date",
            {"minimum": DAY, "maximum": DAY},
            lambda: gives(DateField, minimum=DAY, maximum=DAY),
        ),
        (
            "datetime",
            {"minimum": MOMENT, "maximum": MOMENT},
            lambda: gives(DateTimeField, minimum=MOMENT, maximum=MOMENT),
        ),
        ("map.home", {}, PointField(highest=1)),
        ("map.point", {}, PointField()),
        ("map.point", {"highest": 3}, PointField(highest=3)),
        ("sample.state", {}, lambda: gives(ChoiceField, choices=State)),
    ],
)
def test_f10_data_chooses_a_kind_by_its_code(
    code: str, settings: dict[str, object], made: object
) -> None:
    made = gives(made) if callable(made) else made
    kinds = gives(Kinds, (*BUILT_IN, home(), point(), choice()))
    claim = gives(eq, gives(kinds.build, code, settings), gives(Accepted, made))
    assert claim
    claim_2 = gives(
        eq,
        gives(kinds.build, code, settings, null=True),
        gives(Accepted, gives(Nullable, made)),
    )
    assert claim_2


@pytest.mark.parametrize(
    ("code", "settings", "errors"),
    [
        ("other", {}, lambda: (gives(UnknownKind, "other"),)),
        ("sample.state", {}, lambda: (gives(UnknownKind, "sample.state"),)),
        ("dotmac_core.text_field.TextField", {}, None),
        (None, {}, "not text"),
        (["text"], {}, "not text"),
        (Text("text"), {}, "not text"),
        (
            "text",
            None,
            lambda: (gives(WrongSetting, "settings", "must be a dictionary of names"),),
        ),
        (
            "boolean",
            None,
            lambda: (gives(WrongSetting, "settings", "must be a dictionary of names"),),
        ),
        (
            "integer",
            {int: 1},
            lambda: (gives(WrongSetting, "settings", "must be a dictionary of names"),),
        ),
        (
            "map.home",
            {1: 1},
            lambda: (gives(WrongSetting, "settings", "must be a dictionary of names"),),
        ),
        (
            "map.home",
            [1],
            lambda: (gives(WrongSetting, "settings", "must be a dictionary of names"),),
        ),
        ("text", {}, lambda: (gives(Refused, "max_length", (gives(IsMissing),)),)),
        (
            "text",
            {"max_length": "5", "x": 1},
            lambda: (
                gives(Refused, "max_length", (gives(WrongType),)),
                gives(UnknownField, "x"),
            ),
        ),
        (
            "text",
            {"max_length": None},
            lambda: (gives(Refused, "max_length", (gives(IsNull),)),),
        ),
        (
            "text",
            {"max_length": True},
            lambda: (gives(Refused, "max_length", (gives(WrongType),)),),
        ),
        (
            "text",
            {"max_length": 0},
            lambda: (gives(WrongSetting, "max_length", "must be 1 or more"),),
        ),
        (
            "text",
            {"max_length": 1, "min_length": 2},
            lambda: (gives(WrongSetting, "max_length", "is below min_length"),),
        ),
        (
            "boolean",
            {"a": 1, "b": 2},
            lambda: (gives(UnknownField, "a"), gives(UnknownField, "b")),
        ),
        ("map.home", {"highest": 3}, lambda: (gives(UnknownField, "highest"),)),
    ],
)
def test_f10_a_wrong_choice_gets_a_typed_answer(
    code: object, settings: dict[str, object], errors: tuple[object, ...] | str | None
) -> None:
    errors = gives(errors) if callable(errors) else errors
    answer = gives(gives(Kinds, (*BUILT_IN, home())).build, code, settings)
    unknown = gives(UnknownKind, "" if errors == "not text" else code)
    found = errors if isinstance(errors, tuple) else (unknown,)
    claim = gives(eq, answer, gives(Rejected, found))
    assert claim


@pytest.mark.parametrize("null", ["false", 1, None])
def test_f10_null_is_said_with_yes_or_no(null: object) -> None:
    answer = gives(gives(Kinds, BUILT_IN).build, "boolean", {}, null=null)
    claim = gives(
        eq,
        answer,
        gives(Rejected, (gives(WrongSetting, "null", "must be true or false"),)),
    )
    assert claim


def test_a_limit_of_a_decimal_may_have_500_digits_on_either_side() -> None:
    def errors(text: str) -> object:
        said = {"max_digits": 1000, "decimal_places": 500, "maximum": Decimal(text)}
        answer = gives(gives(Kinds, BUILT_IN).build, "decimal", said)
        return isinstance(answer, Accepted)

    assert errors("9" * 500 + "." + "9" * 500)
    said = {"max_digits": 1000, "decimal_places": 0, "maximum": Decimal("9" * 501)}
    claim = gives(
        eq,
        gives(gives(Kinds, BUILT_IN).build, "decimal", said),
        gives(
            Rejected,
            (
                gives(
                    Refused,
                    "maximum",
                    (gives(TooManyWholeDigits, maximum=500, actual=501),),
                ),
            ),
        ),
    )
    assert claim
    said = {"max_digits": 1000, "decimal_places": 501}
    small = Decimal("0." + "9" * 501)
    claim_2 = gives(
        eq,
        gives(gives(Kinds, BUILT_IN).build, "decimal", {**said, "maximum": small}),
        gives(
            Rejected,
            (
                gives(
                    Refused, "maximum", (gives(TooManyPlaces, maximum=500, actual=501),)
                ),
            ),
        ),
    )
    assert claim_2


def test_f10_two_applications_know_nothing_of_each_other() -> None:
    small = gives(ReadyKind, "map.point", PointField(highest=1))
    first, second = gives(Kinds, (point(),)), gives(Kinds, (small, *BUILT_IN[:1]))
    with ThreadPoolExecutor() as pool:
        answers = list(
            pool.map(
                lambda one: gives(one.build, "map.point", {}),
                gives(mul, [first, second], 50),
            )
        )
    claim = gives(
        mul, [gives(Accepted, PointField()), gives(Accepted, PointField(highest=1))], 50
    )
    claim_6 = gives(eq, answers, claim)
    assert claim_6
    with ThreadPoolExecutor() as pool:
        both = gives(mul, [(first, "text"), (second, "text"), (first, "map.point")], 50)
        said = {"text": {"max_length": 1}, "map.point": {}}
        answers = list(
            pool.map(lambda one: gives(one[0].build, one[1], said[one[1]]), both)
        )
    unknown = gives(Rejected, (gives(UnknownKind, "text"),))
    text = gives(Accepted, gives(TextField, max_length=1))
    claim_2 = gives(mul, [unknown, text, gives(Accepted, PointField())], 50)
    claim_7 = gives(eq, answers, claim_2)
    assert claim_7
    claim_3 = gives(
        eq,
        gives(first.build, "text", {"max_length": 1}),
        gives(Rejected, (gives(UnknownKind, "text"),)),
    )
    assert claim_3
    claim_4 = read(first, "codes")
    assert claim_4 == ("map.point",)
    claim_5 = read(second, "codes")
    assert claim_5 == ("map.point", BUILT_IN[0].code)


def test_our_own_kinds_have_these_codes() -> None:
    claim = read(gives(Kinds, BUILT_IN), "codes")
    assert claim == (
        "text",
        "integer",
        "decimal",
        "boolean",
        "date",
        "datetime",
        "uuid",
    )


def test_a_set_of_kinds_cannot_change() -> None:
    assert_fixed(gives(Kinds, BUILT_IN))
    assert_fixed(home())
    assert_fixed(point())
    assert_fixed(gives(UnknownKind, "a"))
    assert_fixed(gives(WrongSetting, "a", "b"))


OURS_ONLY = "only our own kinds have a code without a source"
NAMED = "must be ASCII letters, digits and _, starting with a letter"


@pytest.mark.parametrize(
    ("kinds", "message"),
    [
        (lambda: (home(), home()), "map.home: must be there once"),
        ((*BUILT_IN, BUILT_IN[0]), "text: must be there once"),
        (lambda: (gives(ReadyKind, "text", PointField()),), f"text: {OURS_ONLY}"),
        (
            lambda: (*BUILT_IN, gives(ReadyKind, "point", PointField())),
            f"point: {OURS_ONLY}",
        ),
        (lambda: [home()], "kinds: must be a tuple of kinds"),
        ((PointField(),), "kinds: must be a tuple of kinds"),
        (None, "kinds: must be a tuple of kinds"),
    ],
)
def test_f10_a_wrong_set_is_refused(kinds: object, message: str) -> None:
    kinds = gives(kinds) if callable(kinds) else kinds
    refused = refuses(DefinitionError, Kinds, kinds)
    words = str(refused)
    assert words == message


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("", f": {NAMED}"),
        ("map.", f": {NAMED}"),
        (".point", f": {NAMED}"),
        ("a.b.c", "a.b.c: must be a name, or a source and a name"),
        ("a b", f"a b: {NAMED}"),
        (None, "None: must be a name, or a source and a name"),
        (Text("map.point"), "map.point: must be a name, or a source and a name"),
        pytest.param(
            10**5000, "int: must be a name, or a source and a name", id="too long"
        ),
    ],
)
def test_f10_a_code_is_a_name(code: object, message: str) -> None:
    point_field = PointField()
    for make in (
        partial(ReadyKind, code, point_field),
        partial(KindWithSettings, code, gives(point_settings), make_point),
    ):
        refused = refuses(DefinitionError, make)
        words = str(refused)
        assert words == message


def test_a_kind_that_breaks_the_rules_is_refused() -> None:
    point = Point(1, 2)
    refused = refuses(DefinitionError, ReadyKind, "map.home", point)
    words = str(refused)
    assert words == "map.home: must be a field"
    refused = refuses(
        DefinitionError, KindWithSettings, "map.point", Record, make_point
    )
    words = str(refused)
    assert words.startswith("Record: ")
    wrong = gives(
        KindWithSettings, "map.point", gives(point_settings), lambda _: Point(1, 2)
    )
    refused = refuses(DefinitionError, wrong.build, {}, null=False)
    words = str(refused)
    assert words == "map.point: must be a field"


@dataclass(frozen=True)
class Named(FieldType[str, Absence]):
    """Takes a class, and gives its name."""

    @override
    @property
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
        return Accepted(str(value)) if value else absence(value)


@cache
def converted_record() -> type[Record]:
    class Converted(Record):
        of: Declared[str | None] = field(gives(Nullable, Named()), default=None)

    return Converted


def test_settings_come_in_a_plain_dictionary() -> None:
    """Nothing else is read, so that no other code can run or fail meanwhile."""
    unread = ConfigParser()
    unread.read_dict({"a": {"unknown": "%(missing)s"}})
    for settings in (WeakKeyDictionary(), unread["a"], MappingProxyType({})):
        answer = gives(gives(Kinds, BUILT_IN).build, "integer", settings)
        claim = gives(
            eq,
            answer,
            gives(
                Rejected,
                (gives(WrongSetting, "settings", "must be a dictionary of names"),),
            ),
        )
        assert claim


class Wrapped(FieldType[int, Absence]):
    """Gives one of our own as its basic field, and is another."""

    __slots__ = ()

    @override
    @property
    def value_type(self) -> type[int]:
        return int

    @property
    def basic(self) -> IntegerField:
        return gives(IntegerField)

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(value) if type(value) is int else absence(value)


WrappedField = dataclass(frozen=True)(Wrapped)


@cache
def hidden_record() -> type[Record]:
    class Hidden(Record):
        of: Declared[int] = field(WrappedField(), default=1)

    return Hidden


@cache
def loose_record() -> type[Record]:
    class Loose(Record):
        of: Declared[Point] = field(PointField())

    return Loose


NULL = "null is chosen when the kind is used"


def test_a_kind_does_not_take_null_by_itself() -> None:
    inside = gives(Nullable, gives(IntegerField))
    refused = refuses(DefinitionError, ReadyKind, "map.n", inside)
    words = str(refused)
    assert words == f"map.n: {NULL}"
    late = gives(KindWithSettings, "map.n", gives(point_settings), lambda _: inside)
    refused = refuses(DefinitionError, late.build, {}, null=True)
    words = str(refused)
    assert words == f"map.n: {NULL}"


@pytest.mark.parametrize("record", [int, None, "PointSettings", PointField()], ids=repr)
def test_settings_are_a_record(record: object) -> None:
    refused = refuses(
        DefinitionError, KindWithSettings, "map.point", record, make_point
    )
    words = str(refused)
    assert words == "map.point: must have a record of settings"


def test_settings_are_made_by_something_that_can_be_called() -> None:
    refused = refuses(
        DefinitionError, KindWithSettings, "map.point", gives(point_settings), None
    )
    words = str(refused)
    assert words == "map.point: must be made by a function"


def test_data_can_only_say_plain_things() -> None:
    for record in (gives(loose_record), gives(converted_record), gives(hidden_record)):
        refused = refuses(
            DefinitionError, KindWithSettings, "map.point", record, make_point
        )
        words = str(refused)
        assert words == "of: a setting must be of one of our own kinds"


def test_the_settings_of_a_kind_are_described() -> None:
    claim = read(home(), "settings")
    assert claim is None
    described = read(point(), "settings")
    assert isinstance(described, Schema)
    claim_2 = gives(
        eq,
        described.members,
        (gives(Member, "highest", gives(IntegerField, minimum=0), default=9),),
    )
    assert claim_2


@pytest.mark.parametrize("duplicate", [copy, deepcopy])
def test_a_copy_of_a_kind_of_ours_is_still_ours(
    duplicate: Callable[[object], object],
) -> None:
    claim = read(gives(Kinds, tuple(map(duplicate, BUILT_IN))), "codes")
    claim_2 = read(gives(Kinds, BUILT_IN), "codes")
    assert claim == claim_2


def test_a_setting_of_a_kind_that_claims_to_be_ours_is_refused() -> None:
    class Meta(type(FieldType)):
        def __eq__(cls, other: object) -> bool:
            return cls is other or other is TextField

        @override
        def __hash__(cls) -> int:
            return hash(TextField)

    @dataclass(frozen=True)
    class Claims(FieldType[str, Absence], metaclass=Meta):
        @override
        @property
        def value_type(self) -> type[str]:
            return str

        @override
        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return absence(value)

    def declared_settings() -> type[Record]:
        class Settings(Record):
            name: Declared[str] = field(Claims())

        return Settings

    claims = gives(declared_settings)

    refused = refuses(
        DefinitionError,
        KindWithSettings,
        "sample.odd",
        claims,
        lambda _: gives(TextField, max_length=9),
    )
    words = str(refused)
    assert words == "name: a setting must be of one of our own kinds"


class Settings(dict[str, object]):
    """Honest subclasses of what ``build`` and ``Kinds`` take."""


class Several(tuple[Kind, ...]):
    __slots__ = ()


@dataclass(frozen=True)
class MoreNullable(Nullable[str, TextFault]):
    pass


@cache
def optional_record() -> type[Record]:
    class Optional(Record):
        note: Declared[str | None] = field(
            MoreNullable(gives(TextField, max_length=9)), default=None
        )

    return Optional


@pytest.mark.parametrize(
    ("given", "said"),
    [
        (
            Settings(max_length=5),
            lambda: gives(WrongSetting, "settings", "must be a dictionary of names"),
        ),
        (
            {Text("max_length"): 5},
            lambda: gives(WrongSetting, "settings", "must be a dictionary of names"),
        ),
    ],
    ids=["dictionary", "name"],
)
def test_settings_are_exactly_a_dictionary_of_texts(
    given: object, said: WrongSetting
) -> None:
    said = gives(said) if callable(said) else said
    claim = gives(
        eq, gives(gives(Kinds, BUILT_IN).build, "text", given), gives(Rejected, (said,))
    )
    assert claim


def test_the_kinds_are_exactly_a_tuple() -> None:
    several = Several(BUILT_IN)
    refused = refuses(DefinitionError, Kinds, several)
    words = str(refused)
    assert words == "kinds: must be a tuple of kinds"


def test_a_setting_of_a_class_built_on_nullable_is_not_ours() -> None:
    refused = refuses(
        DefinitionError,
        KindWithSettings,
        "map.note",
        gives(optional_record),
        lambda _: gives(TextField, max_length=1),
    )
    words = str(refused)
    assert words == "note: a setting must be of one of our own kinds"


def test_a_code_read_from_data_is_found() -> None:
    claim = gives(
        eq,
        gives(gives(Kinds, BUILT_IN).build, anew("boolean"), {}),
        gives(Accepted, gives(BooleanField)),
    )
    assert claim


@pytest.mark.parametrize(
    ("code", "made", "lowest", "highest"),
    [
        ("integer", IntegerField, 1, 2),
        ("date", DateField, date(2026, 1, 1), date(2026, 2, 1)),
        (
            "datetime",
            DateTimeField,
            datetime(2026, 1, 1, tzinfo=UTC),
            datetime(2026, 2, 1, tzinfo=UTC),
        ),
    ],
)
def test_the_lowest_and_the_highest_stay_apart(
    code: str, made: Callable[..., object], lowest: object, highest: object
) -> None:
    answer = gives(
        gives(Kinds, BUILT_IN).build, code, {"minimum": lowest, "maximum": highest}
    )
    claim = gives(eq, answer, gives(Accepted, made(minimum=lowest, maximum=highest)))
    assert claim


def test_the_decimal_limits_stay_apart() -> None:
    said = {
        "max_digits": 5,
        "decimal_places": 2,
        "minimum": Decimal("1.00"),
        "maximum": Decimal("2.00"),
    }
    claim = gives(
        eq,
        gives(gives(Kinds, BUILT_IN).build, "decimal", said),
        gives(Accepted, gives(DecimalField, **said)),
    )
    assert claim


def judged(build: Callable[..., object], *given: object, **said_: object) -> object:
    return gives(build, *given, **said_)


@pytest.mark.parametrize("make", [home, point], ids=["ready", "with settings"])
@pytest.mark.parametrize("null", ["false", "true", "", 0, 1, None, [], 1.0], ids=repr)
def test_a_kind_itself_takes_yes_or_no_for_null_only(
    make: Callable[[], Kind], null: object
) -> None:
    kind = gives(make)
    wrong = gives(Rejected, (gives(WrongSetting, "null", "must be true or false"),))
    claim = gives(eq, judged(kind.build, {}, null=null), wrong)
    assert claim
    through = gives(Kinds, (kind,))
    claim = gives(eq, judged(through.build, read(kind, "code"), {}, null=null), wrong)
    assert claim


@pytest.mark.parametrize("make", [home, point], ids=["ready", "with settings"])
@pytest.mark.parametrize(
    "settings",
    [None, 3, "", "ab", [], [1], {1: "a"}, {"highest": 1, 2: 1}, MappingProxyType({})],
    ids=[
        "none",
        "number",
        "empty text",
        "text",
        "empty list",
        "list",
        "key",
        "key beside a name",
        "no dictionary",
    ],
)
def test_a_kind_itself_takes_the_settings_that_the_application_takes(
    make: Callable[[], Kind], settings: object
) -> None:
    kind = gives(make)
    rule = "must be a dictionary of names"
    wrong = gives(Rejected, (gives(WrongSetting, "settings", rule),))
    claim = gives(eq, judged(kind.build, settings, null=False), wrong)
    assert claim
    through = gives(Kinds, (kind,))
    claim = gives(eq, judged(through.build, read(kind, "code"), settings), wrong)
    assert claim


PAPER = Path(__file__).parents[2] / "docs" / "K05.1c-allowed-kinds.md"
SAID_AS: dict[object, str] = {
    int: "whole number",
    Decimal: "decimal",
    date: "day",
    datetime: "moment in UTC",
}


def stored_table() -> list[tuple[str, ...]]:
    """Read the paper's table of what stands in stored data."""
    text = PAPER.read_text(encoding="utf-8")
    section = text.split("## What stands in stored data\n")[1].split("\n## ")[0]
    rows = [line for line in section.splitlines() if line.startswith("| `")]
    return [
        tuple(cell.strip().replace("`", "") for cell in row.strip("|").split("|"))
        for row in rows
    ]


def test_the_papers_table_of_stored_data_is_that_of_our_own_kinds() -> None:
    found: list[tuple[str, ...]] = []
    for kind in BUILT_IN:
        settings = gives(getattr, kind, "settings")
        if settings is None:
            found.append((gives(getattr, kind, "code"), "none", "", ""))
            continue
        assert isinstance(settings, Schema)
        for member in settings.members:
            written = SAID_AS[gives(getattr, member, "written_type")]
            null = ", or null" if gives(getattr, member, "takes_null") else ""
            missing = "refused"
            if not gives(getattr, member, "required"):
                missing = "null" if member.default is None else f"{member.default}"
            found.append(
                (gives(getattr, kind, "code"), member.name, written + null, missing)
            )
    assert [row[:4] for row in stored_table()] == found


TOP, LOW = HIGHEST, LOWEST
ALL = "9" * 500
LATE = datetime(9999, 12, 31, 23, 59, 59, 999999, tzinfo=UTC)
WIDE = {"max_digits": 1000, "decimal_places": 500}
NARROW = {"max_digits": 3, "decimal_places": 1}
#: Under each limit as the paper words it: settings that are taken, and refused.
LIMITS: dict[tuple[str, str, str], tuple[list[object], list[object]]] = {
    ("text", "max_length", f"1 to {TOP}, not below min_length"): (
        [{"max_length": 1}, {"max_length": TOP}, {"max_length": 2, "min_length": 2}],
        [
            {"max_length": 0},
            {"max_length": TOP + 1},
            {"max_length": 1, "min_length": 2},
        ],
    ),
    ("text", "min_length", f"1 to {TOP}"): (
        [{"max_length": TOP, "min_length": 1}, {"max_length": TOP, "min_length": TOP}],
        [
            {"max_length": 5, "min_length": 0},
            {"max_length": TOP, "min_length": TOP + 1},
        ],
    ),
    ("integer", "minimum", f"{LOW} to {TOP}"): (
        [{"minimum": LOW}, {"minimum": TOP}],
        [{"minimum": LOW - 1}, {"minimum": TOP + 1}],
    ),
    ("integer", "maximum", f"{LOW} to {TOP}, not below minimum"): (
        [{"maximum": LOW}, {"maximum": TOP}, {"minimum": 1, "maximum": 1}],
        [{"maximum": LOW - 1}, {"maximum": TOP + 1}, {"minimum": 1, "maximum": 0}],
    ),
    ("decimal", "max_digits", "1 to 1000"): (
        [{"max_digits": one, "decimal_places": 0} for one in (1, 1000)],
        [{"max_digits": one, "decimal_places": 0} for one in (0, 1001)],
    ),
    ("decimal", "decimal_places", "0 to max_digits"): (
        [{"max_digits": 3, "decimal_places": one} for one in (0, 3)]
        + [{"max_digits": 1000, "decimal_places": 1000}],
        [{"max_digits": 3, "decimal_places": one} for one in (-1, 4)]
        + [{"max_digits": 1000, "decimal_places": 1001}],
    ),
    (
        "decimal",
        "minimum",
        (
            "500 digits at most on each side of the point, within max_digits and "
            "decimal_places"
        ),
    ): (
        [
            WIDE | {"minimum": Decimal(f"{ALL}.{ALL}")},
            WIDE | {"minimum": Decimal(f"-{ALL}.{ALL}")},
            WIDE | {"decimal_places": 0, "minimum": Decimal(f"-{ALL}")},
            NARROW | {"minimum": Decimal("99.9")},
        ],
        [
            WIDE | {"decimal_places": 0, "minimum": Decimal("9" + ALL)},
            WIDE | {"decimal_places": 0, "minimum": Decimal(f"-9{ALL}")},
            WIDE | {"decimal_places": 501, "minimum": Decimal(f"0.{ALL}9")},
            NARROW | {"minimum": Decimal(100)},
            NARROW | {"minimum": Decimal("0.01")},
            NARROW | {"minimum": Decimal("NaN")},
        ],
    ),
    ("decimal", "maximum", "as minimum, and not below it"): (
        [
            WIDE | {"maximum": Decimal(f"{ALL}.{ALL}")},
            WIDE | {"decimal_places": 0, "maximum": Decimal(f"-{ALL}")},
            NARROW | {"minimum": Decimal(1), "maximum": Decimal(1)},
        ],
        [
            WIDE | {"decimal_places": 0, "maximum": Decimal("9" + ALL)},
            WIDE | {"decimal_places": 0, "maximum": Decimal(f"-9{ALL}")},
            NARROW | {"maximum": Decimal(100)},
            NARROW | {"minimum": Decimal(1), "maximum": Decimal(0)},
        ],
    ),
    ("date", "minimum", "any day"): (
        [{"minimum": date.min}, {"minimum": date.max}],
        [{"minimum": "2026-01-01"}, {"minimum": MOMENT}],
    ),
    ("date", "maximum", "any day, not below minimum"): (
        [
            {"maximum": date.min},
            {"maximum": date.max},
            {"minimum": DAY, "maximum": DAY},
        ],
        [{"minimum": DAY, "maximum": date.min}],
    ),
    ("datetime", "minimum", "any moment in UTC"): (
        [{"minimum": datetime.min.replace(tzinfo=UTC)}, {"minimum": LATE}],
        [
            {"minimum": datetime.min},
            {"minimum": DAY},
            # The first hour before the earliest moment in UTC, said in a zone.
            {"minimum": datetime.min.replace(tzinfo=timezone(timedelta(hours=1)))},
        ],
    ),
    ("datetime", "maximum", "any moment in UTC, not below minimum"): (
        [
            {"maximum": LATE},
            {"maximum": datetime.min.replace(tzinfo=UTC)},
            {"minimum": MOMENT, "maximum": MOMENT},
        ],
        [{"minimum": LATE, "maximum": MOMENT}],
    ),
}


def test_the_limits_in_the_papers_table_are_those_of_our_own_kinds() -> None:
    rows = [(row[0], row[1], row[4]) for row in stored_table() if row[1] != "none"]
    assert rows == list(LIMITS)
    kinds = gives(Kinds, BUILT_IN)
    for (code, *_), (taken, refused) in LIMITS.items():
        for said_ in taken:
            answer = gives(kinds.build, code, said_)
            assert isinstance(answer, Accepted), (code, said_)
        for said_ in refused:
            answer = gives(kinds.build, code, said_)
            assert isinstance(answer, Rejected), (code, said_)


class Halt(BaseException):
    """What no program is to swallow."""


def making(how: type[BaseException]) -> KindWithSettings:
    def make(_: Record) -> PointField:
        msg = "secret text"
        raise how(msg)

    return gives(KindWithSettings, "map.point", gives(point_settings), make)


@pytest.mark.parametrize("how", [ValueError, TypeError, KeyError, RecursionError])
def test_a_factory_that_raises_is_an_answer(how: type[Exception]) -> None:
    kinds = gives(Kinds, (making(how),))
    rule = "no field can be made of these settings"
    wrong = gives(Rejected, (gives(WrongSetting, "settings", rule),))
    claim = gives(eq, gives(kinds.build, "map.point", {}), wrong)
    assert claim
    claim = gives(eq, gives(making(how).build, {}, null=True), wrong)
    assert claim


def test_what_is_no_exception_leaves_a_factory() -> None:
    kind = making(Halt)
    try:
        gives(kind.build, {}, null=False)
    except Halt:
        return
    pytest.fail("what is no exception was swallowed")


def test_a_factory_that_gives_no_field_is_the_authors_mistake() -> None:
    def make(_: Record) -> PointField:
        return cast("PointField", "no field")

    kind = gives(KindWithSettings, "map.point", gives(point_settings), make)
    refused = refuses(DefinitionError, kind.build, {}, null=False)
    claim = gives(str, refused)
    assert claim == "map.point: must be a field"


#: Our own kinds, which a settings record may hold.
OWN = (
    TextField,
    IntegerField,
    DecimalField,
    BooleanField,
    DateField,
    DateTimeField,
    UuidField,
)

#: Where a kind of somebody else says it is from, and what it calls itself.
FOREIGN = (
    ("elsewhere", "ForeignField"),
    ("dotmac_core", "ForeignField"),
    ("dotmac_core.more", "ForeignField"),
    (ChoiceField.__module__, "ChoiceField"),
    *((one.__module__, "ForeignField") for one in OWN),
    *(("elsewhere", one.__name__) for one in OWN),
    *((one.__module__, one.__name__) for one in OWN),
)


def foreign_kind(module: str, name: str) -> FieldType[str, Absence]:
    @dataclass(frozen=True)
    class Foreign(FieldType[str, Absence]):
        @override
        @property
        def value_type(self) -> type[str]:
            return str

        @override
        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return absence(value)

    Foreign.__module__ = module
    Foreign.__name__ = Foreign.__qualname__ = name
    return gives(Foreign)


def refused_as_a_setting(record: type[Record]) -> None:
    answer = said(KindWithSettings, "map.point", record, make_point)
    assert answer == "DefinitionError: of: a setting must be of one of our own kinds"


@pytest.mark.parametrize(("module", "name"), FOREIGN)
def test_a_setting_of_a_foreign_kind_is_refused(module: str, name: str) -> None:
    def declare() -> type[Record]:
        class Settings(Record):
            of: Declared[str] = field(foreign_kind(module, name))

        return Settings

    def declare_nullable() -> type[Record]:
        class Settings(Record):
            of: Declared[str | None] = field(
                gives(Nullable, foreign_kind(module, name)), default=None
            )

        return Settings

    refused_as_a_setting(gives(declare))
    refused_as_a_setting(gives(declare_nullable))


def test_a_setting_of_a_choice_is_refused() -> None:
    """A choice is ours, but it needs an enumeration, which data never holds."""

    def declare() -> type[Record]:
        class Settings(Record):
            of: Declared[State] = field(gives(ChoiceField, choices=State))

        return Settings

    def declare_nullable() -> type[Record]:
        class Settings(Record):
            of: Declared[State | None] = field(
                gives(Nullable, gives(ChoiceField, choices=State)), default=None
            )

        return Settings

    refused_as_a_setting(gives(declare))
    refused_as_a_setting(gives(declare_nullable))
