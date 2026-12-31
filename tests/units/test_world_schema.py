"""Every small schema and record: what may be declared, and what values get.

The expected answers are worked out from the K04, K05 and K05.1b papers: a kind is
a small table of what it says to each choice, a wrong definition names its field.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import permutations, product
from typing import ClassVar, final, override

from fixed import gives, said

from dotmac_core.boolean_field import BooleanField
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
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record, Refused, Schema
from dotmac_core.text_field import TextField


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
KINDS = {
    "int": (IntegerField(maximum=9), 5, 50, "IsNull"),
    "text": (TextField(max_length=3), "ab", "abcd", "IsNull"),
    "flag": (Nullable(BooleanField()), True, 1, None),
}
DEFAULTS = {"int": 2, "flag": None}
CHOICES = ("missing", "null", "good", "wrong")
BAD = {"int": "TooLarge", "text": "TooLong", "flag": "WrongType"}


class Small(Record):
    int_: Declared[int] = field(IntegerField(maximum=9), default=2)
    text: Declared[str] = field(TextField(max_length=3))
    flag: Declared[bool | None] = field(Nullable(BooleanField()), default=None)


class Twin(Record):
    int_: Declared[int] = field(IntegerField(maximum=9), default=2)
    text: Declared[str] = field(TextField(max_length=3))
    flag: Declared[bool | None] = field(Nullable(BooleanField()), default=None)


NAMES = {"int": "int_", "text": "text", "flag": "flag"}


def choice(kind: str, what: str) -> object:
    return {"missing": MISSING, "null": None, "good": KINDS[kind][1]}.get(
        what, KINDS[kind][2]
    )


def reckoned(kind: str, what: str) -> tuple[object, str]:
    """Give the value and "" if it is taken, else the name of the fault."""
    _, good, _, null = KINDS[kind]
    if what == "missing":
        if kind not in DEFAULTS:
            return None, "IsMissing"
        return DEFAULTS[kind], ""
    if what == "null":
        return (None, "") if null is None else (None, null)
    return (good, "") if what == "good" else (None, BAD[kind])


def inputs() -> Iterator[tuple[tuple[str, ...], tuple[str, ...]]]:
    for choices in product(CHOICES, repeat=3):
        for unknown in ((), ("odd",), ("odd", "new")):
            yield choices, unknown


def given(choices: tuple[str, ...], unknown: tuple[str, ...]) -> dict[str, object]:
    pairs = list(zip(KINDS, choices, strict=True))
    found = dict.fromkeys(unknown[:1], 0)
    found |= {NAMES[k]: choice(k, w) for k, w in reversed(pairs) if w != "missing"}
    return found | dict.fromkeys(unknown[1:], 0)


def test_every_set_of_values_of_a_schema_and_a_record() -> None:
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
        answer = gives(schema.validate, data)
        if faults:
            seen = [
                (one.name, type(one.errors[0]).__name__)
                if isinstance(one, Refused)
                else (one.name, type(one).__name__)
                for one in answer.errors  # type: ignore[union-attr]
            ]
            listed = ", ".join(f"{name} {fault}" for name, fault in faults)
            if seen != faults or said(Small, **data) != f"RecordError: Small: {listed}":
                wrong.append((choices, unknown, seen))
        else:
            values = [(name, one, what != "missing") for name, one, _, what in told]
            made = gives(Small, **data)
            held = [(n, getattr(made, n), _given(made, n)) for n, _, _ in values]
            seen_values = [
                (one.name, one.value, one.given) for one in answer.value.items
            ]  # type: ignore[union-attr]
            if seen_values != values or held != values:
                wrong.append((choices, unknown, seen_values))
    assert not wrong, wrong[:3]


def _given(record: Record, name: str) -> bool:
    return next(one.given for one in record.__values__.items if one.name == name)


def test_two_records_and_what_they_are_equal_to() -> None:
    wrong = []
    values = [(1, "ab", True), (3, "ab", True), (1, "c", True), (1, "ab", False)]
    rows = [(cls, one) for cls in (Small, Twin) for one in values]
    for (cls, one), (other_cls, other) in product(rows, repeat=2):
        first = gives(cls, int_=one[0], text=one[1], flag=one[2])
        second = gives(other_cls, text=other[1], flag=other[2], int_=other[0])
        same = cls is other_cls and one == other
        if (first == second) is not same or (hash(first) == hash(second)) < same:
            wrong.append((cls.__name__, one, other_cls.__name__, other))
    assert not wrong, wrong[:3]
    assert repr(Small(text="ab")) == "Small(int_, text, flag)"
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
PAIR = "Declared[tuple[int, int, int]{null}] = field({kind}(TripleField()){end}"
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


def define(name: str, lines: list[str]) -> str:
    """Make a record class from the lines of its body; say what came out."""
    source = "\n    ".join([f"class {name}(Record):", *lines])
    space = dict(globals(), PREPARED=field(TextField(max_length=3)))
    return said(exec, source, space)


def test_every_wrong_declaration_in_every_place() -> None:
    wrong = []
    for place, (label, (line, rule)) in product(range(3), FAULTS.items()):
        lines = [GOOD.format(name) for name in ("a", "b", "c")]
        name = "abc"[place]
        lines[place] = line.format(name)
        named = "other" if label == "twice" else name
        answer = define("Made", lines)
        if answer != f"DefinitionError: {named}: {rule}":
            wrong.append((place, label, answer))
    for place in range(3):
        lines = [GOOD.format(name) for name in ("a", "b", "c")]
        lines.insert(place, "PREPARED = 1")
        answer = define("Made", lines)
        expected = "DefinitionError: PREPARED: must be declared with field(...)"
        if answer != expected:
            wrong.append((place, "stray", answer))
    good = define("Made", [GOOD.format(name) for name in ("a", "b", "c")])
    assert good == "made"
    assert not wrong, wrong[:3]
    assert define("Made", ["pass"]) == "DefinitionError: Made: must have a field"


def test_every_wrong_set_of_members() -> None:
    wrong = []
    kind = TextField(max_length=3)
    for names in product("abc", repeat=3):
        members = tuple(Member(name, kind) for name in names)
        repeated = next((n for at, n in enumerate(names) if n in names[:at]), None)
        expected = (
            f"DefinitionError: {repeated}: must be there once" if repeated else "made"
        )
        if (answer := said(Schema, "Made", members)) != expected:
            wrong.append((names, answer))
    for place in range(3):
        members = [Member(name, kind) for name in "abc"]
        members[place] = "no member"  # type: ignore[call-overload]
        answer = said(Schema, "Made", tuple(members))
        if answer != "DefinitionError: Made: must have a tuple of members":
            wrong.append((place, answer))
    assert not wrong, wrong[:3]
    assert said(Schema, "Made", ()) == "DefinitionError: Made: must have a field"


def test_fields_of_two_authors_stay_apart() -> None:
    base = Schema("Made", (Member("a", TextField(max_length=3)),))
    hr = Schema("Hr", (Member("a", IntegerField()), Member("b", IntegerField())))
    custom = Schema("Custom", (Member("a", BooleanField()),))
    wrong = []
    for order in permutations((("hr", hr), ("custom", custom))):
        full = base
        for source, more in order:
            full = gives(full.extended, source, more)
        keys = [member.key for member in full.members]
        said_keys = ["a"] + [f"{s}.{m.name}" for s, more in order for m in more.members]
        parts = [full.part(s) == more.members for s, more in order]
        native = full.part("") == base.members
        if keys != said_keys or not all(parts) or not native:
            wrong.append((order[0][0], keys))
        for source, _ in order:
            answer = said(full.extended, source, custom)
            if answer != f"DefinitionError: {source}: is already a source":
                wrong.append((source, answer))
        answer = said(base.extended, "hr", full)
        if answer != "DefinitionError: hr: must not have sources itself":
            wrong.append(("nested", answer))
    assert not wrong, wrong


def test_a_default_is_judged_each_time() -> None:
    member = Member("a", LimitedField(), default=7)
    wrong = []
    for most in (9, 5, 9, 5, 7, 6, 7):
        LimitedField.most = 9
        other = Member("a", LimitedField(), default=5)
        LimitedField.most = most
        for one, default in ((member, 7), (other, 5)):
            answer = gives(one.validate, MISSING)
            expected = (
                Accepted(default) if default <= most else Rejected((WrongType(),))
            )
            if answer != expected:
                wrong.append((most, default, answer))
    LimitedField.most = 9
    assert not wrong, wrong
