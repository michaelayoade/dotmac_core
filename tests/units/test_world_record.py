"""Every small record with fields from elsewhere: two authors, and their parts."""

from dataclasses import dataclass
from functools import partial
from itertools import permutations, product
from typing import final, override

from apart import apart, gives, said, twice
from fixed import again, told_apart

from dotmac_core.boolean_field import BooleanField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, FieldType, Rejected, WrongType
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.values import Values


class Base(Record):
    a: Declared[str] = field(TextField(max_length=3))
    b: Declared[int] = field(IntegerField(), default=1)


class Grading(Record):
    one: Declared[int] = field(IntegerField(), default=1)
    two: Declared[str] = field(TextField(max_length=3))
    three: Declared[int] = field(IntegerField(), default=3)


FIELDS = {
    "one": (IntegerField(), 1),
    "two": (TextField(max_length=3), None),
    "three": (IntegerField(), 3),
}


def authored(changed: str = "", place: int = 0) -> Schema:
    """Make the fields of a module from data, maybe one of them declared otherwise."""
    members = []
    for at, (first_name, (first_kind, first_default)) in enumerate(FIELDS.items()):
        name, kind, default = first_name, first_kind, first_default
        if at == place and changed == "kind":
            kind, default = TextField(max_length=9), None
        if at == place and changed == "default":
            default = 9 if default is not None else "z"
        if at == place and changed == "name":
            name = "other"
        rest = {} if default is None else {"default": default}
        members.append(Member(name, kind, **rest))
    return Schema("Grading", tuple(members))


def full_schema(sources: tuple[str, ...]) -> Schema:
    full = schema_of(Base)
    for source in sources:
        full = full.extended(source, schema_of(Grading))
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
                    data[f"{source}.one"] = number
                data[f"{source}.two"] = source[:3]
                told.append((f"{source}.one", 1 if offset else number, not offset))
                told.append((f"{source}.two", source[:3], True))
                told.append((f"{source}.three", 3, False))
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
            data[f"{source}.{member.name}"] = 1 if whole else "x"
    return data


def test_every_change_of_a_part_in_every_place() -> None:
    wrong = []
    refusal = "DefinitionError: hr: is not a part declared by Grading"
    for place, changed in product(range(3), ("", "kind", "default", "name")):
        more = authored(changed, place)
        schema = schema_of(Base).extended("hr", more)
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
    hr, custom = authored(), authored()
    schema = schema_of(Base).extended("hr", hr).extended("hrx", custom)
    data = filled(("hr", hr), ("hrx", custom))
    data |= {"hrx.one": 7}
    record = made(Base, data, schema)
    wrong = []
    for source, expected in (("hr", 1), ("hrx", 7), ("h", None), ("other", None)):
        answer = said(part_of, record, source, Grading)
        refusal = f"DefinitionError: {source}: is not a part declared by Grading"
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


class Other(Record):
    a: Declared[str] = field(TextField(max_length=3))
    b: Declared[int] = field(IntegerField(), default=1)


def test_every_schema_that_is_not_that_of_the_record() -> None:
    wrong = []
    a, b = schema_of(Base).members
    kind = TextField(max_length=3)
    wrong_ones = {
        "name": Schema("Base2", (a, b)),
        "first": Schema("Base", (Member("a", TextField(max_length=4)), b)),
        "second": Schema("Base", (a, Member("b", IntegerField(), default=2))),
        "equal": Schema("Base", (a, Member("b", IntegerField(), default=1))),
        "order": Schema("Base", (b, a)),
        "one": Schema("Base", (a,)),
        "more": Schema("Base", (a, b, Member("c", kind))),
    }
    for label, schema in wrong_ones.items():
        answer = said(record_from, Base, {"a": "q"}, schema)
        if label == "equal":
            expected = "made"
        else:
            expected = f"DefinitionError: {schema.name}: must be the schema of Base, "
            expected += "extended"
        if answer != expected:
            wrong.append((label, answer))
        elif expected == "made":
            record = made(Base, {"a": "q"}, schema)
            if held(record) != plain(("a", "q", True), ("b", 1, False)):
                wrong.append((label, held(record)))
    refusal = "DefinitionError: Other: must be the schema of Base, extended"
    for schema, expected in ((schema_of(Base), "made"), (schema_of(Other), refusal)):
        answer = said(record_from, Base, {"a": "q"}, schema)
        if answer != expected:
            wrong.append(("other", answer))
    assert not wrong, wrong


SOURCES = ("hr", "hrplus", "crm")
PARTS = ("a", "b", *(f"{s}.{n}" for s in SOURCES for n in ("one", "two", "three")))


def whole(changed: str = "", sources: tuple[str, ...] = SOURCES) -> Record:
    """Make a record of every source, maybe with one value changed."""
    data: dict[str, object] = {"a": "q", "b": 5}
    for number, source in enumerate(sources):
        data |= {f"{source}.one": number, f"{source}.two": "x", f"{source}.three": 3}
    if changed:
        data[changed] = "y" if changed.endswith(("a", "two")) else 77
    return made(Base, data, full_schema(sources))


