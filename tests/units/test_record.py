"""Records: made of accepted values only, typed, and never changed."""

import re
from collections import OrderedDict, UserDict
from collections.abc import Callable, Iterator, Mapping
from configparser import ConfigParser
from copy import copy, deepcopy
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, StrEnum
from functools import cache
from operator import eq, ne
from pickle import dumps, loads
from types import MappingProxyType
from typing import cast, override
from uuid import UUID
from weakref import WeakKeyDictionary

import pytest
from fixed import gives, refuses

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


@cache
def the_name() -> object:
    return TextField(max_length=9)


@cache
def example_class() -> type:
    NAME = gives(the_name)  # noqa: N806

    global Example  # noqa: PLW0603  # a copy by pickle looks it up by name

    class Example(Record):
        name: Declared[str] = field(NAME)
        note: Declared[str | None] = field(Nullable(NAME))
        size: Declared[int] = field(IntegerField(), default=1)
        more: Declared[str | None] = field(Nullable(NAME), default=None)

    return Example


@cache
def grading_class() -> type:
    class Grading(Record):
        """Declared by a module."""

        grade: Declared[str] = field(TextField(max_length=2))
        level: Declared[int] = field(IntegerField(), default=3)

    return Grading


@cache
def the_colours() -> object:
    NAME = gives(the_name)  # noqa: N806
    return Schema("Colours", (Member("shade", Nullable(NAME), default=None),))


@cache
def the_full() -> object:
    COLOURS = gives(the_colours)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    return (
        schema_of(Example)
        .extended("hr", schema_of(Grading))
        .extended("custom", COLOURS)
    )


def example() -> Record:
    Example = gives(example_class)  # noqa: N806
    return Example(name="a", note=None)


def test_a_record_gives_its_values() -> None:
    Example = gives(example_class)  # noqa: N806
    one = Example(name="a", note="n", size=2, more="m")
    assert (one.name, one.note, one.size, one.more) == ("a", "n", 2, "m")


def test_missing_null_and_default_stay_apart() -> None:
    Example = gives(example_class)  # noqa: N806
    claim = gives(
        eq,
        gives(values_of, example()),
        gives(
            Values,
            (
                gives(Value, "name", "a", given=True),
                gives(Value, "note", None, given=True),
                gives(Value, "size", 1, given=False),
                gives(Value, "more", None, given=False),
            ),
        ),
    )
    assert claim
    said = gives(values_of, Example(name="a", note=None, size=1, more=None))
    assert [one.given for one in said.items] == [True] * 4
    claim_2 = gives(eq, example().size, 1)
    assert claim_2
    assert example().more is None


WRONG = [
    (
        {},
        lambda: (
            gives(Refused, "name", (gives(IsMissing),)),
            gives(Refused, "note", (gives(IsMissing),)),
        ),
    ),
    (
        {"name": MISSING, "note": None},
        lambda: (gives(Refused, "name", (gives(IsMissing),)),),
    ),
    ({"name": None, "note": None}, lambda: (gives(Refused, "name", (gives(IsNull),)),)),
    ({"name": 1, "note": None}, lambda: (gives(Refused, "name", (gives(WrongType),)),)),
    (
        {"name": "a", "note": None, "size": None},
        lambda: (gives(Refused, "size", (gives(IsNull),)),),
    ),
    (
        {"name": "a", "note": None, "size": True},
        lambda: (gives(Refused, "size", (gives(WrongType),)),),
    ),
    (
        {"name": "a" * 10, "note": None, "extra": 1},
        lambda: (
            gives(Refused, "name", (gives(TooLong, maximum=9, actual=10),)),
            gives(UnknownField, "extra"),
        ),
    ),
]


