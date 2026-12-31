"""Every small set of kinds and everything data may say to one.

The expected answers follow the K05.1c paper: a code once, one of our own without a
source; an unknown code, a wrong setting, or what the kind itself refuses.
"""

from dataclasses import dataclass
from itertools import product
from typing import ClassVar, final, override

from fixed import gives, said

from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import BUILT_IN, Kind, Kinds, KindWithSettings, ReadyKind
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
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


def test_every_set_of_three_kinds() -> None:
    pool: dict[str, object] = {"text": TEXT, "boolean": BOOL, **POOL}
    pool["none"] = "no kind"
    wrong = []
    for labels in product(pool, repeat=3):
        kinds = tuple(pool[one] for one in labels)
        if "none" in labels:
            expected = ["DefinitionError: kinds: must be a tuple of kinds"]
        else:
            codes = [CODES[one] for one in labels]
            twice = next((c for at, c in enumerate(codes) if c in codes[:at]), None)
            expected = (
                [f"DefinitionError: {twice}: must be there once"] if twice else []
            )
        answer = said(Kinds, kinds)
        if answer != (expected[0] if expected else "made"):
            wrong.append((labels, answer))
        elif not expected:
            built = gives(Kinds, kinds)
            if built.codes != tuple(CODES[one] for one in labels):
                wrong.append((labels, built.codes))
    assert not wrong, wrong[:3]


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


SAID = ({}, {"highest": 2}, {"highest": "x"}, {"odd": 1}, {"highest": 2, "odd": 1})


def reckoned(said_: dict[str, object], most: int) -> object:
    errors = []
    if "highest" in said_ and type(said_["highest"]) is not int:
        errors.append(("highest", "WrongType"))
    errors += [(name, "UnknownField") for name in said_ if name != "highest"]
    if errors:
        return errors
    highest = said_.get("highest", 1)
    return [("highest", "WrongSetting")] if highest > most else Upto(highest)


def seen(answer: object) -> object:
    if isinstance(answer, Accepted):
        return answer.value
    found = []
    for one in answer.errors:
        kind = type(one).__name__
        if kind == "Refused":
            found.append((one.name, type(one.errors[0]).__name__))
        elif kind == "UnknownField":
            found.append((one.name, kind))
        elif kind == "UnknownKind":
            found.append((one.code, kind))
        else:
            found.append((one.setting, kind))
    return found


def test_every_thing_said_to_every_set_with_a_changing_host() -> None:
    first = Kinds((POOL["a"], POOL["b"], BOOL, TEXT, POOL["other a"]))
    second = Kinds((TEXT, POOL["a2"], POOL["b"]))
    wrong = []
    for most in (9, 1, 9, 1, 9):
        Host.most = most
        for given, null, kinds, code in product(
            SAID, (False, True), (first, second), ("map.b", "map.a", "map.c", "alt.a")
        ):
            expected: object = [("", "UnknownKind")]
            if code == "map.a":
                highest = 1 if kinds is first else 2
                expected = (
                    [(n, "UnknownField") for n in given] if given else Upto(highest)
                )
            elif code == "map.b":
                expected = reckoned(given, most)
            elif code == "alt.a" and kinds is first:
                expected = [(n, "UnknownField") for n in given] if given else Upto(3)
            else:
                expected = [(code, "UnknownKind")]
            if not isinstance(expected, list) and null:
                expected = Nullable(expected)
            answer = gives(kinds.build, code, given, null=null)
            found = seen(answer)
            if found != expected:
                wrong.append((most, given, null, code, found))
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


def test_what_is_no_dictionary_or_no_name_or_no_answer_to_null() -> None:
    kinds = Kinds(BUILT_IN)
    named = [("settings", "WrongSetting")]
    wrong = []
    for given in (None, [], {1: 1}, {"a": 1, 2: 2}, {1: 1, "a": 2}):
        for code in ("boolean", "text", "nothing"):
            found = seen(gives(kinds.build, code, given))
            if found != named:
                wrong.append((given, code, found))
    for null in (0, 1, None, "true"):
        found = seen(gives(kinds.build, "boolean", {}, null=null))
        if found != [("null", "WrongSetting")]:
            wrong.append((null, found))
    for code in (None, 1, b"text", ["text"]):
        answer = gives(kinds.build, code, {})
        if [(type(e).__name__, e.code) for e in answer.errors] != [("UnknownKind", "")]:
            wrong.append((code, answer))
    assert not wrong, wrong[:3]
