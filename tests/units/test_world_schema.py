"""Every small schema and record: what may be declared, and what values get.

The expected answers are worked out from the K04, K05 and K05.1b papers: a kind is
a small table of what it says to each choice, a wrong definition names its field.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from decimal import Decimal
from functools import cache, partial
from itertools import permutations, product
from operator import getitem, le, ne
from types import GenericAlias
from typing import ClassVar, cast, final, override
from weakref import proxy

from apart import NOTHINGS, apart, authored, gives, namesake, said, several, twice
from fixed import again, read, told_apart
from fixed import gives as once

from dotmac_core.boolean_field import BooleanField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    WrongType,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import Member, Record, Refused, Schema, UnknownField, schema_of
from dotmac_core.text_field import TextField, TooLong
from dotmac_core.unchangeable import Said
from dotmac_core.values import Holder, Value, Values


@final
@dataclass(frozen=True, slots=True)
class TripleField(FieldType[tuple[int, int, int], Absence]):
    """Three whole numbers."""

    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[int, int, int]] | Rejected[Absence]:
        match value:
            case (int(first), int(second), int(third)):
                return Accepted((first, second, third))
        return absence(value)


@final
@dataclass(frozen=True, slots=True)
class LimitedField(FieldType[int, WrongType]):
    """Whole numbers up to what the host says at the moment."""

    most: ClassVar[int] = 9

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        if type(value) is int and value <= LimitedField.most:
            return Accepted(value)
        return Rejected((WrongType(),))


# A field is (kind, null, default), and the choices of a value are these.
@cache
def the_kinds() -> object:
    return {
        "int": (IntegerField(maximum=9), 5, 50, "IsNull"),
        "text": (TextField(max_length=3), "ab", "abcd", "IsNull"),
        "flag": (Nullable(BooleanField()), True, 1, None),
    }


DEFAULTS = {"int": 2, "flag": None}
CHOICES = ("missing", "null", "good", "wrong")
#: What the field says to its wrong value: the class and each part of it.
BAD = {
    "int": (TooLarge, apart(9)),
    "text": (TooLong, apart(3), apart(4)),
    "flag": (WrongType,),
}


@cache
def small_class() -> type:
    class Small(Record):
        int_: Declared[int] = field(IntegerField(maximum=9), default=2)
        text: Declared[str] = field(TextField(max_length=3))
        flag: Declared[bool | None] = field(Nullable(BooleanField()), default=None)

    return Small


@cache
def twin_class() -> type:
    class Twin(Record):
        int_: Declared[int] = field(IntegerField(maximum=9), default=2)
        text: Declared[str] = field(TextField(max_length=3))
        flag: Declared[bool | None] = field(Nullable(BooleanField()), default=None)

    return Twin


NAMES = {"int": "int_", "text": "text", "flag": "flag"}


def choice(kind: str, what: str) -> object:
    KINDS = gives(the_kinds)  # noqa: N806
    return {"missing": MISSING, "null": None, "good": KINDS[kind][1]}.get(
        what, KINDS[kind][2]
    )


def reckoned(kind: str, what: str) -> tuple[object, object]:
    """Give the value and None if it is taken, else the fault that is said."""
    KINDS = gives(the_kinds)  # noqa: N806
    _, good, _, null = KINDS[kind]
    if what == "missing":
        if kind not in DEFAULTS:
            return None, (IsMissing,)
        return DEFAULTS[kind], None
    if what == "null":
        if null is None:
            return None, None
        return None, (IsNull,)
    return (good, None) if what == "good" else (None, BAD[kind])


def fault_of(name: str, fault: object) -> object:
    if fault == "UnknownField":
        return (UnknownField, apart(name))
    return (Refused, apart(name), several(fault))


def inputs() -> Iterator[tuple[tuple[str, ...], tuple[str, ...]]]:
    for choices in product(CHOICES, repeat=3):
        for unknown in ((), ("odd",), ("odd", "new")):
            yield choices, unknown


def given(choices: tuple[str, ...], unknown: tuple[str, ...]) -> dict[str, object]:
    KINDS = gives(the_kinds)  # noqa: N806
    pairs = list(zip(KINDS, choices, strict=True))
    found = dict.fromkeys(unknown[:1], 0)
    found |= {NAMES[k]: choice(k, w) for k, w in reversed(pairs) if w != "missing"}
    return found | dict.fromkeys(unknown[1:], 0)


def test_every_set_of_values_of_a_schema_and_a_record() -> None:
    Small = gives(small_class)  # noqa: N806
    KINDS = gives(the_kinds)  # noqa: N806
    wrong = []
    schema = Small.__schema__
    assert schema is not None
    for choices, unknown in inputs():
        data = given(choices, unknown)
        told = [
            (NAMES[k], *reckoned(k, w), w) for k, w in zip(KINDS, choices, strict=True)
        ]
        faults = [(name, fault) for name, _, fault, _ in told if fault]
        faults += [(name, "UnknownField") for name in unknown]
        answer = once(schema.validate, data)
        if faults:
            listed = ", ".join(f"{name} {kind_name(fault)}" for name, fault in faults)
            all_of = several(*(fault_of(name, fault) for name, fault in faults))
            words = said(Small, **data)
            if apart(answer) != (Rejected, all_of):
                wrong.append((choices, unknown, answer))
            elif words != f"RecordError: Small: {listed}":
                wrong.append((choices, unknown, words))
            else:
                again = once(record_from, Small, data)
                if apart(again) != (Rejected, all_of):
                    wrong.append((choices, unknown, again))
        else:
            values = [(name, one, what != "missing") for name, one, _, what in told]
            items = several(
                *((Value, apart(n), apart(v), apart(g)) for n, v, g in values)
            )
            record = once(Small, **data)
            held = [(n, getattr(record, n)) for n, _, _ in values]
            if apart(answer) != (Accepted, (Values, items)):
                wrong.append((choices, unknown, answer))
            elif (
                type(record) is not Small
                or apart(once(values_of, record)) != (Values, items)
                or [apart(v) for _, v in held] != [apart(v) for _, v, _ in values]
            ):
                wrong.append((choices, unknown, record))
    assert not wrong, wrong[:3]


def kind_name(fault: object) -> str:
    return "UnknownField" if fault == "UnknownField" else fault[0].__name__


def test_two_records_and_what_they_are_equal_to() -> None:
    Small = gives(small_class)  # noqa: N806
    Twin = gives(twin_class)  # noqa: N806
    wrong = []
    values = [(1, "ab", True), (3, "ab", True), (1, "c", True), (1, "ab", False)]
    rows = [(cls, one) for cls in (Small, Twin) for one in values]
    for (cls, one), (other_cls, other) in product(rows, repeat=2):
        first = gives(cls, int_=one[0], text=one[1], flag=one[2])
        second = gives(other_cls, text=other[1], flag=other[2], int_=other[0])
        same = cls is other_cls and one == other
        if (first == second) is not same or (
            gives(hash, first) == gives(hash, second)
        ) < same:
            wrong.append((cls.__name__, one, other_cls.__name__, other))
    assert not wrong, wrong[:3]
    claim = gives(repr, Small(text="ab"))
    assert claim == "Small(int_, text, flag)"
    assert Small(text="ab", int_=2) == Small(text="ab")


# What may stand in the place of one of three declarations, and what is said.
GOOD = "{0}: Declared[str] = field(TextField(max_length=3))"
WRITTEN = "must have its type written as"
FAULTS = {
    "a value": ("{0}: Declared[str] = 'a'", "must be declared with field(...)"),
    "nothing": ("{0}: Declared[str]", "must be declared with field(...)"),
    "prepared": (
        "{0}: Declared[str] = PREPARED",
        "must be made by field(...) in this class itself",
    ),
    "twice": (
        (
            "{0}: Declared[str] = field(TextField(max_length=3))\n"
            "    other: Declared[str] = {0}"
        ),
        "must not be used a second time",
    ),
    "wider": (
        "{0}: Declared[str | None] = field(TextField(max_length=3))",
        f"{WRITTEN} Declared[str]",
    ),
    "other": (
        "{0}: Declared[int] = field(TextField(max_length=3))",
        f"{WRITTEN} Declared[str]",
    ),
    "bare": (
        "{0}: str = field(TextField(max_length=3))",
        f"{WRITTEN} Declared[str]",
    ),
    "no none": (
        "{0}: Declared[str] = field(Nullable(TextField(max_length=3)))",
        f"{WRITTEN} Declared[str | None]",
    ),
}
for _place in range(3):
    for _null in (True, False):
        _parts = ["int", "int", "int"]
        _parts[_place] = "str"
        _said = f"tuple[{', '.join(_parts)}]"
        _kind = "Nullable(TripleField())" if _null else "TripleField()"
        _declared = f"{_said} | None" if _null else _said
        _right = "tuple[int, int, int] | None" if _null else "tuple[int, int, int]"
        FAULTS[f"pair {_place} {_null}"] = (
            f"{{0}}: Declared[{_declared}] = field({_kind})",
            f"{WRITTEN} Declared[{_right}]",
        )


def define(lines: list[str]) -> str:
    """Make a record class from the lines of its body; say what came out."""
    prepared = gives(field, gives(TextField, max_length=3))
    space = dict(globals(), PREPARED=prepared)
    gives(exec, body([GOOD.format(name) for name in "abc"]), space)
    return said(exec, body(lines), space)


def body(lines: list[str]) -> str:
    return "\n    ".join(["class Made(Record):", *lines])


def made_of(names: str) -> None:
    """Look at all of a class that was made, member by member."""
    space = dict(globals())
    gives(exec, body([GOOD.format(name) for name in names]), space)
    schema = space["Made"].__schema__
    assert type(schema) is Schema
    assert apart(schema.name) == apart("Made")
    text = (TextField, apart(3), apart(1))
    #: The part of D-125: what the kind said, which the member keeps.
    kept = (Said, apart(str), apart(str), text, (bool, "False"))
    expected = [
        (Member, apart(name), text, apart(MISSING), apart(""), kept) for name in names
    ]
    assert [apart(member) for member in schema.members] == expected


def test_every_wrong_declaration_in_every_place() -> None:
    wrong = []
    for place, (label, (line, rule)) in product(range(3), FAULTS.items()):
        lines = [GOOD.format(name) for name in ("a", "b", "c")]
        name = "abc"[place]
        lines[place] = line.format(name)
        named = "other" if label == "twice" else name
        answer = define(lines)
        if answer != f"DefinitionError: {named}: {rule}":
            wrong.append((place, label, answer))
    for place in range(3):
        lines = [GOOD.format(name) for name in ("a", "b", "c")]
        lines.insert(place, "PREPARED = 1")
        answer = define(lines)
        expected = "DefinitionError: PREPARED: must be declared with field(...)"
        if answer != expected:
            wrong.append((place, "stray", answer))
    made_of("abc")
    made_of("cab")
    assert not wrong, wrong[:3]
    assert define(["pass"]) == "DefinitionError: Made: must have a field"


def test_every_wrong_set_of_members() -> None:
    wrong = []
    kind = gives(TextField, max_length=3)
    for names in product("abc", repeat=3):
        members = tuple(gives(Member, name, kind) for name in names)
        repeated = next((n for at, n in enumerate(names) if n in names[:at]), None)
        expected = (
            f"DefinitionError: {repeated}: must be there once" if repeated else "made"
        )
        answer = said(Schema, "Made", members)
        if answer != expected:
            wrong.append((names, answer))
        elif not repeated:
            schema = gives(Schema, "Made", members)
            kept = type(schema.members) is tuple and len(schema.members) == 3
            kept = kept and all(
                a is b for a, b in zip(schema.members, members, strict=True)
            )
            if apart(schema.name) != apart("Made") or not kept:
                wrong.append((names, "what was made"))
    for place in range(3):
        members = [gives(Member, name, kind) for name in "abc"]
        members[place] = "no member"
        answer = said(Schema, "Made", tuple(members))
        if answer != "DefinitionError: Made: must have a tuple of members":
            wrong.append((place, answer))
    assert not wrong, wrong[:3]
    claim = said(Schema, "Made", ())
    assert claim == "DefinitionError: Made: must have a field"


def test_fields_of_two_authors_stay_apart() -> None:  # noqa: C901  # one world
    text, one, two = (
        gives(TextField, max_length=3),
        gives(IntegerField),
        gives(IntegerField),
    )
    flag = gives(BooleanField)
    base = gives(Schema, "Made", (gives(Member, "a", text),))
    hr = gives(Schema, "Hr", (gives(Member, "a", one), gives(Member, "b", two)))
    custom = gives(Schema, "Custom", (gives(Member, "a", flag),))
    #: What each was made of, written down by the test.
    declared = {"": (("a", text),), "hr": (("a", one), ("b", two))}
    declared["custom"] = (("a", flag),)
    wrong = []
    for order in permutations((("hr", hr), ("custom", custom))):
        full = base
        for source, more in order:
            full = gives(full.extended, source, more)
        sources = ("", *(source for source, _ in order))
        expected = [
            (name, source, kind)
            for source in sources
            for name, kind in declared[source]
        ]
        if type(full) is not Schema or apart(full.name) != apart("Made"):
            wrong.append((order[0][0], "what was made"))
        if len(full.members) != len(expected):
            wrong.append((order[0][0], "how many"))
        for member, (name, source, kind) in zip(full.members, expected, strict=False):
            if (
                type(member) is not Member
                or apart(member.name) != apart(name)
                or apart(member.source) != apart(source)
                or member.field is not kind
                or member.default is not MISSING
            ):
                wrong.append((order[0][0], name, source))
        for source in sources:
            part = gives(full.part, source)
            found = [
                (type(m), apart(m.name), apart(m.source), m.field, m.default)
                for m in part
            ]
            if type(part) is not tuple or found != [
                (Member, apart(name), apart(""), kind, MISSING)
                for name, kind in declared[source]
            ]:
                wrong.append((order[0][0], source, part))
        for source, _ in order:
            answer = said(full.extended, source, custom)
            if answer != f"DefinitionError: {source}: is already a source":
                wrong.append((source, answer))
        answer = said(base.extended, "hr", full)
        if answer != "DefinitionError: hr: must not have sources itself":
            wrong.append(("nested", answer))
    assert not wrong, wrong


def test_a_default_is_judged_each_time() -> None:
    member = gives(Member, "a", LimitedField(), default=7)
    wrong = []
    for most in (9, 5, 9, 5, 7, 6, 7):
        LimitedField.most = 9
        other = gives(Member, "a", LimitedField(), default=5)
        LimitedField.most = most
        for one, default in ((member, 7), (other, 5)):
            answer = gives(one.validate, MISSING)
            expected = (
                (Accepted, apart(default))
                if gives(le, default, most)
                else (Rejected, several((WrongType,)))
            )
            if apart(answer) != expected:
                wrong.append((most, default, answer))
    LimitedField.most = 9
    assert not wrong, wrong


def test_members_schemas_and_faults_differ_in_one_part() -> None:
    text = gives(TextField, max_length=3)
    wider = gives(TextField, max_length=4)
    one = partial(Member, "a", text, default="x", source="hr")
    told_apart(
        *gives(
            twice,
            one,
            partial(Member, "ab", text, default="x", source="hr"),
            partial(Member, "a", wider, default="x", source="hr"),
            partial(Member, "a", text, default="y", source="hr"),
            partial(Member, "a", text, source="hr"),
            partial(Member, "a", text, default="x", source="hrplus"),
            partial(Member, "a", text, default="x"),
        )
    )
    members = (gives(Member, "a", text), gives(Member, "ab", text))
    told_apart(
        *gives(
            twice,
            partial(Schema, "Made", members),
            partial(Schema, "Made2", members),
            partial(Schema, "Made", gives(getitem, members, slice(1))),
            partial(Schema, "Made", gives(getitem, members, slice(None, None, -1))),
            partial(
                Schema, "Made", (gives(getitem, members, 0), gives(Member, "ab", wider))
            ),
        )
    )
    told_apart(
        *gives(
            twice,
            partial(Refused, "a", (gives(WrongType),)),
            partial(Refused, "ab", (gives(WrongType),)),
            partial(Refused, "a", (gives(IsNull),)),
            partial(Refused, "a", ()),
        )
    )
    told_apart(
        *gives(
            twice,
            partial(UnknownField, "a"),
            partial(UnknownField, "ab"),
            partial(Refused, "a", ()),
        )
    )


def test_names_that_begin_alike_and_refusals_made_again() -> None:
    text = gives(TextField, max_length=3)
    part = gives(Schema, "Part", (gives(Member, "a", text), gives(Member, "ab", text)))
    full = gives(gives(part.extended, "hr", part).extended, "hrplus", part)
    wrong = []
    for source, count in (("", 2), ("hr", 2), ("hrplus", 2), ("h", 0), ("hrp", 0)):
        if len(gives(full.part, source)) != count:
            wrong.append((source, "members"))
    wrong += [
        (source, "is free")
        for source in ("h", "hrp", "hrpluss")
        if said(full.extended, source, part) != "made"
    ]
    for source in ("hr", "hrplus"):
        words = f"DefinitionError: {source}: is already a source"
        again(
            words,
            partial(full.extended, source, part),
            partial(full.extended, "other", part),
        )
    given = {"a": "x", "ab": "y", "hr.a": "x", "hr.ab": "y"}
    given |= {"hrplus.a": "x", "hrplus.ab": "y"}
    for name in ("", "abc", "b", "hr.", "hr.abc", "h.a", "hrp.a", "hrplusx.a"):
        answer = gives(full.validate, given | {name: "z"})
        if apart(answer) != (Rejected, several((UnknownField, apart(name)))):
            wrong.append((name, answer))
    twice = (
        gives(Member, "a", text),
        gives(Member, "ab", text),
        gives(Member, "a", text),
    )
    again(
        "DefinitionError: a: must be there once",
        partial(Schema, "Made", twice),
        partial(Schema, "Made", gives(getitem, twice, slice(2))),
    )
    again(
        "DefinitionError: Made: must have a field",
        partial(Schema, "Made", ()),
        partial(Schema, "Made", gives(getitem, twice, slice(2))),
    )
    again(
        "DefinitionError: a: the default must be a value that the field accepts",
        partial(Member, "a", text, default="long"),
        partial(Member, "a", text, default="x"),
    )
    lines = [GOOD.format(name) for name in ("a", "ab")]
    lines.append("other: Declared[str] = 'a'")
    words = "DefinitionError: other: must be declared with field(...)"
    answers = [define(one) for one in (lines, lines, lines[:2], lines)]
    if answers != [words, words, "made", words]:
        wrong.append(answers)
    assert not wrong, wrong[:3]


#: Whether the value was given.
GIVEN = True
TWINS = (
    ("point", "Point"),
    ("crm.point", "crm.Point"),
    ("hr.two", "hr.Two"),
    ("point", "points"),
    ("crm.point", "crm.points"),
    ("hr.two", "hr.twos"),
)


def two_fields(key: str, most: int = 3) -> Schema:
    """Make a schema of one field with that key, its own or from a source."""
    source, _, name = key.rpartition(".")
    one = gives(Member, name, gives(TextField, max_length=most), source=source)
    return gives(Schema, "Made", (one,))


def test_keys_that_begin_alike_are_two_keys() -> None:
    text = gives(TextField, max_length=3)
    wrong = []
    for short, long in TWINS:
        source = short.rpartition(".")[0]
        for first, second in permutations((short, long)):
            members = tuple(
                gives(Member, key.rpartition(".")[2], text, source=source)
                for key in (first, second)
            )
            if said(Schema, "Made", members) != "made":
                wrong.append((first, second, "two keys"))
                continue
            schema = gives(Schema, "Made", members)
            answer = gives(schema.validate, {first: "x", second: "y"})
            held = (
                Values,
                several(
                    (Value, apart(first), apart("x"), apart(GIVEN)),
                    (Value, apart(second), apart("y"), apart(GIVEN)),
                ),
            )
            if apart(answer) != (Accepted, held):
                wrong.append((first, second, answer))
        for one, other in permutations((short, long)):
            answer = gives(two_fields(one).validate, {other: "x"})
            faults = several(
                (Refused, apart(one), several((IsMissing,))),
                (UnknownField, apart(other)),
            )
            if apart(answer) != (Rejected, faults):
                wrong.append((one, other, answer))
    assert not wrong, wrong[:3]


def test_a_source_that_is_no_name_is_refused() -> None:
    name = "must be ASCII letters, digits and _, starting with a letter"
    text = gives(TextField, max_length=3)
    wrong = []
    for bad in ("_x", "a.b", " "):
        again(
            f"DefinitionError: {bad}: {name}",
            partial(Member, "a", text, source=bad),
            partial(Member, "a", text, source="hr"),
        )
    assert not wrong, wrong


def test_names_of_a_class_body_that_begin_alike() -> None:
    wrong = []
    declared = "must be declared with field(...)"
    one, two = GOOD.format("ab"), "a = field(TextField(max_length=3))"
    cases = [
        # Written without a field, though a longer name has one.
        ([one, "a: Declared[str]"], f"DefinitionError: a: {declared}"),
        # A field without its type, though a longer name has one.
        (
            [two, one],
            "DefinitionError: a: must have its type written as Declared[str]",
        ),
        (['"""Text."""', "_: Declared[str]"], f"DefinitionError: _: {declared}"),
        (["__doc__x__ = 1", one], f"DefinitionError: __doc__x__: {declared}"),
        (["__module__x__ = 1", one], f"DefinitionError: __module__x__: {declared}"),
    ]
    for lines, words in cases:
        answers = [define(x) for x in (lines, lines, [one], lines)]
        if answers != [words, words, "made", words]:
            wrong.append((lines, answers))
    for written, fits in (
        ("Declared[str]", True),
        ("x.Declared[str]", True),
        ("NotDeclared[str]", False),
        ("Declareds[str]", False),
        ("Declare[str]", False),
        ("declared[str]", False),
        ("DECLARED[str]", False),
        ("Declared[str]x", False),
    ):
        answer = define([f"a: '{written}' = field(TextField(max_length=3))"])
        rule = "a: must have its type written as Declared[str]"
        if answer != ("made" if fits else f"DefinitionError: {rule}"):
            wrong.append((written, answer))
    for first, second in (*permutations(("point", "points")), ("point", "Point")):
        answer = define([GOOD.format(first), GOOD.format(second)])
        if answer != "made":
            wrong.append((first, second, answer))
    assert not wrong, wrong[:3]


def test_the_name_of_a_schema_that_begins_alike() -> None:
    def declared_made() -> type:
        class Made(Record):
            a: Declared[str] = field(gives(TextField, max_length=3))

        return Made

    Made = gives(declared_made)  # noqa: N806

    wrong = []
    own = (gives(Member, "a", gives(TextField, max_length=3)),)
    good = partial(record_from, Made, {"a": "x"}, gives(Schema, "Made", own))
    for name in ("Mad", "Mades", "made", "MADE"):
        words = f"DefinitionError: {name}: must be the schema of Made, extended"
        bad = partial(record_from, Made, {"a": "x"}, gives(Schema, name, own))
        again(words, bad, good)
    assert not wrong, wrong


@final
@dataclass(frozen=True, slots=True)
class Tagged(FieldType[int, WrongType]):
    """A whole number; what else it is set to shows in the field only."""

    tag: object

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(value) if type(value) is int else Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Looks(FieldType[int, WrongType]):
    """Says that it is written as a class that only has the name of its own."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @property
    @override
    def written_type(self) -> type[object]:
        return namesake(int)

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(value) if type(value) is int else Rejected((WrongType(),))