@pytest.mark.parametrize(
    ("given", "errors"),
    WRONG,
    ids=[
        "given0-errors0",
        "given1-errors1",
        "given2-errors2",
        "given3-errors3",
        "given4-errors4",
        "given5-errors5",
        "given6-errors6",
    ],
)
def test_both_ways_refuse_the_same_with_everything_wrong(
    given: dict[str, object], errors: tuple[object, ...]
) -> None:
    Example = gives(example_class)  # noqa: N806
    errors = gives(errors)
    claim = gives(eq, gives(record_from, Example, given), gives(Rejected, errors))
    assert claim
    claim_2 = gives(
        eq, gives(gives(schema_of, Example).validate, given), gives(Rejected, errors)
    )
    assert claim_2
    refused = refuses(RecordError, Example, **given)
    assert refused.errors == errors


def test_the_message_names_the_faults_but_no_value() -> None:
    Example = gives(example_class)  # noqa: N806
    refused = refuses(RecordError, Example, name="secret text", extra="secret")
    assert str(refused) == ("Example: name TooLong, note IsMissing, extra UnknownField")


def test_both_ways_make_the_same_record() -> None:
    Example = gives(example_class)  # noqa: N806
    given = {"name": "a", "note": None}
    answer = gives(record_from, Example, given)
    claim = gives(eq, answer, gives(Accepted, example()))
    assert claim
    assert type(answer.value) is Example
    given["name"] = "b"
    claim_2 = gives(eq, answer.value.name, "a")
    assert claim_2


def test_a_field_may_be_called_self() -> None:
    NAME = gives(the_name)  # noqa: N806

    def declared_made() -> type:
        class Made(Record):
            self: Declared[str] = field(NAME)
            record: Declared[str] = field(NAME)

        return Made

    Made = gives(declared_made)  # noqa: N806

    assert Made(self="a", record="b").self == "a"


def test_records_are_equal_by_class_and_values() -> None:
    NAME = gives(the_name)  # noqa: N806
    Example = gives(example_class)  # noqa: N806

    def declared_other() -> type:
        class Other(Record):
            name: Declared[str] = field(NAME)
            note: Declared[str | None] = field(gives(Nullable, NAME))
            size: Declared[int] = field(gives(IntegerField), default=1)
            more: Declared[str | None] = field(gives(Nullable, NAME), default=None)

        return Other

    Other = gives(declared_other)  # noqa: N806

    claim = gives(eq, example(), Example(name="a", note=None, size=1))
    assert claim
    claim_2 = gives(hash, example())
    claim_3 = gives(hash, Example(name="a", note=None, size=1))
    assert claim_2 == claim_3
    claim_4 = gives(ne, example(), Example(name="b", note=None))
    assert claim_4
    claim_5 = gives(ne, example(), Other(name="a", note=None))
    assert claim_5
    claim_6 = gives(ne, example(), "a")
    assert claim_6
    assert {example(): 1}[example()] == 1


def test_a_record_does_not_show_its_values() -> None:
    claim = gives(repr, example())
    assert claim == "Example(name, note, size, more)"


@pytest.mark.parametrize("name", ["name", "more", "extra"])
def test_a_record_cannot_be_changed(name: str) -> None:
    one = example()
    refuses(AttributeError, setattr, one, name, "b")
    refuses(AttributeError, delattr, one, name)
    claim = gives(eq, one, example())
    assert claim
    assert not hasattr(one, "__dict__")


def test_a_copy_is_an_equal_record() -> None:
    for again in (copy, deepcopy, lambda one: loads(dumps(one))):  # noqa: S301
        claim_1_8 = gives(eq, again(example()), example())
        assert claim_1_8
        claim_2_8 = gives(
            eq, gives(values_of, again(example())), gives(values_of, example())
        )
        assert claim_2_8


def test_record_itself_cannot_be_made() -> None:
    refused = refuses(DefinitionError, Record)
    assert str(refused) == "Record: must have a field"


def test_a_declaration_reads_only_its_own_kind_of_record() -> None:
    Example = gives(example_class)  # noqa: N806

    def declared_other() -> type:
        class Other(Record):
            name: Declared[int] = field(gives(IntegerField))

        return Other

    Other = gives(declared_other)  # noqa: N806

    other = Other(name=1)
    refused = refuses(AttributeError, Example.name.__get__, other, Other)
    words = str(refused)
    claim_found = re.search(r"^only a record holds values$", words)
    assert claim_found


