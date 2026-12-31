"""The kinds that data may choose in one application."""

import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from configparser import ConfigParser
from copy import copy, deepcopy
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from types import MappingProxyType
from typing import override
from weakref import WeakKeyDictionary

import pytest
from fixed import anew, assert_fixed, tried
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


class PointSettings(Record):
    highest: Declared[int] = field(IntegerField(minimum=0), default=9)


def make_point(settings: PointSettings) -> PointField:
    return PointField(highest=settings.highest)


def point() -> KindWithSettings:
    return KindWithSettings("map.point", PointSettings, make_point)


HOME = ReadyKind("map.home", PointField(highest=1))
CHOICE = ReadyKind("sample.state", ChoiceField(choices=State))
DAY = date(2026, 1, 1)
MOMENT = datetime(2026, 1, 1, tzinfo=UTC)
ONE = Decimal("1.5")


@pytest.mark.parametrize(
    ("code", "settings", "made"),
    [
        ("text", {"max_length": 5}, TextField(max_length=5)),
        (
            "text",
            {"max_length": 5, "min_length": 2},
            TextField(max_length=5, min_length=2),
        ),
        ("integer", {}, IntegerField()),
        ("integer", {"minimum": LOWEST, "maximum": HIGHEST}, IntegerField()),
        ("integer", {"minimum": 1, "maximum": 2}, IntegerField(minimum=1, maximum=2)),
        (
            "decimal",
            {"max_digits": 5, "decimal_places": 2},
            DecimalField(max_digits=5, decimal_places=2),
        ),
        (
            "decimal",
            {"max_digits": 5, "decimal_places": 0, "minimum": Decimal(1)},
            DecimalField(max_digits=5, decimal_places=0, minimum=Decimal(1)),
        ),
        (
            "decimal",
            {"max_digits": 5, "decimal_places": 1, "minimum": ONE, "maximum": ONE},
            DecimalField(max_digits=5, decimal_places=1, minimum=ONE, maximum=ONE),
        ),
        ("boolean", {}, BooleanField()),
        ("uuid", {}, UuidField()),
        ("date", {}, DateField()),
        ("date", {"minimum": DAY, "maximum": DAY}, DateField(minimum=DAY, maximum=DAY)),
        (
            "datetime",
            {"minimum": MOMENT, "maximum": MOMENT},
            DateTimeField(minimum=MOMENT, maximum=MOMENT),
        ),
        ("map.home", {}, PointField(highest=1)),
        ("map.point", {}, PointField()),
        ("map.point", {"highest": 3}, PointField(highest=3)),
        ("sample.state", {}, ChoiceField(choices=State)),
    ],
)
def test_f10_data_chooses_a_kind_by_its_code(
    code: str, settings: dict[str, object], made: object
) -> None:
    kinds = Kinds((*BUILT_IN, HOME, point(), CHOICE))
    assert kinds.build(code, settings) == Accepted(made)
    assert kinds.build(code, settings, null=True) == Accepted(Nullable(made))


