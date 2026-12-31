"""Every small set of kinds and everything data may say to one.

The expected answers follow the K05.1c paper: a code once, one of our own without a
source; an unknown code, a wrong setting, or what the kind itself refuses.
"""

from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from itertools import product
from typing import ClassVar, final, override

from apart import apart, authored, gives, namesake, said, several, twice
from fixed import again, told_apart

from dotmac_core.boolean_field import BooleanField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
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
from dotmac_core.schema import Record, Refused, UnknownField
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


@final
@dataclass(frozen=True, slots=True)
class Upto(FieldType[int, WrongType]):
    highest: int = 9

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        if type(value) is int and value <= self.highest:
            return Accepted(value)
        return Rejected((WrongType(),))


class Host:
    """What the program that makes the fields says at the moment."""

    most: ClassVar[int] = 9
    null: ClassVar[bool] = False


class Settings(Record):
    highest: Declared[int] = field(IntegerField(), default=1)


def make(said_: Settings) -> FieldType[int, WrongType]:
    if Host.null:
        return Nullable(Upto(said_.highest))
    if said_.highest > Host.most:
        raise DefinitionError(setting="highest", rule="is too high")
    return Upto(said_.highest)


TEXT = BUILT_IN[0]
BOOL = BUILT_IN[3]
POOL: dict[str, Kind] = {
    "a": ReadyKind("map.a", Upto(1)),
    "a2": ReadyKind("map.a", Upto(2)),
    "with a": KindWithSettings("map.a", Settings, make),
    "b": KindWithSettings("map.b", Settings, make),
    "other a": ReadyKind("alt.a", Upto(3)),
}
CODES = {"text": "text", "boolean": "boolean", "a": "map.a", "a2": "map.a"}
CODES |= {"with a": "map.a", "b": "map.b", "other a": "alt.a"}
SOURCE = "only our own kinds have a code without a source"


def look_at_kinds(built: object, kinds: tuple[object, ...], codes: object) -> bool:
    if type(built) is not Kinds or type(built.kinds) is not tuple:
        return False
    if len(built.kinds) != len(kinds):
        return False
    held = all(one is kind for one, kind in zip(built.kinds, kinds, strict=True))
    return held and apart(built.codes) == apart(codes)


def test_every_set_of_three_kinds() -> None:
    pool: dict[str, object] = {"text": TEXT, "boolean": BOOL, **POOL}
    pool["none"] = "no kind"
    wrong = []
    for labels in product(pool, repeat=3):
        kinds = tuple(pool[one] for one in labels)
        codes = [CODES[one] for one in labels if one != "none"]
        twice = next((c for at, c in enumerate(codes) if c in codes[:at]), None)
        # Which of two broken rules is told first isn't promised.
        expected = [f"DefinitionError: {twice}: must be there once"] if twice else []
        if "none" in labels:
            expected.append("DefinitionError: kinds: must be a tuple of kinds")
        answer = said(Kinds, kinds)
        if answer not in (expected or ["made"]):
            wrong.append((labels, answer))
        elif not expected:
            built = gives(Kinds, kinds)
            if not look_at_kinds(built, kinds, tuple(codes)):
                wrong.append((labels, built))
    assert not wrong, wrong[:3]


def test_a_set_of_five_has_all_five_codes() -> None:
    kinds = (POOL["a"], TEXT, POOL["b"], BOOL, POOL["other a"])
    built = gives(Kinds, kinds)
    codes = ("map.a", "text", "map.b", "boolean", "alt.a")
    assert look_at_kinds(built, kinds, codes)
    assert look_at_kinds(
        gives(Kinds, BUILT_IN),
        BUILT_IN,
        (
            "text",
            "integer",
            "decimal",
            "boolean",
            "date",
            "datetime",
            "uuid",
        ),
    )