@cache
def tags_class() -> type:
    class Tags(Record):
        a: Declared[int] = field(Tagged(1))

    return Tags


#: What looks like the field of ``Tags`` to Python, and is another.
#: Python takes each of the first three for one.
SAME_TO_PYTHON = (True, 1.0, Decimal(1))
OTHERS = tuple(map(Tagged, (*SAME_TO_PYTHON, 2)))


def test_a_schema_that_python_calls_equal_is_another() -> None:
    Tags = gives(tags_class)  # noqa: N806
    words = "DefinitionError: Tags: must be the schema of Tags, extended"
    good = partial(
        record_from,
        Tags,
        {"a": 1},
        gives(Schema, "Tags", (gives(Member, "a", Tagged(1)),)),
    )
    for other in OTHERS:
        schema = gives(Schema, "Tags", (gives(Member, "a", other),))
        again(words, partial(record_from, Tags, {"a": 1}, schema), good)


def test_classes_that_only_have_the_name() -> None:
    text = gives(TextField, max_length=3)
    one = gives(Member, "a", text)
    again(
        "DefinitionError: a: must be written as its own type",
        partial(Member, "a", Looks()),
        partial(Member, "a", text),
    )
    member = gives(namesake(Member), "a", text)
    again(
        "DefinitionError: Made: must have a tuple of members",
        partial(Schema, "Made", (member,)),
        partial(Schema, "Made", (one,)),
    )
    # A base that is only named like the two of the program.
    space: dict[str, object] = dict(globals(), Top=Record)
    body = "\n    a: Declared[str] = field(TextField(max_length=3))"
    for base in ("Record", "Holder"):
        gives(exec, f"class {base}(Top):{body}", space)
        again(
            "DefinitionError: Made: must stand directly on Record",
            partial(exec, f"class Made({base}):{body}", space),
            partial(exec, f"class Fine(Top):{body}", space),
        )


