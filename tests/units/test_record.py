"""Records: made of accepted values only, typed, and never changed."""

import re
from collections.abc import Callable
from copy import copy, deepcopy
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, StrEnum
from pickle import dumps, loads
from uuid import UUID

import pytest
from fixed import tried

from dotmac_core.boolean_field import BooleanField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import (
    MISSING,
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
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Refused,
    Schema,
    UnknownField,
    schema_of,
)
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField, TooLong
from dotmac_core.values import Value, Values

NAME = TextField(max_length=9)


class Example(Record):
    name: Declared[str] = field(NAME)
    note: Declared[str | None] = field(Nullable(NAME))
    size: Declared[int] = field(IntegerField(), default=1)
    more: Declared[str | None] = field(Nullable(NAME), default=None)


class Grading(Record):
    """Declared by a module."""

    grade: Declared[str] = field(TextField(max_length=2))
    level: Declared[int] = field(IntegerField(), default=3)


COLOURS = Schema("Colours", (Member("shade", Nullable(NAME), default=None),))
FULL = schema_of(Example).extended("hr", schema_of(Grading)).extended("custom", COLOURS)


def example() -> Example:
    return Example(name="a", note=None)


def test_a_record_gives_its_values() -> None:
    one = Example(name="a", note="n", size=2, more="m")
    assert (one.name, one.note, one.size, one.more) == ("a", "n", 2, "m")


def test_missing_null_and_default_stay_apart() -> None:
    assert values_of(example()) == Values(
        (
            Value("name", "a", given=True),
            Value("note", None, given=True),
            Value("size", 1, given=False),
            Value("more", None, given=False),
        )
    )
    said = values_of(Example(name="a", note=None, size=1, more=None))
    assert [one.given for one in said.items] == [True] * 4
    assert example().size == 1
    assert example().more is None


WRONG = [
    ({}, (Refused("name", (IsMissing(),)), Refused("note", (IsMissing(),)))),
    ({"name": MISSING, "note": None}, (Refused("name", (IsMissing(),)),)),
    ({"name": None, "note": None}, (Refused("name", (IsNull(),)),)),
    ({"name": 1, "note": None}, (Refused("name", (WrongType(),)),)),
    ({"name": "a", "note": None, "size": None}, (Refused("size", (IsNull(),)),)),
    ({"name": "a", "note": None, "size": True}, (Refused("size", (WrongType(),)),)),
    (
        {"name": "a" * 10, "note": None, "extra": 1},
        (Refused("name", (TooLong(maximum=9, actual=10),)), UnknownField("extra")),
    ),
]


@pytest.mark.parametrize(("given", "errors"), WRONG)
def test_both_ways_refuse_the_same_with_everything_wrong(
    given: dict[str, object], errors: tuple[object, ...]
) -> None:
    assert record_from(Example, given) == Rejected(errors)
    assert schema_of(Example).validate(given) == Rejected(errors)
    refused = tried(Example, **given)
    assert isinstance(refused, RecordError)
    assert refused.errors == errors


def test_the_message_names_the_faults_but_no_value() -> None:
    refused = tried(Example, name="secret text", extra="secret")
    assert isinstance(refused, RecordError)
    assert str(refused) == ("Example: name TooLong, note IsMissing, extra UnknownField")


def test_both_ways_make_the_same_record() -> None:
    given = {"name": "a", "note": None}
    answer = record_from(Example, given)
    assert answer == Accepted(example())
    assert type(answer.value) is Example
    given["name"] = "b"
    assert answer.value.name == "a"


def test_a_field_may_be_called_self() -> None:
    class Made(Record):
        self: Declared[str] = field(NAME)
        record: Declared[str] = field(NAME)

    assert Made(self="a", record="b").self == "a"


def test_records_are_equal_by_class_and_values() -> None:
    class Other(Record):
        name: Declared[str] = field(NAME)
        note: Declared[str | None] = field(Nullable(NAME))
        size: Declared[int] = field(IntegerField(), default=1)
        more: Declared[str | None] = field(Nullable(NAME), default=None)

    assert example() == Example(name="a", note=None, size=1)
    assert hash(example()) == hash(Example(name="a", note=None, size=1))
    assert example() != Example(name="b", note=None)
    assert example() != Other(name="a", note=None)
    assert example() != "a"
    assert {example(): 1}[example()] == 1