def test_a_code_without_a_source_from_outside_in_every_place() -> None:
    wrong = []
    for place, code in product(range(3), ("text", "boolean", "other")):
        kinds: list[object] = [POOL["a"], POOL["b"], BUILT_IN[1]]
        kinds[place] = ReadyKind(code, Upto(1))
        answer = said(Kinds, tuple(kinds))
        if answer != f"DefinitionError: {code}: {SOURCE}":
            wrong.append((place, code, answer))
    assert not wrong, wrong


def test_every_code_and_every_bad_part_of_it() -> None:
    named = "must be ASCII letters, digits and _, starting with a letter"
    parts = "must be a name, or a source and a name"
    wrong = []
    for count, bad in product((1, 2, 3), (None, 0, 1, 2)):
        names = ["ab", "cd", "ef"][:count]
        if bad is not None and bad < count:
            names[bad] = "_x"
        code = ".".join(names)
        # Which of two broken rules is told first isn't promised.
        expected = [f"DefinitionError: {code}: {parts}"] if count == 3 else []
        if bad is not None and bad < count:
            expected.append(f"DefinitionError: _x: {named}")
        expected = expected or ["made"]
        ready = Upto(1)
        answers = (
            said(ReadyKind, code, ready),
            said(KindWithSettings, code, Settings, make),
        )
        wrong += [(code, answer) for answer in answers if answer not in expected]
        if expected == ["made"]:
            one = gives(ReadyKind, code, ready)
            two = gives(KindWithSettings, code, Settings, make)
            for kind in (one, two):
                if apart(kind.code) != apart(code):
                    wrong.append((code, kind.code))
            if one.ready is not ready or two.record is not Settings:
                wrong.append((code, "what was made"))
            if two.make is not make:
                wrong.append((code, "another maker"))
    assert not wrong, wrong[:3]


class Odd(Record):
    a: Declared[int] = field(IntegerField())
    b: Declared[str] = field(TextField(max_length=3))
    c: Declared[int] = field(IntegerField())


class First(Record):
    a: Declared[int] = field(Upto(1))
    b: Declared[str] = field(TextField(max_length=3))
    c: Declared[int] = field(IntegerField())


class Middle(Record):
    a: Declared[int] = field(IntegerField())
    b: Declared[int] = field(Upto(1))
    c: Declared[int] = field(IntegerField())


class Last(Record):
    a: Declared[int] = field(IntegerField())
    b: Declared[str] = field(TextField(max_length=3))
    c: Declared[int] = field(Upto(1))


def test_a_setting_of_another_kind_in_every_place() -> None:
    rule = "a setting must be of one of our own kinds"
    answers = [
        said(KindWithSettings, "map.p", record, make)
        for record in (Odd, First, Middle, Last)
    ]
    expected = ["made"]
    expected += [f"DefinitionError: {name}: {rule}" for name in "abc"]
    assert answers == expected


SAID = (
    {},
    {"highest": 2},
    {"highest": "x"},
    {"odd": 1},
    {"highest": "x", "odd": 1},
    {"highest": 2, "odd": 1, "new": 2},
    {"highest": None},
)


def rejected(*errors: object) -> object:
    return (Rejected, several(*errors))


def unknown(names: object) -> object:
    return rejected(*((UnknownField, apart(name)) for name in names))


def upto(highest: int) -> object:
    return (Upto, apart(highest))


def reckoned(said_: dict[str, object], most: int) -> object:
    """Give what a set of settings gets: the field, or every fault."""
    errors = []
    if "highest" in said_ and type(said_["highest"]) is not int:
        fault = IsNull if said_["highest"] is None else WrongType
        errors.append((Refused, apart("highest"), several((fault,))))
    errors += [(UnknownField, apart(name)) for name in said_ if name != "highest"]
    if errors:
        return rejected(*errors)
    highest = said_.get("highest", 1)
    if highest > most:
        return rejected((WrongSetting, apart("highest"), apart("is too high")))
    return upto(highest)