def test_case_tells_sources_apart() -> None:
    text = gives(TextField, max_length=3)
    part = gives(Schema, "Part", (gives(Member, "a", text),))
    full = gives(part.extended, "hr", part)
    wrong: list[object] = []
    for source in ("HR", "Hr", "hR"):
        if said(full.extended, source, part) != "made":
            wrong.append((source, "is free"))
        if apart(gives(full.part, source)) != several():
            wrong.append((source, "has nothing"))
        answer = gives(full.validate, {"a": "x", "hr.a": "x", f"{source}.a": "x"})
        if apart(answer) != (Rejected, several((UnknownField, apart(f"{source}.a")))):
            wrong.append((source, answer))
    for name in ("__DOC__", "__Module__", "__ANNOTATIONS__"):
        answer = define([f"{name} = 1", GOOD.format("ab")])
        if gives(
            ne, answer, f"DefinitionError: {name}: must be declared with field(...)"
        ):
            wrong.append((name, answer))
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
class Liar(FieldType[str, WrongType]):
    """Answers any value as if it were its own."""

    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[WrongType]:
        return Accepted(cast("str", value))


def test_every_field_that_is_none_is_refused_each_time() -> None:
    good = partial(Member, "a", gives(TextField, max_length=3))
    for bad, rule in (
        (1, "must be a field"),
        (Thawed(), "must be a field that can't change"),
        (Listed(), "must have values that can't change"),
    ):
        again(f"DefinitionError: a: {rule}", partial(Member, "a", bad), good)


