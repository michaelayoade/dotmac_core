"""The kinds that data may choose in one application."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum

import pytest
from fixed import assert_fixed
from outside import Point, PointField

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField, TooManyPlaces, TooManyWholeDigits
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import HIGHEST, LOWEST, IntegerField
from dotmac_core.kinds import (
    BUILT_IN,
    Kinds,
    KindWithSettings,
    ReadyKind,
    UnknownKind,
    WrongSetting,
)
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record, Refused, Schema, UnknownField
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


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
        (None, {}, None),
        (["text"], {}, None),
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
    code: object, settings: dict[str, object], errors: tuple[object, ...] | None
) -> None:
    answer = Kinds((*BUILT_IN, HOME)).build(code, settings)
    assert answer == Rejected(errors or (UnknownKind(code),))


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
    ],
)
def test_f10_a_code_is_a_name(code: object, message: str) -> None:
    for make in (
        lambda: ReadyKind(code, PointField()),
        lambda: KindWithSettings(code, PointSettings, make_point),
    ):
        with pytest.raises(DefinitionError) as refused:
            make()
        assert str(refused.value) == message


def test_a_kind_that_breaks_the_rules_is_refused() -> None:
    with pytest.raises(DefinitionError, match=r"^map.home: must be a field$"):
        ReadyKind("map.home", Point(1, 2))
    with pytest.raises(DefinitionError, match=r"^Record: "):
        KindWithSettings("map.point", Record, make_point)
    wrong = KindWithSettings("map.point", PointSettings, lambda _: Point(1, 2))
    with pytest.raises(DefinitionError, match=r"^map.point: must be a field$"):
        wrong.build({}, null=False)


def test_the_settings_of_a_kind_are_described() -> None:
    assert HOME.settings is None
    described = point().settings
    assert isinstance(described, Schema)
    assert described.members == (Member("highest", IntegerField(minimum=0), default=9),)