@pytest.mark.parametrize(
    ("code", "settings", "errors"),
    [
        ("other", {}, (UnknownKind("other"),)),
        ("sample.state", {}, (UnknownKind("sample.state"),)),
        ("dotmac_core.text_field.TextField", {}, None),
        (None, {}, "not text"),
        (["text"], {}, "not text"),
        (Text("text"), {}, "not text"),
        ("text", None, (WrongSetting("settings", "must be a dictionary of names"),)),
        ("boolean", None, (WrongSetting("settings", "must be a dictionary of names"),)),
        (
            "integer",
            {int: 1},
            (WrongSetting("settings", "must be a dictionary of names"),),
        ),
        (
            "map.home",
            {1: 1},
            (WrongSetting("settings", "must be a dictionary of names"),),
        ),
        ("map.home", [1], (WrongSetting("settings", "must be a dictionary of names"),)),
        ("text", {}, (Refused("max_length", (IsMissing(),)),)),
        (
            "text",
            {"max_length": "5", "x": 1},
            (Refused("max_length", (WrongType(),)), UnknownField("x")),
        ),
        ("text", {"max_length": None}, (Refused("max_length", (IsNull(),)),)),
        ("text", {"max_length": True}, (Refused("max_length", (WrongType(),)),)),
        (
            "text",
            {"max_length": 0},
            (WrongSetting("max_length", "must be 1 or more"),),
        ),
        (
            "text",
            {"max_length": 1, "min_length": 2},
            (WrongSetting("max_length", "is below min_length"),),
        ),
        ("boolean", {"a": 1, "b": 2}, (UnknownField("a"), UnknownField("b"))),
        ("map.home", {"highest": 3}, (UnknownField("highest"),)),
    ],
)
def test_f10_a_wrong_choice_gets_a_typed_answer(
    code: object, settings: dict[str, object], errors: tuple[object, ...] | str | None
) -> None:
    answer = Kinds((*BUILT_IN, HOME)).build(code, settings)
    unknown = UnknownKind("" if errors == "not text" else code)
    found = errors if isinstance(errors, tuple) else (unknown,)
    assert answer == Rejected(found)


@pytest.mark.parametrize("null", ["false", 1, None])
def test_f10_null_is_said_with_yes_or_no(null: object) -> None:
    answer = Kinds(BUILT_IN).build("boolean", {}, null=null)
    assert answer == Rejected((WrongSetting("null", "must be true or false"),))


def test_a_limit_of_a_decimal_may_have_500_digits_on_either_side() -> None:
    def errors(text: str) -> object:
        said = {"max_digits": 1000, "decimal_places": 500, "maximum": Decimal(text)}
        answer = Kinds(BUILT_IN).build("decimal", said)
        return isinstance(answer, Accepted)

    assert errors("9" * 500 + "." + "9" * 500)
    said = {"max_digits": 1000, "decimal_places": 0, "maximum": Decimal("9" * 501)}
    assert Kinds(BUILT_IN).build("decimal", said) == Rejected(
        (Refused("maximum", (TooManyWholeDigits(maximum=500, actual=501),)),)
    )
    said = {"max_digits": 1000, "decimal_places": 501}
    small = Decimal("0." + "9" * 501)
    assert Kinds(BUILT_IN).build("decimal", {**said, "maximum": small}) == Rejected(
        (Refused("maximum", (TooManyPlaces(maximum=500, actual=501),)),)
    )


def test_f10_two_applications_know_nothing_of_each_other() -> None:
    small = ReadyKind("map.point", PointField(highest=1))
    first, second = Kinds((point(),)), Kinds((small, *BUILT_IN[:1]))
    with ThreadPoolExecutor() as pool:
        answers = list(
            pool.map(lambda one: one.build("map.point", {}), [first, second] * 50)
        )
    assert answers == [Accepted(PointField()), Accepted(PointField(highest=1))] * 50
    with ThreadPoolExecutor() as pool:
        both = [(first, "text"), (second, "text"), (first, "map.point")] * 50
        said = {"text": {"max_length": 1}, "map.point": {}}
        answers = list(pool.map(lambda one: one[0].build(one[1], said[one[1]]), both))
    unknown = Rejected((UnknownKind("text"),))
    text = Accepted(TextField(max_length=1))
    assert answers == [unknown, text, Accepted(PointField())] * 50
    assert first.build("text", {"max_length": 1}) == Rejected((UnknownKind("text"),))
    assert first.codes == ("map.point",)
    assert second.codes == ("map.point", BUILT_IN[0].code)


def test_our_own_kinds_have_these_codes() -> None:
    assert Kinds(BUILT_IN).codes == (
        "text",
        "integer",
        "decimal",
        "boolean",
        "date",
        "datetime",
        "uuid",
    )


def test_a_set_of_kinds_cannot_change() -> None:
    assert_fixed(Kinds(BUILT_IN))
    assert_fixed(HOME)
    assert_fixed(point())
    assert_fixed(UnknownKind("a"))
    assert_fixed(WrongSetting("a", "b"))