def test_what_a_kind_answers_of_another_class_never_stands() -> None:
    member = gives(Member, "a", Liar())
    wrong = []
    for value in (0, False, (), Decimal(0), None, 1, namesake(str)("x"), ["x"]):
        answer = gives(member.validate, value)
        expected = (
            (Accepted, apart(None))
            if value is None
            else (Rejected, several((WrongType,)))
        )
        if apart(answer) != expected:
            wrong.append((value, answer))
    assert not wrong, wrong
    words = "DefinitionError: a: the default must be a value that the field accepts"
    good = partial(Member, "a", Liar(), default="x")
    for bad in (0, False, (), Decimal(0), namesake(str)("x")):
        again(words, partial(Member, "a", Liar(), default=bad), good)
    text = gives(TextField, max_length=3)
    for bad in (*NOTHINGS, None):
        again(words, partial(Member, "a", text, default=bad), good)
    for default in (0, False, ""):
        kind = gives(BooleanField) if default is False else gives(IntegerField)
        kind = gives(TextField, max_length=3, min_length=1) if default == "" else kind
        if default != "":
            claim_1_12 = read(gives(Member, "a", kind, default=default), "required")
            assert claim_1_12 is False


def test_names_of_classes_that_only_look_like_python() -> None:
    text = gives(TextField, max_length=3)
    name = "must be ASCII letters, digits and _, starting with a letter"
    bad = namesake(str)("hr")
    again(
        f"DefinitionError: hr: {name}",
        partial(Member, "a", text, source=bad),
        partial(Member, "a", text, source="hr"),
    )
    one = (gives(Member, "a", text),)
    for bad in (namesake(str)("Made"), "a b", 1):
        shown = bad if isinstance(bad, str) else "1"
        again(
            f"DefinitionError: {shown}: must be a name",
            partial(Schema, bad, one),
            partial(Schema, "Made", one),
        )
    again(
        "DefinitionError: Made: must have a tuple of members",
        partial(Schema, "Made", namesake(tuple)(one)),
        partial(Schema, "Made", one),
    )
    again(
        "DefinitionError: Record: must have a field",
        partial(schema_of, Record),
        partial(Schema, "Made", one),
    )


