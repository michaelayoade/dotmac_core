"""Every small record with fields from elsewhere: two authors, and their parts."""

from copy import copy, deepcopy
from dataclasses import dataclass
from enum import Enum
from functools import cache, cached_property, partial
from itertools import permutations, product
from operator import eq, ne
from typing import cast, final, override

import pytest
from apart import apart, gives, said, twice
from fixed import again, told_apart

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, FieldType, Rejected, WrongType
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.values import Values


@cache
def base_class() -> type:
    class Base(Record):
        a: Declared[str] = field(TextField(max_length=3))
        b: Declared[int] = field(IntegerField(), default=1)

    return Base


@cache
def grading_class() -> type:
    class Grading(Record):
        one: Declared[int] = field(IntegerField(), default=1)
        two: Declared[str] = field(TextField(max_length=3))
        three: Declared[int] = field(IntegerField(), default=3)

    return Grading


@cache
def the_fields() -> object:
    return {
        "one": (IntegerField(), 1),
        "two": (TextField(max_length=3), None),
        "three": (IntegerField(), 3),
    }


def authored(changed: str = "", place: int = 0) -> Schema:
    """Make the fields of a module from data, maybe one of them declared otherwise."""
    FIELDS = gives(the_fields)  # noqa: N806
    members = []
    for at, (first_name, (first_kind, first_default)) in enumerate(FIELDS.items()):
        name, kind, default = first_name, first_kind, first_default
        if at == place and changed == "kind":
            kind, default = gives(TextField, max_length=9), None
        if at == place and changed == "default":
            default = 9 if default is not None else "z"
        if at == place and changed == "name":
            name = "other"
        rest = {} if default is None else {"default": default}
        members.append(gives(Member, name, kind, **rest))
    return gives(Schema, "Grading", tuple(members))