OURS_ONLY = "only our own kinds have a code without a source"
NAMED = "must be ASCII letters, digits and _, starting with a letter"


@pytest.mark.parametrize(
    ("kinds", "message"),
    [
        ((HOME, HOME), "map.home: must be there once"),
        ((*BUILT_IN, BUILT_IN[0]), "text: must be there once"),
        ((ReadyKind("text", PointField()),), f"text: {OURS_ONLY}"),
        ((*BUILT_IN, ReadyKind("point", PointField())), f"point: {OURS_ONLY}"),
        ([HOME], "kinds: must be a tuple of kinds"),
        ((PointField(),), "kinds: must be a tuple of kinds"),
        (None, "kinds: must be a tuple of kinds"),
    ],
)
def test_f10_a_wrong_set_is_refused(kinds: object, message: str) -> None:
    with pytest.raises(DefinitionError) as refused:
        Kinds(kinds)
    assert str(refused.value) == message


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
        lambda: ReadyKind(code, point_field),
        lambda: KindWithSettings(code, PointSettings, make_point),
    ):
        refused = tried(make)
        assert isinstance(refused, DefinitionError)
        assert str(refused) == message


def test_a_kind_that_breaks_the_rules_is_refused() -> None:
    point = Point(1, 2)
    with pytest.raises(DefinitionError, match=r"^map.home: must be a field$"):
        ReadyKind("map.home", point)
    with pytest.raises(DefinitionError, match=r"^Record: "):
        KindWithSettings("map.point", Record, make_point)
    wrong = KindWithSettings("map.point", PointSettings, lambda _: Point(1, 2))
    raised = tried(wrong.build, {}, null=False)
    assert isinstance(raised, DefinitionError)
    assert re.search(r"^map.point: must be a field$", str(raised))


@dataclass(frozen=True)
class Named(FieldType[str, Absence]):
    """Takes a class, and gives its name."""

    @property
    def value_type(self) -> type[str]:
        return str

    def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
        return Accepted(str(value)) if value else absence(value)


class Converted(Record):
    of: Declared[str | None] = field(Nullable(Named()), default=None)


def test_settings_come_in_a_plain_dictionary() -> None:
    """Nothing else is read, so that no other code can run or fail meanwhile."""
    unread = ConfigParser()
    unread.read_dict({"a": {"unknown": "%(missing)s"}})
    for settings in (WeakKeyDictionary(), unread["a"], MappingProxyType({})):
        answer = Kinds(BUILT_IN).build("integer", settings)
        assert answer == Rejected(
            (WrongSetting("settings", "must be a dictionary of names"),)
        )


class Wrapped(FieldType[int, Absence]):
    """Gives one of our own as its basic field, and is another."""

    __slots__ = ()

    @property
    def value_type(self) -> type[int]:
        return int

    @property
    def basic(self) -> IntegerField:
        return IntegerField()

    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(value) if type(value) is int else absence(value)


WrappedField = dataclass(frozen=True)(Wrapped)


class Hidden(Record):
    of: Declared[int] = field(WrappedField(), default=1)


class Loose(Record):
    of: Declared[Point] = field(PointField())


NULL = "null is chosen when the kind is used"


def test_a_kind_does_not_take_null_by_itself() -> None:
    inside = Nullable(IntegerField())
    with pytest.raises(DefinitionError, match=f"^map.n: {NULL}$"):
        ReadyKind("map.n", inside)
    late = KindWithSettings("map.n", PointSettings, lambda _: inside)
    raised = tried(late.build, {}, null=True)
    assert isinstance(raised, DefinitionError)
    assert re.search(f"^map.n: {NULL}$", str(raised))


@pytest.mark.parametrize("record", [int, None, "PointSettings", PointField()], ids=repr)
def test_settings_are_a_record(record: object) -> None:
    with pytest.raises(
        DefinitionError, match=r"^map.point: must have a record of settings$"
    ):
        KindWithSettings("map.point", record, make_point)