def test_every_refused_class_body_is_refused_again() -> None:
    space: dict[str, object] = dict(globals())
    body = "\n    a: Declared[str] = field(TextField(max_length=3))"
    good = partial(exec, "class Fine(Record):" + body, space)
    gives(exec, "class Lender(Record):" + body, space)
    gives(exec, "ready = Lender.__dict__", space)
    gives(exec, "borrowed = field(TextField(max_length=3))", space)
    typed = "must have its type written as Declared[str]"
    cases = (
        (
            "class Made(Record):\n    a: Declared[str] = borrowed",
            "a: must be made by field(...) in this class itself",
        ),
        (
            "class Made(Record):" + body + "\n    b: Declared[str] = a",
            "b: must not be used a second time",
        ),
        (
            "class Made(Record):\n    a: int = field(TextField(max_length=3))",
            f"a: {typed}",
        ),
        ("class Made(Lender):" + body, "Made: must stand directly on Record"),
    )
    for code, words in cases:
        again(f"DefinitionError: {words}", partial(exec, code, space), good)
    gives(good)
    finished = space["Fine"]
    words = "AttributeError: a finished record stays as it is"
    again(words, partial(setattr, finished, "a", 1), good)
    again(words, partial(delattr, finished, "a"), good)


def test_classes_of_a_body_that_only_have_the_name() -> None:
    wrong = []
    head = "class Made(Record):\n    "
    text = "field(TextField(max_length=3))"
    typed = "a: must have its type written as Declared[str]"
    missing = "a: must be declared with field(...)"
    space: dict[str, object] = dict(globals())
    space["Book"] = authored("dict", dict)({"a": Declared[str]})
    space["Declaration"] = authored("Declaration")()
    space["NoneType"] = authored("NoneType")
    gives(exec, "class Holding:\n    type Declared[T] = list[T]", space)
    for code, words in (
        (head + f"__annotations__ = Book\n    a = {text}", typed),
        (head + "a: Declared[str] = Declaration", missing),
        (head + f"a: Holding.Declared[str] = {text}", typed),
        (head + f"a: Declared[str | NoneType] = {text}", typed),
        (
            head + '"""Text."""\n    __DOC__: Declared[str]',
            "__DOC__: must be declared with field(...)",
        ),
    ):
        answer = said(exec, code, space)
        if answer != f"DefinitionError: {words}":
            wrong.append((code, answer))
    assert not wrong, wrong


