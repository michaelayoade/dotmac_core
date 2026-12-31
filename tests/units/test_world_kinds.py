"""Every small set of kinds and everything data may say to one.

The expected answers follow the K05.1c paper: a code once, one of our own without a
source; an unknown code, a wrong setting, or what the kind itself refuses.
"""

from dataclasses import dataclass
from itertools import product
from typing import ClassVar, final, override

from apart import apart, several
from fixed import gives, said

from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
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
        if count == 3:
            expected = f"DefinitionError: {code}: {parts}"
        elif bad is not None and bad < count:
            expected = f"DefinitionError: _x: {named}"
        else:
            expected = "made"
        ready = Upto(1)
        answers = (
            said(ReadyKind, code, ready),
            said(KindWithSettings, code, Settings, make),
        )
        wrong += [(code, answer) for answer in answers if answer != expected]
        if expected == "made":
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