def full_schema(sources: tuple[str, ...]) -> Schema:
    Base = gives(base_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    full = gives(schema_of, Base)
    for source in sources:
        full = gives(full.extended, source, gives(schema_of, Grading))
    return full


def held(record: object) -> list[object]:
    """Give every value as a list: a value that stands twice stays twice."""
    values = gives(values_of, record)
    assert type(values) is Values
    assert type(values.items) is tuple
    return [(apart(v.name), apart(v.value), apart(v.given)) for v in values.items]


def plain(*told: tuple[str, object, bool]) -> list[object]:
    return [(apart(name), apart(one), apart(given)) for name, one, given in told]


def made(record: type[Record], data: dict[str, object], schema: Schema) -> Record:
    answer = gives(record_from, record, data, schema)
    assert type(answer) is Accepted, answer
    assert type(answer.value) is record
    return answer.value


def test_every_part_of_every_record_and_two_at_once() -> None:
    Base = gives(base_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    wrong = []
    records = []
    for sources in permutations(("hr", "hr2", "crm")):
        for offset in (0, 100):
            schema = full_schema(sources)
            data = {"a": "q"}
            told = [("a", "q", True), ("b", 1, False)]
            for source in sources:
                number = offset + len(source)
                if not offset:
                    data[f"{gives(format, source)}.one"] = number
                data[f"{gives(format, source)}.two"] = source[:3]
                told.append(
                    (
                        f"{gives(format, source)}.one",
                        1 if offset else number,
                        not offset,
                    )
                )
                told.append((f"{gives(format, source)}.two", source[:3], True))
                told.append((f"{gives(format, source)}.three", 3, False))
            records.append((made(Base, data, schema), sources, offset, plain(*told)))
            data["a"] = "changed afterwards"
    for one, sources, offset, told in records + records[::-1]:
        if held(one) != told:
            wrong.append((sources, offset, held(one)))
        for source in ("hr", "hr2", "crm"):
            part = gives(part_of, one, source, Grading)
            number = offset + len(source)
            expected = plain(
                ("one", 1 if offset else number, not offset),
                ("two", source[:3], True),
                ("three", 3, False),
            )
            if type(part) is not Grading or held(part) != expected:
                wrong.append((sources, offset, source))
    assert not wrong, wrong[:3]


def filled(*sources: tuple[str, Schema]) -> dict[str, object]:
    data: dict[str, object] = {"a": "q"}
    for source, more in sources:
        for member in more.members:
            whole = type(member.field) is IntegerField
            data[f"{gives(format, source)}.{gives(format, member.name)}"] = (
                1 if whole else "x"
            )
    return data


def test_every_change_of_a_part_in_every_place() -> None:
    Base = gives(base_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    wrong = []
    refusal = "DefinitionError: hr: is not a part declared by Grading"
    for place, changed in product(range(3), ("", "kind", "default", "name")):
        more = authored(changed, place)
        schema = gives(gives(schema_of, Base).extended, "hr", more)
        data = filled(("hr", more))
        record = made(Base, data, schema)
        answer = said(part_of, record, "hr", Grading)
        if answer != ("made" if not changed else refusal):
            wrong.append((place, changed, answer))
        elif not changed:
            part = gives(part_of, record, "hr", Grading)
            expected = plain(("one", 1, True), ("two", "x", True), ("three", 1, True))
            if type(part) is not Grading or held(part) != expected:
                wrong.append((place, "part", held(part)))
    assert not wrong, wrong


def test_a_source_that_is_not_there_and_one_that_starts_alike() -> None:
    Base = gives(base_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    hr, custom = authored(), authored()
    schema = gives(
        gives(gives(schema_of, Base).extended, "hr", hr).extended, "hrx", custom
    )
    data = filled(("hr", hr), ("hrx", custom))
    data |= {"hrx.one": 7}
    record = made(Base, data, schema)
    wrong = []
    for source, expected in (("hr", 1), ("hrx", 7), ("h", None), ("other", None)):
        answer = said(part_of, record, source, Grading)
        refusal = (
            f"DefinitionError: {gives(format, source)}: "
            "is not a part declared by Grading"
        )
        if answer != (refusal if expected is None else "made"):
            wrong.append((source, answer))
        elif expected is not None:
            part = gives(part_of, record, source, Grading)
            told = plain(
                ("one", expected, True), ("two", "x", True), ("three", 1, True)
            )
            if type(part) is not Grading or held(part) != told:
                wrong.append((source, held(part)))
    assert not wrong, wrong


@cache
def other_class() -> type:
    class Other(Record):
        a: Declared[str] = field(TextField(max_length=3))
        b: Declared[int] = field(IntegerField(), default=1)

    return Other


def test_every_schema_that_is_not_that_of_the_record() -> None:
    Base = gives(base_class)  # noqa: N806
    Other = gives(other_class)  # noqa: N806
    wrong = []
    a, b = gives(schema_of, Base).members
    kind = gives(TextField, max_length=3)
    wrong_ones = {
        "name": gives(Schema, "Base2", (a, b)),
        "first": gives(
            Schema, "Base", (gives(Member, "a", gives(TextField, max_length=4)), b)
        ),
        "second": gives(
            Schema, "Base", (a, gives(Member, "b", gives(IntegerField), default=2))
        ),
        "equal": gives(
            Schema, "Base", (a, gives(Member, "b", gives(IntegerField), default=1))
        ),
        "order": gives(Schema, "Base", (b, a)),
        "one": gives(Schema, "Base", (a,)),
        "more": gives(Schema, "Base", (a, b, gives(Member, "c", kind))),
    }
    for label, schema in wrong_ones.items():
        answer = said(record_from, Base, {"a": "q"}, schema)
        if label == "equal":
            expected = "made"
        else:
            expected = (
                f"DefinitionError: {gives(format, schema.name)}: "
                "must be the schema of Base, "
            )
            expected += "extended"
        if gives(ne, answer, expected):
            wrong.append((label, answer))
        elif gives(eq, expected, "made"):
            record = made(Base, {"a": "q"}, schema)
            if held(record) != plain(("a", "q", True), ("b", 1, False)):
                wrong.append((label, held(record)))
    refusal = "DefinitionError: Other: must be the schema of Base, extended"
    for schema, expected in (
        (gives(schema_of, Base), "made"),
        (gives(schema_of, Other), refusal),
    ):
        answer = said(record_from, Base, {"a": "q"}, schema)
        if gives(ne, answer, expected):
            wrong.append(("other", answer))
    assert not wrong, wrong


SOURCES = ("hr", "hrplus", "crm")
PARTS = ("a", "b", *(f"{s}.{n}" for s in SOURCES for n in ("one", "two", "three")))


def whole(changed: str = "", sources: tuple[str, ...] = SOURCES) -> Record:
    """Make a record of every source, maybe with one value changed."""
    Base = gives(base_class)  # noqa: N806
    data: dict[str, object] = {"a": "q", "b": 5}
    for number, source in enumerate(sources):
        data |= {
            f"{gives(format, source)}.one": number,
            f"{gives(format, source)}.two": "x",
            f"{gives(format, source)}.three": 3,
        }
    if changed:
        data[changed] = "y" if changed.endswith(("a", "two")) else 77
    return made(Base, data, full_schema(sources))


def test_records_that_differ_in_one_value_only() -> None:
    others = [partial(whole, part) for part in PARTS]
    told_apart(*gives(twice, whole, *others))
    for part in PARTS:
        told_apart(*gives(twice, partial(whole, part), whole))
    # The same names and values under another source are other fields.
    for one, other in permutations(SOURCES, 2):
        told_apart(
            *gives(twice, partial(whole, "", (one,)), partial(whole, "", (other,)))
        )
    # Two sources hold a value each: swapped, it is another record.
    swapped = partial(whole, "", ("hrplus", "hr", "crm"))
    told_apart(*gives(twice, whole, swapped))


def test_filled_in_or_said_makes_no_difference() -> None:
    Base = gives(base_class)  # noqa: N806
    Other = gives(other_class)  # noqa: N806
    wrong: list[object] = []
    told_apart(
        *gives(
            twice,
            partial(made, Base, {"a": "q"}, gives(schema_of, Base)),
            partial(made, Base, {"a": "q", "b": 2}, gives(schema_of, Base)),
            partial(made, Other, {"a": "q"}, gives(schema_of, Other)),
        )
    )
    said_one = made(Base, {"a": "q", "b": 1}, gives(schema_of, Base))
    if gives(ne, said_one, made(Base, {"a": "q"}, gives(schema_of, Base))):
        wrong.append("a default that was said")
    assert not wrong, wrong


def test_a_refusal_is_the_same_each_time() -> None:
    Other = gives(other_class)  # noqa: N806
    Base = gives(base_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    record = whole()
    other = gives(schema_of, Other)
    good = partial(record_from, Base, {"a": "q"})
    words = "DefinitionError: Other: must be the schema of Base, extended"
    again(words, partial(record_from, Base, {"a": "q"}, other), good)
    for source in ("h", "hrp", "hrpluss", "cr", "c"):
        words = (
            f"DefinitionError: {gives(format, source)}: "
            "is not a part declared by Grading"
        )
        again(
            words,
            partial(part_of, record, source, Grading),
            partial(part_of, record, "hr", Grading),
        )
    wrong = []
    for number, source in enumerate(SOURCES):
        part = gives(part_of, record, source, Grading)
        if held(part) != plain(
            ("one", number, True), ("two", "x", True), ("three", 3, True)
        ):
            wrong.append((source, held(part)))
    assert not wrong, wrong[:3]


def test_added_names_that_begin_alike() -> None:
    Base = gives(base_class)  # noqa: N806
    text = gives(TextField, max_length=3)

    def build(source: str, name: str) -> Record:
        more = gives(Schema, "More", (gives(Member, name, text),))
        schema = gives(gives(schema_of, Base).extended, source, more)
        return made(Base, {"a": "q", f"{gives(format, source)}.{name}": "x"}, schema)

    wrong = []
    for source, name, other in (("crm", "point", "points"), ("hr", "two", "twos")):
        for one, two in permutations((name, other)):
            told_apart(
                *gives(twice, partial(build, source, one), partial(build, source, two))
            )
    assert not wrong, wrong[:3]


@cache
def point_class() -> type:
    class Point(Record):
        point: Declared[str] = field(TextField(max_length=3))

    return Point


@cache
def points_class() -> type:
    class Points(Record):
        points: Declared[str] = field(TextField(max_length=3))

    return Points


def test_a_part_with_a_name_that_begins_alike_is_refused() -> None:
    Point = gives(point_class)  # noqa: N806
    Points = gives(points_class)  # noqa: N806
    Base = gives(base_class)  # noqa: N806
    wrong = []
    for held_by, asked in permutations((Point, Points)):
        name = "point" if held_by is Point else "points"
        schema = gives(
            gives(schema_of, Base).extended, "crm", gives(schema_of, held_by)
        )
        record = made(Base, {"a": "q", f"crm.{name}": "x"}, schema)
        words = f"DefinitionError: crm: is not a part declared by {asked.__name__}"
        again(
            words,
            partial(part_of, record, "crm", asked),
            partial(part_of, record, "crm", held_by),
        )
    assert not wrong, wrong


@cache
def zeros_class() -> type:
    class Zeros(Record):
        a: Declared[int] = field(IntegerField(), default=0)
        b: Declared[str] = field(TextField(max_length=3), default="x")
        c: Declared[bool] = field(BooleanField(), default=False)
        d: Declared[int] = field(IntegerField(), default=5)

    return Zeros


#: A value of a flag, and whether a value was given.
NO, YES = False, True


def test_nothing_said_or_by_default_is_a_value() -> None:
    Zeros = gives(zeros_class)  # noqa: N806
    schema = gives(schema_of, Zeros)
    for data, expected in (
        (
            {},
            (("a", 0, False), ("b", "x", False), ("c", False, False), ("d", 5, False)),
        ),
        (
            {"a": 0, "c": False, "d": 0},
            (("a", 0, YES), ("b", "x", NO), ("c", NO, YES), ("d", 0, YES)),
        ),
    ):
        record = made(Zeros, data, schema)
        assert held(record) == plain(*expected)
        claim_1_8 = apart(gives(getattr, record, "a"))
        assert claim_1_8 == apart(0)
        claim_2_8 = apart(gives(getattr, record, "c"))
        assert claim_2_8 == apart(NO)


def _author_of_same() -> type[Record]:
    class Same(Record):
        a: Declared[int] = field(gives(IntegerField))

    return Same


def test_classes_of_two_authors_are_two_classes() -> None:
    one, other = gives(_author_of_same), gives(_author_of_same)
    told_apart(*gives(twice, partial(one, a=1), partial(other, a=1)))


@cache
def capital_class() -> type:
    class Capital(Record):
        Point: Declared[str] = field(TextField(max_length=3))

    return Capital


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


@cache
def tags_class() -> type:
    class Tags(Record):
        a: Declared[int] = field(Tagged(1))

    return Tags


def test_a_part_that_python_calls_the_same_is_another() -> None:
    Base = gives(base_class)  # noqa: N806
    Point = gives(point_class)  # noqa: N806
    Capital = gives(capital_class)  # noqa: N806
    Tags = gives(tags_class)  # noqa: N806
    record = made(
        Base,
        {"a": "q", "crm.point": "x"},
        gives(gives(schema_of, Base).extended, "crm", gives(schema_of, Point)),
    )
    words = "DefinitionError: crm: is not a part declared by Capital"
    again(
        words,
        partial(part_of, record, "crm", Capital),
        partial(part_of, record, "crm", Point),
    )
    for source in ("CRM", "Crm"):
        words = (
            f"DefinitionError: {gives(format, source)}: is not a part declared by Point"
        )
        again(
            words,
            partial(part_of, record, source, Point),
            partial(part_of, record, "crm", Point),
        )
    for tag in (True, 1.0, 2):
        other = gives(Schema, "Tags", (gives(Member, "a", Tagged(tag)),))
        schema = gives(gives(schema_of, Base).extended, "crm", other)
        record = made(Base, {"a": "q", "crm.a": 1}, schema)
        words = "DefinitionError: crm: is not a part declared by Tags"
        fine = gives(gives(schema_of, Base).extended, "crm", gives(schema_of, Tags))
        good = made(Base, {"a": "q", "crm.a": 1}, fine)
        again(
            words,
            partial(part_of, record, "crm", Tags),
            partial(part_of, good, "crm", Tags),
        )


def test_zero_is_no_schema() -> None:
    Base = gives(base_class)  # noqa: N806
    fits = partial(record_from, Base, {"a": "q"})
    for schema in (0, False, ""):
        claim_1_8 = said(record_from, Base, {"a": "q"}, schema)
        assert claim_1_8 != "made", schema
    gives(fits)


def keeps_a_result(one: Enum) -> None:
    cast("list[int]", gives(getattr, one, "moves")).append(1)


def gets_a_label(one: Enum) -> None:
    gives(setattr, one, "label", [])


#: What comes to a choice after its record was declared.
LATER = {"a kept result": keeps_a_result, "a label": gets_a_label}


def two_records() -> tuple[type[Enum], type[Record], type[Record]]:
    class State(Enum):
        A = 1

        @cached_property
        def moves(self) -> list[int]:
            return []

    class Add(Record):
        state: Declared[State] = field(ChoiceField(choices=State), default=State.A)

    class Main(Record):
        number: Declared[int] = field(IntegerField())

    return State, Add, Main


@pytest.mark.parametrize("later", LATER)
def test_a_judged_field_is_not_judged_again(later: str) -> None:
    states, add, main = gives(two_records)
    one = next(iter(states))
    plain = gives(schema_of, main)
    own = gives(schema_of, add)
    whole = gives(plain.extended, "x", own)
    made = gives(record_from, main, {"number": 1, "x.state": one}, whole)
    record = cast("Accepted[Record]", made).value
    LATER[later](one)
    claim = said(plain.extended, "x", own) == "made"
    assert claim
    claim = said(whole.part, "x") == "made"
    assert claim
    claim = said(whole.extended, "y", own) == "made"
    assert claim
    claim = said(part_of, record, "x", add) == "made"
    assert claim
    for copied in (copy, deepcopy):
        again_ = gives(copied, record)
        claim = said(part_of, again_, "x", add) == "made"
        assert claim, copied.__name__
    part = gives(part_of, record, "x", add)
    claim = gives(getattr, part, "state") is one
    assert claim
    # Its members are as they were, under the source they were taken to.
    kept = gives(gives(plain.extended, "x", own).part, "x")
    claim = gives(eq, kept, own.members)
    assert claim, kept
    keys = [gives(getattr, one, "key") for one in whole.members]
    claim = keys == ["number", "x.state"]
    assert claim