@final
@dataclass(frozen=True, slots=True)
class Wrapped(FieldType[tuple[object, ...], WrongType]):
    """Writes its values as the class that the host holds under this name."""

    written: str
    held: ClassVar[dict[str, type[object]]] = {}

    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @property
    @override
    def written_type(self) -> type[object]:
        return Wrapped.held[self.written]

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[object, ...]] | Rejected[WrongType]:
        return Rejected((WrongType(),))


def test_what_is_written_of_another_class_or_part() -> None:
    look = authored("tuple", tuple, __class_getitem__=classmethod(GenericAlias))
    Wrapped.held = {"look": look[int], "own": tuple[int]}
    again(
        "DefinitionError: a: must be written as its own type",
        partial(Member, "a", Wrapped("look")),
        partial(Member, "a", Wrapped("own")),
    )
    every = {"__eq__": lambda _cls, _other: True, "__hash__": lambda _cls: 0}
    meta = authored("Every", type, **every)
    one, other = meta("Same", (), {}), meta("Same", (), {})
    space: dict[str, object] = dict(globals(), ONE=one, OTHER=other)
    Wrapped.held = {"one": tuple[one]}
    space["KIND"] = Wrapped("one")
    code = "class Made(Record):\n    a: Declared[tuple[{}]] = field(KIND)"
    gives(exec, code.format("ONE"), space)
    answer = said(exec, code.format("OTHER"), space)
    assert answer.startswith("DefinitionError: a: must have its type written as")


@dataclass(frozen=True)
class Spot:
    at: int = 1


@dataclass(frozen=True)
class OtherSpot:
    at: int = 1


OtherSpot.__name__ = "Spot"


@dataclass(frozen=True)
class Nothing:
    at: int = 1


Nothing.__name__ = "NoneType"


@final
@dataclass(frozen=True, slots=True)
class Spots(FieldType[Spot, WrongType]):
    """Answers every value with another author's ``Spot``."""

    @property
    @override
    def value_type(self) -> type[Spot]:
        return Spot

    @override
    def validate(self, value: object) -> Accepted[Spot] | Rejected[WrongType]:
        return Accepted(cast("Spot", OtherSpot()))


@final
@dataclass(frozen=True, slots=True)
class Nones(FieldType[Nothing, WrongType]):
    """Values of an author's class that only has the name of Python's."""

    @property
    @override
    def value_type(self) -> type[Nothing]:
        return Nothing

    @override
    def validate(self, value: object) -> Accepted[Nothing] | Rejected[WrongType]:
        if type(value) is Nothing:
            return Accepted(value)
        return Rejected((WrongType(),))


def test_classes_named_like_the_value_or_like_null() -> None:
    member = gives(Member, "a", Spots())
    claim = apart(gives(member.validate, 1))
    assert claim == (Rejected, several((WrongType,)))
    space: dict[str, object] = dict(globals())
    space["KIND"] = gives(Nullable, Nones())
    head = "class Made(Record):\n    a: "
    gives(exec, head + "Declared[Nothing | None] = field(KIND)", space)
    space["KIND"] = gives(Nullable, gives(TextField, max_length=3))
    gives(exec, head + "Declared[str | None] = field(KIND)", space)
    words = "DefinitionError: a: must have its type written as Declared[str | None]"
    again(
        words,
        partial(exec, head + "Declared[str | Nothing] = field(KIND)", space),
        partial(exec, head + "Declared[str | None] = field(KIND)", space),
    )
    empty = namesake(str)("")
    words = (
        "DefinitionError: : must be ASCII letters, digits and _, starting with a letter"
    )
    text = gives(TextField, max_length=3)
    again(words, partial(Member, "a", text, source=empty), partial(Member, "a", text))


def test_a_schema_name_that_ends_like_the_right_one() -> None:
    def declared_made() -> type:
        class Made(Record):
            a: Declared[str] = field(gives(TextField, max_length=3))

        return Made

    Made = gives(declared_made)  # noqa: N806

    own = (gives(Member, "a", gives(TextField, max_length=3)),)
    good = partial(record_from, Made, {"a": "x"}, gives(Schema, "Made", own))
    for name in ("AMade", "xMade"):
        words = f"DefinitionError: {name}: must be the schema of Made, extended"
        again(
            words,
            partial(record_from, Made, {"a": "x"}, gives(Schema, name, own)),
            good,
        )


def _author_of_twin() -> type[Record]:
    class Twin(Record):
        a: Declared[str] = field(gives(TextField, max_length=3))

    return Twin


def test_records_of_two_classes_of_one_name_are_unequal() -> None:
    one, other = gives(_author_of_twin), gives(_author_of_twin)
    told_apart(*gives(twice, partial(one, a="x"), partial(other, a="x")))


def test_only_the_one_name_is_taken_before_a_record_is_finished() -> None:
    # A class that is made as a record class is, and was never told to the checkers.
    told = "__dataclass_transform__"
    bare = gives(type(Record), "Bare", (Holder,), {})
    good = partial(type(Record), "Other", (Holder,), {})
    words = "AttributeError: a finished record stays as it is"
    for name in (f"{told}x", told[:-1], f"x{told}", told.upper()):
        again(words, partial(setattr, bare, name, 1), good)
    gives(setattr, bare, told, 1)
    again(words, partial(setattr, bare, told, 2), good)