def test_every_thing_said_to_every_set_with_a_changing_host() -> None:
    first = Kinds((POOL["a"], POOL["b"], BOOL, TEXT, POOL["other a"]))
    second = Kinds((TEXT, POOL["a2"], POOL["b"]))
    wrong = []
    for most in (9, 1, 9, 1, 9):
        Host.most = most
        for given, null, kinds, code in product(
            SAID, (False, True), (first, second), ("map.b", "map.a", "map.c", "alt.a")
        ):
            if code == "map.a":
                highest = 1 if kinds is first else 2
                expected = unknown(given) if given else upto(highest)
            elif code == "map.b":
                expected = reckoned(given, most)
            elif code == "alt.a" and kinds is first:
                expected = unknown(given) if given else upto(3)
            else:
                expected = rejected((UnknownKind, apart(code)))
            if expected[0] is not Rejected:
                inside = (Nullable, expected) if null else expected
                expected = (Accepted, inside)
            answer = gives(kinds.build, code, given, null=null)
            if apart(answer) != expected:
                wrong.append((most, given, null, code, answer))
    Host.most = 9
    assert not wrong, wrong[:3]


def test_a_field_that_takes_null_is_refused_at_each_building() -> None:
    kinds = Kinds((POOL["b"],))
    refusal = "DefinitionError: map.b: null is chosen when the kind is used"
    wrong = []
    for null in (False, True, False, True, True, False):
        Host.null = null
        answer = said(kinds.build, "map.b", {})
        if answer != (refusal if null else "made"):
            wrong.append((null, answer))
    Host.null = False
    assert not wrong, wrong
    assert said(ReadyKind, "map.n", Nullable(Upto(1))) == (
        "DefinitionError: map.n: null is chosen when the kind is used"
    )


def setting(name: str, rule: str) -> object:
    return rejected((WrongSetting, apart(name), apart(rule)))


def test_what_is_no_dictionary_or_no_name_or_no_answer_to_null() -> None:
    kinds = Kinds(BUILT_IN)
    wrong = []
    named = setting("settings", "must be a dictionary of names")
    for given in (None, [], {1: 1}, {"a": 1, 2: 2}, {1: 1, "a": 2}):
        for code in ("boolean", "text", "nothing"):
            answer = gives(kinds.build, code, given)
            if apart(answer) != named:
                wrong.append((given, code, answer))
    for null in (0, 1, None, "true"):
        answer = gives(kinds.build, "boolean", {}, null=null)
        if apart(answer) != setting("null", "must be true or false"):
            wrong.append((null, answer))
    for code in (None, 1, b"text", ["text"]):
        answer = gives(kinds.build, code, {})
        if apart(answer) != rejected((UnknownKind, apart(""))):
            wrong.append((code, answer))
    for given, expected in (
        ({"max_length": 0}, setting("max_length", "must be 1 or more")),
        (
            {"max_length": 1, "min_length": 2},
            setting("max_length", "is below min_length"),
        ),
        (
            {"x": 1},
            rejected(
                (Refused, apart("max_length"), several((IsMissing,))),
                (UnknownField, apart("x")),
            ),
        ),
    ):
        answer = gives(kinds.build, "text", given)
        if apart(answer) != expected:
            wrong.append((given, answer))
    assert not wrong, wrong[:3]