def test_a_record_does_not_show_its_values() -> None:
    assert repr(example()) == "Example(name, note, size, more)"


@pytest.mark.parametrize("name", ["name", "more", "extra"])
def test_a_record_cannot_be_changed(name: str) -> None:
    one = example()
    with pytest.raises(AttributeError):
        setattr(one, name, "b")
    with pytest.raises(AttributeError):
        delattr(one, name)
    assert one == example()
    assert not hasattr(one, "__dict__")


def test_a_copy_is_an_equal_record() -> None:
    for again in (copy, deepcopy, lambda one: loads(dumps(one))):  # noqa: S301
        assert again(example()) == example()
        assert values_of(again(example())) == values_of(example())


def test_record_itself_cannot_be_made() -> None:
    with pytest.raises(DefinitionError) as refused:
        Record()
    assert str(refused.value) == "Record: must have a field"


def test_a_declaration_reads_only_its_own_kind_of_record() -> None:
    class Other(Record):
        name: Declared[int] = field(IntegerField())

    other = Other(name=1)
    raised = tried(Example.name.__get__, other, Other)
    assert isinstance(raised, AttributeError)
    assert re.search(r"^only a record holds values$", str(raised))


# Fields from elsewhere.

GIVEN = {"name": "a", "note": None, "hr.grade": "A1", "custom.shade": "red"}


def full() -> Example:
    answer = record_from(Example, GIVEN, FULL)
    assert isinstance(answer, Accepted)
    return answer.value


def test_a_record_holds_the_fields_of_every_source() -> None:
    one = full()
    assert type(one) is Example
    assert one.name == "a"
    assert values_of(one).read("hr.grade", str) == "A1"
    assert values_of(one).read("custom.shade", str) == "red"
    assert repr(one) == (
        "Example(name, note, size, more, hr.grade, hr.level, custom.shade)"
    )
    assert one != example()


def test_a_module_gets_its_own_record() -> None:
    grading = part_of(full(), "hr", Grading)
    assert grading == Grading(grade="A1")
    assert values_of(grading) == values_of(Grading(grade="A1"))


def test_added_fields_are_judged_alike() -> None:
    given = {"name": "a", "note": None, "custom.shade": 1, "custom.more": 1}
    assert record_from(Example, given, FULL) == Rejected(
        (
            Refused("hr.grade", (IsMissing(),)),
            Refused("custom.shade", (WrongType(),)),
            UnknownField("custom.more"),
        )
    )
    assert record_from(Example, GIVEN) == Rejected(
        (UnknownField("hr.grade"), UnknownField("custom.shade"))
    )


class Twin(Record):
    """The same fields as ``Grading``, and still something else."""

    grade: Declared[str] = field(TextField(max_length=2))
    level: Declared[int] = field(IntegerField(), default=3)


def test_the_order_of_the_sources_does_not_matter() -> None:
    turned = schema_of(Example).extended("custom", COLOURS)
    turned = turned.extended("hr", schema_of(Grading))
    answer = record_from(Example, GIVEN, turned)
    assert answer == Accepted(full())
    assert isinstance(answer, Accepted)
    assert hash(answer.value) == hash(full())


def test_a_schema_must_be_that_of_the_record() -> None:
    grading = schema_of(Grading)
    with pytest.raises(DefinitionError):
        record_from(Twin, {"grade": "A"}, grading)


def test_the_schema_of_something_else_is_refused() -> None:
    for wrong in (schema_of(Grading), COLOURS.extended("hr", schema_of(Example))):
        with pytest.raises(DefinitionError) as refused:
            record_from(Example, GIVEN, wrong)
        assert str(refused.value) == (
            f"{wrong.name}: must be the schema of Example, extended"
        )


class Source(StrEnum):
    HR = "hr"


@pytest.mark.parametrize("source", ["", Source.HR, None])
def test_a_part_is_asked_for_by_the_name_of_a_source(source: object) -> None:
    for one, part in ((full(), Grading), (example(), Example)):
        with pytest.raises(DefinitionError) as refused:
            part_of(one, source, part)
        said = "must be ASCII letters, digits and _, starting with a letter"
        assert str(refused.value) == f"{source}: {said}"


class SameNames(Record):
    """The same names as ``Grading``, with another default."""

    grade: Declared[str] = field(TextField(max_length=2))
    level: Declared[int] = field(IntegerField(), default=4)