# Fields from elsewhere.

GIVEN = {"name": "a", "note": None, "hr.grade": "A1", "custom.shade": "red"}


def full() -> Record:
    Example = gives(example_class)  # noqa: N806
    FULL = gives(the_full)  # noqa: N806
    answer = gives(record_from, Example, GIVEN, FULL)
    assert isinstance(answer, Accepted)
    return answer.value


def test_a_record_holds_the_fields_of_every_source() -> None:
    Example = gives(example_class)  # noqa: N806
    one = full()
    assert type(one) is Example
    claim = gives(eq, one.name, "a")
    assert claim
    claim_2 = gives(eq, gives(gives(values_of, one).read, "hr.grade", str), "A1")
    assert claim_2
    claim_3 = gives(eq, gives(gives(values_of, one).read, "custom.shade", str), "red")
    assert claim_3
    claim_4 = gives(repr, one)
    assert claim_4 == (
        "Example(name, note, size, more, hr.grade, hr.level, custom.shade)"
    )
    claim_5 = gives(ne, one, example())
    assert claim_5


def test_a_module_gets_its_own_record() -> None:
    Grading = gives(grading_class)  # noqa: N806
    grading = gives(part_of, full(), "hr", Grading)
    claim = gives(eq, grading, Grading(grade="A1"))
    assert claim
    claim_2 = gives(
        eq, gives(values_of, grading), gives(values_of, Grading(grade="A1"))
    )
    assert claim_2


def test_added_fields_are_judged_alike() -> None:
    Example = gives(example_class)  # noqa: N806
    FULL = gives(the_full)  # noqa: N806
    given = {"name": "a", "note": None, "custom.shade": 1, "custom.more": 1}
    claim = gives(
        eq,
        gives(record_from, Example, given, FULL),
        gives(
            Rejected,
            (
                gives(Refused, "hr.grade", (gives(IsMissing),)),
                gives(Refused, "custom.shade", (gives(WrongType),)),
                gives(UnknownField, "custom.more"),
            ),
        ),
    )
    assert claim
    claim_2 = gives(
        eq,
        gives(record_from, Example, GIVEN),
        gives(
            Rejected,
            (gives(UnknownField, "hr.grade"), gives(UnknownField, "custom.shade")),
        ),
    )
    assert claim_2


@cache
def twin_class() -> type:
    class Twin(Record):
        """The same fields as ``Grading``, and still something else."""

        grade: Declared[str] = field(TextField(max_length=2))
        level: Declared[int] = field(IntegerField(), default=3)

    return Twin


def test_the_order_of_the_sources_does_not_matter() -> None:
    COLOURS = gives(the_colours)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    turned = gives(gives(schema_of, Example).extended, "custom", COLOURS)
    turned = gives(turned.extended, "hr", gives(schema_of, Grading))
    answer = gives(record_from, Example, GIVEN, turned)
    claim = gives(eq, answer, gives(Accepted, full()))
    assert claim
    assert isinstance(answer, Accepted)
    claim_2 = gives(hash, answer.value)
    claim_3 = gives(hash, full())
    assert claim_2 == claim_3


def test_a_schema_must_be_that_of_the_record() -> None:
    Grading = gives(grading_class)  # noqa: N806
    Twin = gives(twin_class)  # noqa: N806
    grading = gives(schema_of, Grading)
    refuses(DefinitionError, record_from, Twin, {"grade": "A"}, grading)