@dataclass
class Thawed(FieldType[int, WrongType]):
    """A field that can change."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Listed(FieldType[list[int], WrongType]):
    """A field whose values can change."""

    @property
    @override
    def value_type(self) -> type[object]:
        return list

    @override
    def validate(self, value: object) -> Accepted[list[int]] | Rejected[WrongType]:
        return Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Misread(FieldType[int, WrongType]):
    """A field that is written as another type than its values have."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @property
    @override
    def written_type(self) -> type[object]:
        return str

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class TakesNull(FieldType[int, WrongType]):
    """A field that takes null by itself."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(1)


NULL_RULE = "null is chosen when the kind is used"
WRONG_THINGS = (
    (None, "must be a field"),
    (1, "must be a field"),
    ("text", "must be a field"),
    (Upto, "must be a field"),
    (Thawed(), "must be a field that can't change"),
    (Listed(), "must have values that can't change"),
    (Misread(), "must be written as its own type"),
    (TakesNull(), NULL_RULE),
    (Nullable(Upto(1)), NULL_RULE),
)


class Gives:
    """What the factory of the host returns at the moment."""

    thing: ClassVar[object] = None


def factory(_said: Settings) -> FieldType[int, WrongType]:
    return Gives.thing


def test_each_wrong_thing_from_a_factory_with_and_without_settings() -> None:
    kinds = Kinds((KindWithSettings("map.f", Settings, factory),))
    wrong = []
    for (thing, rule), given, null in product(
        WRONG_THINGS, ({}, {"highest": 2}), (False, True)
    ):
        words = f"DefinitionError: map.f: {rule}"
        Gives.thing = Upto(1)
        first = said(kinds.build, "map.f", given, null=null)
        Gives.thing = thing
        bad = partial(kinds.build, "map.f", given, null=null)
        answers = [said(bad), said(bad)]
        Gives.thing = Upto(1)
        answers.append(said(bad))
        Gives.thing = thing
        answers.append(said(bad))
        if [first, *answers] != ["made", words, words, "made", words]:
            wrong.append((thing, given, null, first, answers))
    Gives.thing = None
    assert not wrong, wrong[:3]


def test_kinds_and_their_faults_differ_in_one_part() -> None:
    told_apart(
        *twice(
            partial(ReadyKind, "map.a", Upto(1)),
            partial(ReadyKind, "map.ab", Upto(1)),
            partial(ReadyKind, "maps.a", Upto(1)),
            partial(ReadyKind, "map.a", Upto(2)),
        )
    )
    told_apart(
        *twice(
            partial(KindWithSettings, "map.a", Settings, make),
            partial(KindWithSettings, "map.ab", Settings, make),
            partial(KindWithSettings, "map.a", Odd, make),
            partial(KindWithSettings, "map.a", Settings, factory),
        )
    )
    one, two = POOL["a"], POOL["b"]
    told_apart(
        *twice(
            partial(Kinds, (one, two)),
            partial(Kinds, (one,)),
            partial(Kinds, (two, one)),
            partial(Kinds, (one, POOL["other a"])),
        )
    )
    told_apart(*twice(partial(UnknownKind, "a"), partial(UnknownKind, "ab")))
    told_apart(
        *twice(
            partial(WrongSetting, "a", "b"),
            partial(WrongSetting, "ab", "b"),
            partial(WrongSetting, "a", "bc"),
        )
    )


def test_codes_that_begin_alike_and_refusals_made_again() -> None:
    codes = ("map.a", "map.ab", "maps.a", "map.a_", "mapa.a")
    made_of = tuple(ReadyKind(code, Upto(at)) for at, code in enumerate(codes))
    wrong = []
    for order in (made_of, made_of[::-1]):
        answer = said(Kinds, order)
        if answer != "made":
            wrong.append(("in this order", answer))
    kinds = gives(Kinds, made_of)
    for at, code in enumerate(codes):
        if apart(gives(kinds.build, code, {})) != (Accepted, upto(at)):
            wrong.append((code, "another kind"))
    for code in ("map", "map.", "a", "map.abc", "ap.a", "text"):
        answer = gives(kinds.build, code, {})
        if apart(answer) != rejected((UnknownKind, apart(code))):
            wrong.append((code, answer))
    twice = (made_of[0], made_of[1], ReadyKind("map.a", Upto(5)))
    again(
        "DefinitionError: map.a: must be there once",
        partial(Kinds, twice),
        partial(Kinds, twice[:2]),
    )
    ready = Upto(1)
    again(
        f"DefinitionError: text: {SOURCE}",
        partial(Kinds, (ReadyKind("text", ready),)),
        partial(Kinds, (made_of[0],)),
    )
    named = "must be ASCII letters, digits and _, starting with a letter"
    again(
        f"DefinitionError: _a: {named}",
        partial(ReadyKind, "map._a", ready),
        partial(ReadyKind, "map.a", ready),
    )
    taken = Nullable(ready)
    again(
        f"DefinitionError: map.n: {NULL_RULE}",
        partial(ReadyKind, "map.n", taken),
        partial(ReadyKind, "map.n", ready),
    )
    again(
        "DefinitionError: a: a setting must be of one of our own kinds",
        partial(KindWithSettings, "map.p", First, make),
        partial(KindWithSettings, "map.p", Odd, make),
    )
    texts = Kinds(BUILT_IN)
    for _ in range(3):
        answer = gives(texts.build, "text", {"max_length": 0})
        if apart(answer) != setting("max_length", "must be 1 or more"):
            wrong.append(("settings", answer))
    assert not wrong, wrong[:3]


def test_settings_and_codes_that_begin_alike() -> None:
    texts = Kinds(BUILT_IN)
    wrong = []
    for name in ("max_lengths", "max_lengt", "min_lengths"):
        answer = gives(texts.build, "text", {"max_length": 3, name: 1})
        if apart(answer) != rejected((UnknownField, apart(name))):
            wrong.append((name, answer))
    for code in ("texts", "tex", "integers"):
        words = (
            f"DefinitionError: {code}: only our own kinds have a code without a source"
        )
        again(
            words,
            partial(Kinds, (ReadyKind(code, Upto(1)),)),
            partial(Kinds, (ReadyKind("map.a", Upto(1)),)),
        )
    assert not wrong, wrong[:3]


def test_case_tells_codes_and_settings_apart() -> None:
    one, two = ReadyKind("map.a", Upto(1)), ReadyKind("map.A", Upto(2))
    kinds = gives(Kinds, (one, two))
    assert apart(gives(kinds.build, "map.A", {})) == (Accepted, upto(2))
    for code in ("MAP.a", "Map.A"):
        assert apart(gives(kinds.build, code, {})) == rejected(
            (UnknownKind, apart(code))
        )
    texts = Kinds(BUILT_IN)
    for name in ("Max_length", "MAX_LENGTH"):
        answer = gives(texts.build, "text", {"max_length": 3, name: 1})
        assert apart(answer) == rejected((UnknownField, apart(name))), answer
    for code in ("Text", "TEXT"):
        again(
            f"DefinitionError: {code}: only our own kinds have a code without a source",
            partial(Kinds, (ReadyKind(code, Upto(1)),)),
            partial(Kinds, (one,)),
        )


def test_every_zero_that_data_can_say() -> None:
    texts = Kinds(BUILT_IN)
    for name in ("max_length", "min_length"):
        answer = gives(texts.build, "text", {"max_length": 3, name: 0})
        assert apart(answer) == setting(name, "must be 1 or more"), answer
    zero = Decimal(0)
    cases = (
        ("integer", {"minimum": 0}, 0, -1, (TooSmall, apart(0))),
        ("integer", {"maximum": 0}, 0, 1, (TooLarge, apart(0))),
        ("decimal", {"minimum": zero}, zero, Decimal(-1), (TooSmall, apart(zero))),
        ("decimal", {"maximum": zero}, zero, Decimal(1), (TooLarge, apart(zero))),
    )
    for code, said_, fits, breaks, fault in cases:
        given = dict(said_)
        if code == "decimal":
            given |= {"max_digits": 3, "decimal_places": 0}
        built = gives(texts.build, code, given)
        assert apart(built)[0] is Accepted, built
        assert apart(gives(built.value.validate, fits)) == (Accepted, apart(fits))
        answer = gives(built.value.validate, breaks)
        assert apart(answer) == (Rejected, several(fault)), (code, said_, answer)
    for bad in (0, "", False, ()):
        answer = gives(texts.build, "boolean", bad)
        assert apart(answer) == setting("settings", "must be a dictionary of names")
    for bad in (0, "", (), None):
        answer = gives(texts.build, "boolean", {}, null=bad)
        assert apart(answer) == setting("null", "must be true or false"), bad
    for bad in (0, False, (), None):
        answer = gives(texts.build, bad, {})
        assert apart(answer) == rejected((UnknownKind, apart(""))), bad


@dataclass(frozen=True)
class LookingInteger(IntegerField):
    """Another author's field of the name of one of our own."""