def test_settings_are_made_by_something_that_can_be_called() -> None:
    with pytest.raises(
        DefinitionError, match=r"^map.point: must be made by a function$"
    ):
        KindWithSettings("map.point", PointSettings, None)


def test_data_can_only_say_plain_things() -> None:
    for record in (Loose, Converted, Hidden):
        with pytest.raises(DefinitionError) as refused:
            KindWithSettings("map.point", record, make_point)
        assert str(refused.value) == "of: a setting must be of one of our own kinds"


def test_the_settings_of_a_kind_are_described() -> None:
    assert HOME.settings is None
    described = point().settings
    assert isinstance(described, Schema)
    assert described.members == (Member("highest", IntegerField(minimum=0), default=9),)


@pytest.mark.parametrize("duplicate", [copy, deepcopy])
def test_a_copy_of_a_kind_of_ours_is_still_ours(
    duplicate: Callable[[object], object],
) -> None:
    assert Kinds(tuple(map(duplicate, BUILT_IN))).codes == Kinds(BUILT_IN).codes


def test_a_setting_of_a_kind_that_claims_to_be_ours_is_refused() -> None:
    class Meta(type(FieldType)):
        def __eq__(cls, other: object) -> bool:
            return cls is other or other is TextField

        @override
        def __hash__(cls) -> int:
            return hash(TextField)

    @dataclass(frozen=True)
    class Claims(FieldType[str, Absence], metaclass=Meta):
        @property
        def value_type(self) -> type[str]:
            return str

        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return absence(value)

    class Settings(Record):
        name: Declared[str] = field(Claims())

    with pytest.raises(DefinitionError) as refused:
        KindWithSettings("sample.odd", Settings, lambda _: TextField(max_length=9))
    assert str(refused.value) == "name: a setting must be of one of our own kinds"


class Settings(dict[str, object]):
    """Honest subclasses of what ``build`` and ``Kinds`` take."""


class Several(tuple[Kind, ...]):
    __slots__ = ()


@dataclass(frozen=True)
class MoreNullable(Nullable[str, TextFault]):
    pass


class Optional(Record):
    note: Declared[str | None] = field(
        MoreNullable(TextField(max_length=9)), default=None
    )


@pytest.mark.parametrize(
    ("given", "said"),
    [
        (
            Settings(max_length=5),
            WrongSetting("settings", "must be a dictionary of names"),
        ),
        (
            {Text("max_length"): 5},
            WrongSetting("settings", "must be a dictionary of names"),
        ),
    ],
    ids=["dictionary", "name"],
)
def test_settings_are_exactly_a_dictionary_of_texts(
    given: object, said: WrongSetting
) -> None:
    assert Kinds(BUILT_IN).build("text", given) == Rejected((said,))


def test_the_kinds_are_exactly_a_tuple() -> None:
    several = Several(BUILT_IN)
    with pytest.raises(DefinitionError) as wrong:
        Kinds(several)
    assert str(wrong.value) == "kinds: must be a tuple of kinds"


def test_a_setting_of_a_class_built_on_nullable_is_not_ours() -> None:
    with pytest.raises(DefinitionError) as wrong:
        KindWithSettings("map.note", Optional, lambda _: TextField(max_length=1))
    assert str(wrong.value) == "note: a setting must be of one of our own kinds"


def test_a_code_read_from_data_is_found() -> None:
    assert Kinds(BUILT_IN).build(anew("boolean"), {}) == Accepted(BooleanField())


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
    answer = Kinds(BUILT_IN).build(code, {"minimum": lowest, "maximum": highest})
    assert answer == Accepted(made(minimum=lowest, maximum=highest))


def test_the_decimal_limits_stay_apart() -> None:
    said = {
        "max_digits": 5,
        "decimal_places": 2,
        "minimum": Decimal("1.00"),
        "maximum": Decimal("2.00"),
    }
    assert Kinds(BUILT_IN).build("decimal", said) == Accepted(DecimalField(**said))