class Yes(Record):
    on: Declared[bool] = field(BooleanField(), default=True)


class One(Record):
    on: Declared[int] = field(IntegerField(), default=1)


def test_a_number_is_no_answer_to_a_question() -> None:
    schema = schema_of(Example).extended("one", schema_of(One))
    answer = record_from(Example, {"name": "a", "note": None}, schema)
    assert isinstance(answer, Accepted)
    assert part_of(answer.value, "one", One).on == 1
    with pytest.raises(DefinitionError):
        part_of(answer.value, "one", Yes)


class OtherTypes(Record):
    grade: Declared[int] = field(IntegerField())
    level: Declared[int] = field(IntegerField(), default=3)


@pytest.mark.parametrize(
    ("source", "part"),
    [
        ("other", Grading),
        ("custom", Grading),
        ("h", Grading),
        ("hr", Example),
        ("hr", SameNames),
        ("hr", OtherTypes),
    ],
)
def test_a_part_is_only_for_the_class_that_declared_it(
    source: str, part: type[Record]
) -> None:
    whole = full()
    with pytest.raises(DefinitionError) as refused:
        part_of(whole, source, part)
    assert str(refused.value) == f"{source}: is not a part declared by {part.__name__}"


@dataclass(frozen=True)
class Exact[T](FieldType[T, Absence]):
    """Takes one value only. ``Exact(1) == Exact(True)``, as Python has it."""

    allowed: T

    @property
    def value_type(self) -> type[object]:
        return type(self.allowed)

    def validate(self, value: object) -> Accepted[T] | Rejected[Absence]:
        fine = type(value) is type(self.allowed) and value == self.allowed
        return Accepted(self.allowed) if fine else absence(value)


class Number(Record):
    only: Declared[int] = field(Exact(1))


class Truth(Record):
    only: Declared[bool] = field(Exact(allowed=True))


def test_what_python_takes_for_equal_is_not_the_same_schema() -> None:
    assert schema_of(Number).members == schema_of(Truth).members
    for right, wrong, value in ((Number, Truth, 1), (Truth, Number, True)):
        posing = Schema(wrong.__name__, schema_of(right).members)
        with pytest.raises(DefinitionError):
            record_from(wrong, {"only": value}, posing)
        full = schema_of(Example).extended("of", schema_of(right))
        given = {"name": "a", "note": None, "of.only": value}
        answer = record_from(Example, given, full)
        with pytest.raises(DefinitionError):
            part_of(answer.value, "of", wrong)
        assert part_of(answer.value, "of", right).only is value


class Colour(Enum):
    """Its values are markers: each is itself only."""

    RED = object()


@dataclass(frozen=True)
class Note:
    part: object


@pytest.mark.parametrize(
    "setting",
    [
        object(),
        Colour.RED,
        frozenset({Note(float("nan"))}),
        frozenset({Note(Decimal("NaN"))}),
        UUID(int=1, is_safe="safe"),
    ],
    ids=["marker", "choice", "no number", "no decimal", "odd UUID"],
)
def test_a_copy_still_belongs_to_its_kind(setting: object) -> None:
    @dataclass(frozen=True)
    class Marked(FieldType[str, Absence]):
        setting: object

        @property
        def value_type(self) -> type[str]:
            return str

        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return Accepted(value) if type(value) is str else absence(value)

    class Row(Record):
        x: Declared[str] = field(Marked(setting))

    doc = define("sample.row", 1, Row).doctype
    row = Row(x="a")
    for duplicate in (copy, deepcopy):
        assert duplicate(row) is row
        assert doc.checked(duplicate(row)) is row
        assert duplicate(doc).checked(row) is row
    assert define("sample.row", 1, Row, schema=deepcopy(schema_of(Row))).doctype == doc
    shot = Ref(doc, UUID(int=2)).at(doc, 1, row)
    assert deepcopy(shot).next(row).version == 2


@pytest.mark.parametrize("duplicate", [copy, deepcopy])
def test_the_parts_of_a_schema_are_their_own_copies(
    duplicate: Callable[[object], object],
) -> None:
    class Row(Record):
        x: Declared[str] = field(TextField(max_length=9))

    (member,) = schema_of(Row).members
    for part in (member, member.field, Row.x):
        assert duplicate(part) is part