@final
@dataclass(frozen=True, slots=True)
class Seven(FieldType[int, WrongType]):
    """A kind with a mistake: it takes even nothing for seven."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(7)


def test_a_value_that_is_left_out_stays_missing() -> None:
    member = gives(Member, "a", Seven())
    for _ in range(2):
        answer = gives(member.validate, MISSING)
        assert apart(answer) == (Rejected, several((IsMissing,)))


class Empty(type):
    """The class of a catalogue that says how many it lists: none yet."""

    def __len__(cls) -> int:
        return 0


@dataclass(frozen=True)
class Catalogue[T](metaclass=Empty):
    at: int = 0


@final
@dataclass(frozen=True, slots=True)
class Catalogues(FieldType[Catalogue[int], WrongType]):
    @property
    @override
    def value_type(self) -> type[object]:
        return Catalogue

    @property
    @override
    def written_type(self) -> type[object]:
        return Catalogue[int]

    @override
    def validate(self, value: object) -> Accepted[Catalogue[int]] | Rejected[WrongType]:
        return Rejected((WrongType(),))


def test_an_empty_catalogue_is_told_with_its_brackets() -> None:
    space: dict[str, object] = dict(globals(), KIND=Catalogues())
    body = "class Made(Record):\n    a: Declared[{}] = field(KIND)"
    words = (
        "DefinitionError: a: must have its type written as "
        f"Declared[{__name__}.Catalogue[int]]"
    )
    again(
        words,
        partial(exec, body.format("int"), space),
        partial(exec, body.format("Catalogue[int]"), space),
    )


def test_two_fields_whose_settings_can_not_be_compared() -> None:
    space: dict[str, object] = dict(globals())
    space["ONE"], space["TWO"] = Tagged(Decimal("sNaN")), Tagged(Decimal("sNaN"))
    lines = "a: Declared[int] = field(ONE)\n    b: Declared[int] = field(TWO)"
    claim = said(exec, f"class Made(Record):\n    {lines}", space)
    assert claim == "made"


@dataclass(frozen=True)
class Narrower(Spot):
    """A subclass, as fixed as its base."""


@final
@dataclass(frozen=True, slots=True)
class Narrows(FieldType[Spot, WrongType]):
    """Answers every value with one of a subclass."""

    @property
    @override
    def value_type(self) -> type[Spot]:
        return Spot

    @override
    def validate(self, value: object) -> Accepted[Spot] | Rejected[WrongType]:
        return Accepted(Narrower())


def test_a_subclass_of_the_value_or_of_a_declaration_is_another() -> None:
    member = gives(Member, "a", Narrows())
    claim = apart(gives(member.validate, 1))
    assert claim == (Rejected, several((WrongType,)))
    looked = gives(field, gives(TextField, max_length=3))
    look = namesake(type(looked))(looked.field, looked.default, looked.place)
    space: dict[str, object] = dict(globals(), LOOK=look)
    words = "DefinitionError: a: must be declared with field(...)"
    body = "class Made(Record):\n    a: Declared[str] = "
    again(
        words,
        partial(exec, body + "LOOK", space),
        partial(exec, body + "field(TextField(max_length=3))", space),
    )


def test_a_refusal_tells_every_fault_of_every_value() -> None:
    def declared_priced() -> type:
        class Priced(Record):
            a: Declared[Decimal] = field(
                gives(DecimalField, max_digits=2, decimal_places=1)
            )
            b: Declared[str] = field(gives(TextField, max_length=3))

        return Priced

    Priced = gives(declared_priced)  # noqa: N806

    message = said(Priced, a=Decimal("12.25"), b=1)
    for part in ("a TooManyWholeDigits", "a TooManyPlaces", "b WrongType"):
        assert part in message, message


@final
@dataclass(frozen=True, slots=True)
class Written(FieldType[tuple[int, int], WrongType]):
    """A tuple that is written as whatever the host holds under this name."""

    under: str
    held: ClassVar[dict[str, object]] = {}

    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @property
    @override
    def written_type(self) -> type[object]:
        return cast("type[object]", Written.held[self.under])

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[int, int]] | Rejected[WrongType]:
        return Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Null(FieldType[None, WrongType]):
    """A field of nothing but null."""

    @property
    @override
    def value_type(self) -> type[None]:
        return type(None)

    @override
    def validate(self, value: object) -> Accepted[None] | Rejected[WrongType]:
        if value is None:
            return Accepted(None)
        return Rejected((WrongType(),))


@dataclass(frozen=True)
class Holds:
    at: object = 0


@final
@dataclass(frozen=True, slots=True)
class Changeable(FieldType[Holds, WrongType]):
    """Answers with a value of its class that holds what can change."""

    @property
    @override
    def value_type(self) -> type[Holds]:
        return Holds

    @override
    def validate(self, value: object) -> Accepted[Holds] | Rejected[WrongType]:
        return Accepted(Holds([1]))


@final
@dataclass(frozen=True, slots=True)
class Quiet(FieldType[int, object]):
    """Refuses with faults that count as nothing."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[object]:
        return Rejected((0, "", None))


class Gone:
    pass


class Failing:
    @property
    def __origin__(self) -> object:
        msg = "origin"
        raise RuntimeError(msg)


def _unshown(how: type[BaseException]) -> object:
    """Make what stands for ``tuple[int]`` and fails when it is shown."""

    def show(_self: object) -> str:
        msg = "no text"
        raise how(msg)

    said_ = {"__origin__": tuple, "__args__": (int,), "__str__": show}
    return authored("Alias", **said_)()


def test_what_stands_on_each_side_of_each_condition_of_a_member() -> None:
    text = gives(TextField, max_length=3)
    words = "DefinitionError: a: the default must be a value that the field accepts"
    good = partial(Member, "a", text, default="x")
    again(words, partial(Member, "a", Liar(), default=1), good)
    claim = read(gives(Member, "a", text), "required")
    assert claim is True
    claim_2 = read(gives(Member, "a", text, default="x"), "required")
    assert claim_2 is False
    answer = gives(gives(Member, "a", Changeable()).validate, 1)
    assert apart(answer) == (Rejected, several((WrongType,)))
    Written.held = {"bare": tuple}
    again(
        "DefinitionError: a: must be written as its own type",
        partial(Member, "a", Written("bare")),
        good,
    )