def test_the_schema_of_something_else_is_refused() -> None:
    Grading = gives(grading_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    COLOURS = gives(the_colours)  # noqa: N806
    for wrong in (
        gives(schema_of, Grading),
        gives(COLOURS.extended, "hr", gives(schema_of, Example)),
    ):
        refused = refuses(DefinitionError, record_from, Example, GIVEN, wrong)
        message = (
            f"{gives(format, wrong.name)}: must be the schema of Example, extended"
        )
        assert str(refused) == message


class Source(StrEnum):
    HR = "hr"


@pytest.mark.parametrize("source", ["", Source.HR, None])
def test_a_part_is_asked_for_by_the_name_of_a_source(source: object) -> None:
    Grading = gives(grading_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    for one, part in ((full(), Grading), (example(), Example)):
        refused = refuses(DefinitionError, part_of, one, source, part)
        said = "must be ASCII letters, digits and _, starting with a letter"
        assert str(refused) == f"{source}: {said}"


@cache
def same_names_class() -> type:
    class SameNames(Record):
        """The same names as ``Grading``, with another default."""

        grade: Declared[str] = field(TextField(max_length=2))
        level: Declared[int] = field(IntegerField(), default=4)

    return SameNames


@cache
def yes_class() -> type:
    class Yes(Record):
        on: Declared[bool] = field(BooleanField(), default=True)

    return Yes


@cache
def one_class() -> type:
    class One(Record):
        on: Declared[int] = field(IntegerField(), default=1)

    return One


def test_a_number_is_no_answer_to_a_question() -> None:
    One = gives(one_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    Yes = gives(yes_class)  # noqa: N806
    schema = gives(gives(schema_of, Example).extended, "one", gives(schema_of, One))
    answer = gives(record_from, Example, {"name": "a", "note": None}, schema)
    assert isinstance(answer, Accepted)
    claim = gives(eq, gives(part_of, answer.value, "one", One).on, 1)
    assert claim
    refuses(DefinitionError, part_of, answer.value, "one", Yes)


@cache
def other_types_class() -> type:
    class OtherTypes(Record):
        grade: Declared[int] = field(IntegerField())
        level: Declared[int] = field(IntegerField(), default=3)

    return OtherTypes


@pytest.mark.parametrize(
    ("source", "part"),
    [
        ("other", lambda: gives(grading_class)),
        ("custom", lambda: gives(grading_class)),
        ("h", lambda: gives(grading_class)),
        ("hr", lambda: gives(example_class)),
        ("hr", lambda: gives(same_names_class)),
        ("hr", lambda: gives(other_types_class)),
    ],
    ids=[
        "other-Grading",
        "custom-Grading",
        "h-Grading",
        "hr-Example",
        "hr-SameNames",
        "hr-OtherTypes",
    ],
)
def test_a_part_is_only_for_the_class_that_declared_it(
    source: str, part: type[Record]
) -> None:
    part = gives(part)
    whole = full()
    refused = refuses(DefinitionError, part_of, whole, source, part)
    assert str(refused) == f"{source}: is not a part declared by {part.__name__}"


@dataclass(frozen=True)
class Exact[T](FieldType[T, Absence]):
    """Takes one value only. ``Exact(1) == Exact(True)``, as Python has it."""

    allowed: T

    @override
    @property
    def value_type(self) -> type[object]:
        return type(self.allowed)

    @override
    def validate(self, value: object) -> Accepted[T] | Rejected[Absence]:
        fine = type(value) is type(self.allowed) and value == self.allowed
        return Accepted(self.allowed) if fine else absence(value)


@cache
def number_class() -> type:
    class Number(Record):
        only: Declared[int] = field(Exact(1))

    return Number


@cache
def truth_class() -> type:
    class Truth(Record):
        only: Declared[bool] = field(Exact(allowed=True))

    return Truth


def test_what_python_takes_for_equal_is_not_the_same_schema() -> None:
    Number = gives(number_class)  # noqa: N806
    Truth = gives(truth_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    claim = gives(eq, gives(schema_of, Number).members, gives(schema_of, Truth).members)
    assert claim
    for right, wrong, value in ((Number, Truth, 1), (Truth, Number, True)):
        posing = gives(Schema, wrong.__name__, gives(schema_of, right).members)
        refuses(DefinitionError, record_from, wrong, {"only": value}, posing)
        full = gives(gives(schema_of, Example).extended, "of", gives(schema_of, right))
        given = {"name": "a", "note": None, "of.only": value}
        answer = gives(record_from, Example, given, full)
        refuses(DefinitionError, part_of, answer.value, "of", wrong)
        claim_1_8 = gives(part_of, answer.value, "of", right).only
        assert claim_1_8 is value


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

        @override
        @property
        def value_type(self) -> type[str]:
            return str

        @override
        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return Accepted(value) if type(value) is str else absence(value)

    def declared_row() -> type:
        class Row(Record):
            x: Declared[str] = field(Marked(setting))

        return Row

    Row = gives(declared_row)  # noqa: N806

    doc = gives(define, "sample.row", 1, Row).doctype
    row = Row(x="a")
    for duplicate in (copy, deepcopy):
        copied = gives(duplicate, row)
        assert copied is row
        claim_1_8 = gives(doc.checked, copied)
        assert claim_1_8 is row
        claim_2_8 = gives(gives(duplicate, doc).checked, row)
        assert claim_2_8 is row
    claim = gives(
        eq,
        gives(
            define, "sample.row", 1, Row, schema=gives(deepcopy, gives(schema_of, Row))
        ).doctype,
        doc,
    )
    assert claim
    shot = gives(gives(Ref, doc, UUID(int=2)).at, doc, 1, row)
    claim_2 = gives(eq, gives(gives(deepcopy, shot).next, row).version, 2)
    assert claim_2


@pytest.mark.parametrize("duplicate", [copy, deepcopy])
def test_the_parts_of_a_schema_are_their_own_copies(
    duplicate: Callable[[object], object],
) -> None:
    def declared_row() -> type:
        class Row(Record):
            x: Declared[str] = field(gives(TextField, max_length=9))

        return Row

    Row = gives(declared_row)  # noqa: N806

    (member,) = gives(schema_of, Row).members
    for part in (member, member.field, Row.x):
        assert duplicate(part) is part


class Entries(Mapping[object, object]):
    """A mapping that is no dictionary, and counts how often it is looked at."""

    def __init__(self, entries: dict[object, object]) -> None:
        self.entries = entries
        self.looks: list[object] = []

    @override
    def __getitem__(self, name: object) -> object:
        self.looks.append(name)
        return self.entries[name]

    @override
    def __iter__(self) -> Iterator[object]:
        return iter(self.entries)

    @override
    def __len__(self) -> int:
        return len(self.entries)


class NotAsked(dict[object, object]):
    """A dictionary of the host that must not be asked for one entry."""

    @override
    def get(self, key: object, default: object = None) -> object:
        raise RuntimeError(key)


class Broken(Entries):
    @override
    def __iter__(self) -> Iterator[object]:
        raise RuntimeError


def both(given: object) -> object:
    """What ``Schema.validate`` and ``record_from`` say: the faults, or the values."""
    Example = gives(example_class)  # noqa: N806
    judged = gives(gives(schema_of, Example).validate, given)
    made = gives(record_from, Example, given)
    if isinstance(judged, Rejected):
        claim = gives(eq, made, judged)
        assert claim
        return judged.errors
    assert isinstance(made, Accepted)
    values = gives(values_of, made.value)
    claim = gives(eq, values, judged.value)
    assert claim
    return {one.name: one.value for one in values.items}


@pytest.mark.parametrize(
    "given",
    [None, [], [1], [("name", "a")], "", "ab", 3, object(), {"name"}, dict],
    ids=[
        "none",
        "empty list",
        "list",
        "pairs",
        "empty text",
        "text",
        "number",
        "object",
        "set",
        "class",
    ],
)
def test_what_is_no_mapping_is_the_wrong_type_and_nothing_else(given: object) -> None:
    claim = gives(eq, both(given), (gives(WrongType),))
    assert claim


@pytest.mark.parametrize(
    "given",
    [
        {1: "a"},
        {1: "a", "name": "a", "note": None},
        {"name": "a", None: 1, "note": None},
        {"name": "a", "note": None, b"name": "a"},
        {("name",): "a", "extra": 1},
        {"extra": 1, 2: "a", "other": 1},
        {"extra": 1, "other": 1, 2.0: "a"},
    ],
    ids=[
        "alone",
        "first",
        "middle",
        "last",
        "first beside unknown",
        "middle beside unknown",
        "last beside unknown",
    ],
)
def test_a_name_that_is_no_text_is_the_wrong_type_and_nothing_else(
    given: dict[object, object],
) -> None:
    for one in (given, Entries(given)):
        claim = gives(eq, both(one), (gives(WrongType),))
        assert claim


class Name(str):
    """Text of a class of the host."""

    __slots__ = ()


GOOD_GIVEN: dict[object, object] = {"name": "a", "note": None}


@pytest.mark.parametrize(
    "make",
    [dict, Entries, MappingProxyType, UserDict, OrderedDict, NotAsked],
    ids=["dict", "mapping", "proxy", "user dict", "ordered", "not asked"],
)
def test_every_mapping_of_names_is_judged(make: Callable[..., object]) -> None:
    held = {"name": "a", "note": None, "size": 1, "more": None}
    claim = gives(eq, both(gives(make, GOOD_GIVEN)), held)
    assert claim
    claim = gives(eq, both(gives(make, {Name("name"): "a", "note": None})), held)
    assert claim
    missing = (
        gives(Refused, "name", (gives(IsMissing),)),
        gives(Refused, "note", (gives(IsMissing),)),
    )
    claim = gives(eq, both(gives(make, {})), missing)
    assert claim


def test_a_mapping_that_raises_when_it_is_asked_for_a_missing_name() -> None:
    weak: WeakKeyDictionary[Name, object] = WeakKeyDictionary()
    missing = (
        gives(Refused, "name", (gives(IsMissing),)),
        gives(Refused, "note", (gives(IsMissing),)),
    )
    claim = gives(eq, both(weak), missing)
    assert claim
    claim = gives(eq, both(ConfigParser()), (*missing, gives(UnknownField, "DEFAULT")))
    assert claim


def test_a_mapping_is_looked_at_once() -> None:
    Example = gives(example_class)  # noqa: N806
    given = Entries(GOOD_GIVEN | {"extra": 1})
    gives(record_from, Example, given)
    assert given.looks == ["name", "note", "extra"]


def test_a_mapping_that_raises_by_itself_stays_the_hosts() -> None:
    Example = gives(example_class)  # noqa: N806
    given = Broken({})
    refuses(RuntimeError, gives(schema_of, Example).validate, given)
    refuses(RuntimeError, record_from, Example, given)


def test_the_message_names_a_wrong_type_of_what_was_given() -> None:
    def raised() -> None:
        record = "Example"
        raise RecordError(record, (WrongType(),))

    refused = refuses(RecordError, raised)
    claim = gives(str, refused)
    assert claim == "Example: WrongType"


class LastOfEach(dict[object, object]):
    """Keeps a list under each name and answers with its last one, as a web form."""

    @override
    def __getitem__(self, name: object) -> object:
        return cast("list[object]", super().__getitem__(name))[-1]


def test_a_dictionary_of_the_host_answers_for_its_own_entries() -> None:
    held = {"name": "a", "note": None, "size": 1, "more": None}
    claim = gives(eq, both(LastOfEach(name=["b", "a"], note=[None])), held)
    assert claim


class Refusing(Entries):
    @override
    def __getitem__(self, name: object) -> object:
        raise RuntimeError(name)


def test_what_a_mapping_raises_for_an_entry_stays_the_hosts() -> None:
    Example = gives(example_class)  # noqa: N806
    refuses(RuntimeError, record_from, Example, Refusing(GOOD_GIVEN))