LookingInteger.__name__ = "IntegerField"


def test_classes_that_only_have_the_name_of_a_kind() -> None:
    class Settings_(Record):
        a: Declared[int] = field(LookingInteger())

    again(
        "DefinitionError: a: a setting must be of one of our own kinds",
        partial(KindWithSettings, "map.p", Settings_, make),
        partial(ReadyKind, "map.a", Upto(1)),
    )
    for other in (ReadyKind("boolean", BooleanField()), ReadyKind("uuid", UuidField())):
        rule = "only our own kinds have a code without a source"
        again(
            f"DefinitionError: {other.code}: {rule}",
            partial(Kinds, (other,)),
            partial(Kinds, BUILT_IN),
        )
    for bad in (0, "", False, (), None, Upto(1)):
        words = "DefinitionError: map.p: must have a record of settings"
        again(
            words,
            partial(KindWithSettings, "map.p", bad, make),
            partial(ReadyKind, "map.a", Upto(1)),
        )
        if bad is not None and not callable(bad):
            words = "DefinitionError: map.p: must be made by a function"
            again(
                words,
                partial(KindWithSettings, "map.p", Settings, bad),
                partial(ReadyKind, "map.a", Upto(1)),
            )
    words = "DefinitionError: map.p: must be made by a function"
    again(
        words,
        partial(KindWithSettings, "map.p", Settings, None),
        partial(ReadyKind, "map.a", Upto(1)),
    )