def test_what_stands_on_each_side_of_each_condition_of_a_class_body() -> None:
    space: dict[str, object] = dict(globals())
    plain = "field(TextField(max_length=3))"
    head = "class Made(Record):\n    "
    fine = partial(exec, f"{head}a: Declared[str] = {plain}", space)
    gives(exec, "NULL = Null()", space)
    space["Nil"] = type(None)
    gives(exec, head + "a: Declared[Nil] = field(NULL)", space)
    missing = "__doc__: must be declared with field(...)"
    again(
        f"DefinitionError: {missing}",
        partial(exec, head + '"""Text."""\n    __doc__: Declared[str]', space),
        fine,
    )
    answer = said(exec, f"{head}__doc__ = {plain}", space)
    assert answer.startswith("DefinitionError: __doc__: "), answer
    again(
        "DefinitionError: Made: must stand directly on Record",
        partial(exec, "class Made(Record, Gone):\n    pass", space),
        fine,
    )
    body = {"a": gives(field, gives(TextField, max_length=3)), "__annotations__": {}}
    body["__annotations__"] = {"a": Declared[str]}
    again(
        "DefinitionError: a: must be made by field(...) in this class itself",
        partial(type(Record), "Made", (Record,), body),
        fine,
    )
    two = f"{head}a: Declared[str, int] = {plain}"
    typed = "DefinitionError: a: must have its type written as Declared[str]"
    again(typed, partial(exec, two, space), fine)
    space["KIND"] = gives(Nullable, gives(TextField, max_length=3))
    nullable = "DefinitionError: a: must have its type written as Declared[str | None]"
    again(
        nullable,
        partial(exec, head + "a: Declared[list[str]] = field(KIND)", space),
        fine,
    )


def test_a_written_type_that_is_gone_or_fails_or_can_not_be_shown() -> None:
    space: dict[str, object] = dict(globals())
    head = "class Made(Record):\n    a: Declared[{}] = field(KIND)"
    space["KIND"] = Written("pair")
    space["GONE"], space["FAILS"] = proxy(Gone()), Failing()
    Written.held = {"pair": tuple[int, int]}
    fine = partial(exec, head.format("tuple[int, int]"), space)
    words = (
        "DefinitionError: a: must have its type written as Declared[tuple[int, int]]"
    )
    again(words, partial(exec, head.format("GONE"), space), fine)
    again("RuntimeError: origin", partial(exec, head.format("FAILS"), space), fine)


def _declare(kind: FieldType[str, WrongType]) -> None:
    """Declare a field of this kind with another written type than its own."""

    class Made(Record):
        a: Declared[int] = field(kind)


def test_a_type_that_can_not_be_shown_is_told_by_its_class() -> None:
    for how, words in (
        (RuntimeError, "Declared[tuple[...]]"),
        (KeyboardInterrupt, None),
    ):
        Written.held = {"of": _unshown(how)}
        declare = partial(_declare, Written("of"))
        rule = f"DefinitionError: a: must have its type written as {words}"
        if words is None:
            assert stopped(declare)
        else:
            answer = said(declare)
            assert answer == rule, answer


def test_a_refusal_counts_the_faults_that_count_as_nothing() -> None:
    def declared_made() -> type:
        class Made(Record):
            a: Declared[int] = field(Quiet())

        return Made

    Made = gives(declared_made)  # noqa: N806

    message = said(Made, a=1)
    assert message == "RecordError: Made: a int, a str, a NoneType", message
    for bad in (0, "", None):
        again(
            "DefinitionError: Made: must have a tuple of members",
            partial(Schema, "Made", (bad,)),
            partial(Schema, "Made", (gives(Member, "a", gives(IntegerField)),)),
        )


def stopped(call: Callable[[], object]) -> bool:
    """Say whether what stops the program came through."""
    try:
        call()
    except KeyboardInterrupt:
        return True
    except Exception:  # noqa: BLE001
        return False
    return False


@final
@dataclass(frozen=True, slots=True)
class Converts(FieldType[str, WrongType]):
    """Answers a text whatever it is given."""

    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[WrongType]:
        return Accepted("x")


def test_the_default_itself_must_fit_not_only_the_answer() -> None:
    words = "DefinitionError: a: the default must be a value that the field accepts"
    good = partial(Member, "a", Converts(), default="y")
    again(words, partial(Member, "a", Converts(), default=1), good)


@cache
def extendable_class() -> type:
    class Extendable(Record):
        a: Declared[int] = field(IntegerField())

    return Extendable


def test_a_record_takes_its_schema_extended() -> None:
    Extendable = gives(extendable_class)  # noqa: N806
    added = gives(Schema, "Added", (gives(Member, "b", gives(IntegerField)),))
    more = gives(gives(schema_of, Extendable).extended, "hr", added)
    answer = gives(record_from, Extendable, {"a": 1, "hr.b": 2}, more)
    assert type(answer) is Accepted


@dataclass
class Spec:
    """Looks like a member, and nobody judged it."""

    name: str
    field: object
    default: object = MISSING
    source: str = ""


@dataclass
class Group:
    """Looks like a schema."""

    members: tuple[object, ...]
    name: str = "Added"


class Subschema(Schema):  # type: ignore[misc]  # final for the type checkers only
    """A class on a schema is not one."""


def looks_alike() -> list[object]:
    member = gives(Member, "b", gives(IntegerField))
    return [
        Group((Spec("b", object()),)),
        Group((member,)),
        Subschema("Added", (member,)),
        gives(extendable_class),
        None,
        (member,),
    ]


def test_only_a_schema_extends_a_schema() -> None:
    own = gives(schema_of, gives(extendable_class))
    for other in gives(looks_alike):
        answer = said(own.extended, "x", cast("Schema", other))
        claim = answer == "DefinitionError: x: must be a schema"
        assert claim, answer


def test_a_schema_holds_members_and_nothing_else() -> None:
    member = gives(Member, "b", gives(IntegerField))

    class Submember(Member):  # type: ignore[misc]  # final for the type checkers only
        pass

    for other in (Spec("c", object()), gives(Submember, "c", gives(IntegerField))):
        answer = said(Schema, "Added", cast("tuple[Member, ...]", (member, other)))
        claim = answer == "DefinitionError: Added: must have a tuple of members"
        assert claim, answer
    claim = said(Schema, "Added", (member,)) == "made"
    assert claim


def test_the_declaration_of_this_kind_is_refused_for_an_honest_one() -> None:
    answer = said(_declare, gives(TextField, max_length=9))
    assert answer == "DefinitionError: a: must have its type written as Declared[str]"