def test_records_that_differ_in_one_value_only() -> None:
    others = [partial(whole, part) for part in PARTS]
    told_apart(*twice(whole, *others))
    for part in PARTS:
        told_apart(*twice(partial(whole, part), whole))
    # The same names and values under another source are other fields.
    for one, other in permutations(SOURCES, 2):
        told_apart(*twice(partial(whole, "", (one,)), partial(whole, "", (other,))))
    # Two sources hold a value each: swapped, it is another record.
    swapped = partial(whole, "", ("hrplus", "hr", "crm"))
    told_apart(*twice(whole, swapped))


def test_filled_in_or_said_makes_no_difference() -> None:
    wrong: list[object] = []
    told_apart(
        *twice(
            partial(made, Base, {"a": "q"}, schema_of(Base)),
            partial(made, Base, {"a": "q", "b": 2}, schema_of(Base)),
            partial(made, Other, {"a": "q"}, schema_of(Other)),
        )
    )
    said_one = made(Base, {"a": "q", "b": 1}, schema_of(Base))
    if said_one != made(Base, {"a": "q"}, schema_of(Base)):
        wrong.append("a default that was said")
    assert not wrong, wrong


def test_a_refusal_is_the_same_each_time() -> None:
    record = whole()
    other = schema_of(Other)
    good = partial(record_from, Base, {"a": "q"})
    words = "DefinitionError: Other: must be the schema of Base, extended"
    again(words, partial(record_from, Base, {"a": "q"}, other), good)
    for source in ("h", "hrp", "hrpluss", "cr", "c"):
        words = f"DefinitionError: {source}: is not a part declared by Grading"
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
    text = TextField(max_length=3)

    def build(source: str, name: str) -> Record:
        more = Schema("More", (Member(name, text),))
        schema = schema_of(Base).extended(source, more)
        return made(Base, {"a": "q", f"{source}.{name}": "x"}, schema)

    wrong = []
    for source, name, other in (("crm", "point", "points"), ("hr", "two", "twos")):
        for one, two in permutations((name, other)):
            told_apart(*twice(partial(build, source, one), partial(build, source, two)))
    assert not wrong, wrong[:3]


class Point(Record):
    point: Declared[str] = field(TextField(max_length=3))


class Points(Record):
    points: Declared[str] = field(TextField(max_length=3))


def test_a_part_with_a_name_that_begins_alike_is_refused() -> None:
    wrong = []
    for held_by, asked in permutations((Point, Points)):
        name = "point" if held_by is Point else "points"
        schema = schema_of(Base).extended("crm", schema_of(held_by))
        record = made(Base, {"a": "q", f"crm.{name}": "x"}, schema)
        words = f"DefinitionError: crm: is not a part declared by {asked.__name__}"
        again(
            words,
            partial(part_of, record, "crm", asked),
            partial(part_of, record, "crm", held_by),
        )
    assert not wrong, wrong


class Zeros(Record):
    a: Declared[int] = field(IntegerField(), default=0)
    b: Declared[str] = field(TextField(max_length=3), default="x")
    c: Declared[bool] = field(BooleanField(), default=False)
    d: Declared[int] = field(IntegerField(), default=5)


#: A value of a flag, and whether a value was given.
NO, YES = False, True


def test_nothing_said_or_by_default_is_a_value() -> None:
    schema = schema_of(Zeros)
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
        assert apart(gives(getattr, record, "a")) == apart(0)
        assert apart(gives(getattr, record, "c")) == apart(NO)


def _author_of_same() -> type[Record]:
    class Same(Record):
        a: Declared[int] = field(IntegerField())

    return Same


def test_classes_of_two_authors_are_two_classes() -> None:
    one, other = _author_of_same(), _author_of_same()
    told_apart(*twice(partial(one, a=1), partial(other, a=1)))


class Capital(Record):
    Point: Declared[str] = field(TextField(max_length=3))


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


class Tags(Record):
    a: Declared[int] = field(Tagged(1))


def test_a_part_that_python_calls_the_same_is_another() -> None:
    record = made(
        Base,
        {"a": "q", "crm.point": "x"},
        schema_of(Base).extended("crm", schema_of(Point)),
    )
    words = "DefinitionError: crm: is not a part declared by Capital"
    again(
        words,
        partial(part_of, record, "crm", Capital),
        partial(part_of, record, "crm", Point),
    )
    for source in ("CRM", "Crm"):
        words = f"DefinitionError: {source}: is not a part declared by Point"
        again(
            words,
            partial(part_of, record, source, Point),
            partial(part_of, record, "crm", Point),
        )
    for tag in (True, 1.0, 2):
        other = Schema("Tags", (Member("a", Tagged(tag)),))
        schema = schema_of(Base).extended("crm", other)
        record = made(Base, {"a": "q", "crm.a": 1}, schema)
        words = "DefinitionError: crm: is not a part declared by Tags"
        fine = schema_of(Base).extended("crm", schema_of(Tags))
        good = made(Base, {"a": "q", "crm.a": 1}, fine)
        again(
            words,
            partial(part_of, record, "crm", Tags),
            partial(part_of, good, "crm", Tags),
        )


def test_zero_is_no_schema() -> None:
    fits = partial(record_from, Base, {"a": "q"})
    for schema in (0, False, ""):
        assert said(record_from, Base, {"a": "q"}, schema) != "made", schema
    gives(fits)