def test_classes_that_only_look_like_python_in_data() -> None:
    texts = Kinds(BUILT_IN)
    given = namesake(dict)({"max_length": 3})
    for bad in (given, {namesake(str)("max_length"): 3}):
        answer = gives(texts.build, "text", bad)
        assert apart(answer) == setting("settings", "must be a dictionary of names")
    for null in (authored("bool")(), namesake(int)(0)):
        answer = gives(texts.build, "boolean", {}, null=null)
        assert apart(answer) == setting("null", "must be true or false")
    answer = gives(texts.build, namesake(str)("boolean"), {})
    assert apart(answer) == rejected((UnknownKind, apart("")))
    one = ReadyKind("map.a", Upto(1))
    good = partial(Kinds, (one,))
    again(
        "DefinitionError: kinds: must be a tuple of kinds",
        partial(Kinds, namesake(tuple)((one,))),
        good,
    )

    @dataclass(frozen=True)
    class Look(Nullable[int, object]):
        pass

    Look.__name__ = "Nullable"

    class Wrapping(Record):
        a: Declared[int | None] = field(Look(IntegerField()))

    again(
        "DefinitionError: a: a setting must be of one of our own kinds",
        partial(KindWithSettings, "map.p", Wrapping, make),
        partial(ReadyKind, "map.a", Upto(1)),
    )


def test_a_code_of_another_class_than_text() -> None:
    code = namesake(str)("map.a")
    again(
        "DefinitionError: map.a: must be a name, or a source and a name",
        partial(ReadyKind, code, Upto(1)),
        partial(ReadyKind, "map.a", Upto(1)),
    )


def _fails(_said: Settings) -> FieldType[int, WrongType]:
    msg = "the maker failed"
    raise RuntimeError(msg)


def test_what_stands_on_each_side_of_each_condition_of_a_kind() -> None:
    one = ReadyKind("map.a", Upto(1))
    good = partial(Kinds, (one,))
    for bad in (0, "", None, ()):
        again(
            "DefinitionError: kinds: must be a tuple of kinds",
            partial(Kinds, (one, bad)),
            good,
        )
    answer = gives(one.build, {"": 1}, null=False)
    assert apart(answer) == rejected((UnknownField, apart("")))
    words = "DefinitionError: map.p: must have a record of settings"
    for bad in (int, object, Upto):
        again(words, partial(KindWithSettings, "map.p", bad, make), good)
    failing = gives(Kinds, (KindWithSettings("map.f", Settings, _fails),))
    again(
        "RuntimeError: the maker failed",
        partial(failing.build, "map.f", {}),
        good,
    )
