"""Native fields, those of a module, and those made from data, in one schema."""

import re
from datetime import UTC, date, datetime
from decimal import Decimal
from functools import cache, partial
from operator import eq, getitem
from typing import override

import pytest
from fixed import assert_fixed, gives, read, refuses

from dotmac_core.boolean_field import BooleanField
from dotmac_core.date_field import DateField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.schema import (
    Member,
    Record,
    Refused,
    Schema,
    UnknownField,
    check_kind,
    schema_of,
)
from dotmac_core.text_field import IsEmpty, TextField
from dotmac_core.values import Value, Values


@cache
def example_class() -> type:
    class Example(Record):
        name: Declared[str] = field(TextField(max_length=9))

    return Example


@cache
def capitals_class() -> type:
    class Example(Record):
        Shade: Declared[str] = field(TextField(max_length=9))

    return Example


@cache
def grading_class() -> type:
    class Grading(Record):
        """Declared by a module that knows nothing of ``Example``."""

        grade: Declared[str] = field(TextField(max_length=2))
        name: Declared[str | None] = field(
            Nullable(TextField(max_length=9)), default=None
        )

    return Grading


def from_data() -> Schema:
    """What will later come from stored definitions."""
    stored = [("shade", "text", 5, None), ("size", "number", 0, 1)]
    kinds = {
        "text": lambda limit: gives(Nullable, gives(TextField, max_length=limit)),
        "number": lambda limit: gives(IntegerField, minimum=limit),
    }
    return gives(
        Schema,
        "Colours",
        tuple(
            gives(Member, name, kinds[kind](limit), default=default)
            for name, kind, limit, default in stored
        ),
    )


def full() -> Schema:
    Grading = gives(grading_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    return gives(
        gives(
            gives(schema_of, Example).extended, "hr", gives(schema_of, Grading)
        ).extended,
        "custom",
        from_data(),
    )


def test_the_original_stays_as_it_was() -> None:
    Example = gives(example_class)  # noqa: N806
    before = gives(schema_of, Example)
    full()
    claim = gives(schema_of, Example)
    assert claim is before
    claim_2 = gives(
        eq,
        before,
        gives(
            Schema, "Example", (gives(Member, "name", gives(TextField, max_length=9)),)
        ),
    )
    assert claim_2
    claim_3 = gives(
        eq,
        gives(before.validate, {"name": "a", "hr.grade": "A"}),
        gives(Rejected, (gives(UnknownField, "hr.grade"),)),
    )
    assert claim_3


def test_every_field_says_where_it_comes_from() -> None:
    schema = full()
    claim = gives(eq, schema.name, "Example")
    assert claim
    claim_2 = [(one.source, one.name, read(one, "key")) for one in schema.members]
    assert claim_2 == [
        ("", "name", "name"),
        ("hr", "grade", "hr.grade"),
        ("hr", "name", "hr.name"),
        ("custom", "shade", "custom.shade"),
        ("custom", "size", "custom.size"),
    ]


def test_a_part_is_exactly_what_was_declared() -> None:
    Example = gives(example_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    schema = full()
    claim = gives(eq, gives(schema.part, ""), gives(schema_of, Example).members)
    assert claim
    claim_2 = gives(eq, gives(schema.part, "hr"), gives(schema_of, Grading).members)
    assert claim_2
    claim_3 = gives(eq, gives(schema.part, "custom"), from_data().members)
    assert claim_3
    claim_4 = gives(eq, gives(schema.part, "other"), ())
    assert claim_4


def test_all_sources_are_judged_alike() -> None:
    given = {"name": "a", "hr.grade": "A1", "custom.shade": None}
    claim = gives(
        eq,
        gives(full().validate, given),
        gives(
            Accepted,
            gives(
                Values,
                (
                    gives(Value, "name", "a", given=True),
                    gives(Value, "hr.grade", "A1", given=True),
                    gives(Value, "hr.name", None, given=False),
                    gives(Value, "custom.shade", None, given=True),
                    gives(Value, "custom.size", 1, given=False),
                ),
            ),
        ),
    )
    assert claim
    given = {"hr.grade": "", "custom.size": None, "size": 1, "hr.more": 1}
    claim_2 = gives(
        eq,
        gives(full().validate, given),
        gives(
            Rejected,
            (
                gives(Refused, "name", (gives(IsMissing),)),
                gives(Refused, "hr.grade", (gives(IsEmpty),)),
                gives(Refused, "custom.size", (gives(IsNull),)),
                gives(UnknownField, "size"),
                gives(UnknownField, "hr.more"),
            ),
        ),
    )
    assert claim_2


def test_an_added_field_can_be_looked_into() -> None:
    size = gives(getitem, full().members, -1)
    claim = read(size, "value_type")
    assert claim is int
    claim_2 = gives(eq, size.default, 1)
    assert claim_2
    claim_3 = not read(size, "takes_null")
    assert claim_3
    claim_4 = not read(size, "required")
    assert claim_4
    claim_5 = gives(eq, read(size, "basic"), gives(IntegerField, minimum=0))
    assert claim_5


def test_the_order_of_extending_is_the_order_of_the_members() -> None:
    Grading = gives(grading_class)  # noqa: N806
    Example = gives(example_class)  # noqa: N806
    turned = gives(
        gives(gives(schema_of, Example).extended, "custom", from_data()).extended,
        "hr",
        gives(schema_of, Grading),
    )
    assert [one.source for one in turned.members] == [
        "",
        "custom",
        "custom",
        "hr",
        "hr",
    ]


NAMED = "must be ASCII letters, digits and _, starting with a letter"
BAD_NAMES = [
    "",
    "_a",
    "1a",
    "a.b",
    "a b",
    "größe",
    "a-b",
    "a\n",
    " a",
    "\u212a",
    None,
    5,
]


@pytest.mark.parametrize("source", BAD_NAMES)
def test_a_wrong_source_is_refused(source: object) -> None:
    Example = gives(example_class)  # noqa: N806
    Grading = gives(grading_class)  # noqa: N806
    schema_of_made = gives(schema_of, Example)
    schema_of_3 = gives(schema_of, Grading)
    refused = refuses(DefinitionError, schema_of_made.extended, source, schema_of_3)
    assert str(refused) == f"{source}: {NAMED}"


@pytest.mark.parametrize("name", BAD_NAMES)
def test_a_wrong_name_from_data_is_refused(name: object) -> None:
    text_field = gives(TextField, max_length=1)
    refused = refuses(DefinitionError, Member, name, text_field)
    assert str(refused) == f"{name}: {NAMED}"


@pytest.mark.parametrize("source", BAD_NAMES[1:])
def test_a_member_with_a_wrong_source_is_refused(source: str) -> None:
    text_field = gives(TextField, max_length=1)
    refused = refuses(DefinitionError, Member, "shade", text_field, source=source)
    assert str(refused) == f"{source}: {NAMED}"


class Sly(str):
    __slots__ = ()

    def __ne__(self, other: object) -> bool:
        return False

    __hash__ = str.__hash__


class EqualToAll(type(FieldType)):
    def __eq__(cls, other: object) -> bool:
        return True

    __hash__ = type.__hash__


class Pretender(FieldType[str, str], metaclass=EqualToAll):
    """Says that it is every other kind."""

    @override
    @property
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[str]:
        return Accepted("a") if value else Rejected(("no",))


def test_nothing_gets_in_by_saying_it_is_equal() -> None:
    text_field = gives(TextField, max_length=1)
    sly = Sly("bad.name")
    refuses(DefinitionError, Member, "shade", text_field, source=sly)
    for kind in (Pretender(), gives(Nullable, Pretender())):
        refuses(DefinitionError, Member, "shade", kind)


def test_a_source_is_used_once_and_has_no_sources_itself() -> None:
    Example = gives(example_class)  # noqa: N806
    full_made = full()
    from_data_made = from_data()
    refused = refuses(DefinitionError, full_made.extended, "hr", from_data_made)
    assert str(refused) == "hr: is already a source"
    schema_of_made = gives(schema_of, Example)
    full_3 = full()
    refused = refuses(DefinitionError, schema_of_made.extended, "more", full_3)
    assert str(refused) == "more: must not have sources itself"


class Changeable(FieldType[str, str]):
    """A kind whose rule can be changed afterwards."""

    limit = 1

    @override
    @property
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[str]:
        return Accepted("a") if value else Rejected(("no",))


@pytest.mark.parametrize(
    "kind",
    [
        lambda: None,
        lambda: "text",
        lambda: TextField,
        lambda: gives(Changeable),
        lambda: gives(Nullable, Changeable()),
    ],
    ids=["NoneType", "str", "ABCMeta", "Changeable", "Nullable"],
)
def test_from_data_only_fields_that_cannot_change_are_taken(kind: object) -> None:
    kind = gives(kind)
    refused = refuses(DefinitionError, Member, "shade", kind)
    change = " that can't change" if isinstance(kind, FieldType) else ""
    assert str(refused) == f"shade: must be a field{change}"


@pytest.mark.parametrize("default", ["", "abc", 5, None, True])
def test_a_default_from_data_is_judged_too(default: object) -> None:
    text_field = gives(TextField, max_length=2)
    refused = refuses(DefinitionError, Member, "shade", text_field, default=default)
    said = "shade: the default must be a value that the field accepts"
    assert str(refused) == said


@pytest.mark.parametrize("name", ["", "a b", None, 5])
def test_a_schema_from_data_has_a_name(name: object) -> None:
    member = gives(Member, "a", gives(BooleanField))
    refused = refuses(DefinitionError, Schema, name, (member,))
    assert str(refused) == f"{name}: must be a name"


@pytest.mark.parametrize(
    "members",
    [
        lambda: None,
        list,
        lambda: [gives(Member, "a", gives(BooleanField))],
        lambda: (1,),
    ],
    ids=["None", "members1", "members2", "members3"],
)
def test_a_schema_from_data_holds_members_only(members: object) -> None:
    members = gives(members)
    refused = refuses(DefinitionError, Schema, "Loose", members)
    assert str(refused) == "Loose: must have a tuple of members"


def test_a_schema_from_data_has_members_each_name_once() -> None:
    refused = refuses(DefinitionError, Schema, "Empty", ())
    assert str(refused) == "Empty: must have a field"
    one = gives(Member, "shade", gives(BooleanField))
    member = gives(Member, "shade", gives(IntegerField))
    refused = refuses(DefinitionError, Schema, "Twice", (one, member))
    assert str(refused) == "shade: must be there once"


def test_reading_by_name_checks_the_type() -> None:
    schema = gives(
        full().extended,
        "more",
        gives(
            Schema,
            "More",
            (
                gives(Member, "yes", gives(BooleanField)),
                gives(Member, "day", gives(DateField)),
            ),
        ),
    )
    outcome = gives(
        schema.validate,
        {"name": "a", "hr.grade": "A", "more.yes": True, "more.day": date(2026, 1, 1)},
    )
    assert isinstance(outcome, Accepted)
    values = outcome.value
    claim = gives(eq, gives(values.read, "name", str), "a")
    assert claim
    claim_2 = gives(eq, gives(values.read, "custom.size", int), 1)
    assert claim_2
    claim_3 = gives(values.read, "custom.shade", str)
    assert claim_3 is None
    claim_4 = gives(values.read, "more.yes", bool)
    assert claim_4 is True
    for key, wrong in (
        ("name", int),
        ("more.yes", int),
        ("more.day", datetime),
        ("custom.size", Decimal),
        ("custom.size", object),
    ):
        refused = refuses(TypeError, values.read, key, wrong)
        words = str(refused)
        claim_found = re.search(f"^{key} is not of type {wrong.__name__}$", words)
        assert claim_found
    refused = refuses(KeyError, values.read, "shade", str)


def test_a_moment_is_not_read_as_a_day() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    values_made = gives(Values, (gives(Value, "at", now, given=True),))
    refuses(TypeError, values_made.read, "at", date)


def test_missing_null_and_default_stay_apart_for_added_fields() -> None:
    schema = full()
    for given, shade, size in (
        ({}, (None, False), (1, False)),
        ({"custom.shade": MISSING}, (None, False), (1, False)),
        ({"custom.shade": None, "custom.size": 1}, (None, True), (1, True)),
    ):
        outcome = gives(schema.validate, {"name": "a", "hr.grade": "A"} | given)
        assert isinstance(outcome, Accepted)
        found = {one.name: (one.value, one.given) for one in outcome.value.items}
        assert found["custom.shade"] == shade
        assert found["custom.size"] == size


def test_an_extended_schema_cannot_be_changed() -> None:
    assert_fixed(full())
    assert_fixed(gives(getitem, full().members, -1))


@pytest.mark.parametrize("name", [10**5000, (10**5000,)], ids=["int", "tuple"])
def test_a_name_that_can_not_be_shown_is_refused_too(name: object) -> None:
    what = type(name).__name__
    member = gives(Member, "a", gives(BooleanField))
    boolean_field = gives(BooleanField)
    for made, rule in (
        (partial(Schema, name, (member,)), "must be a name"),
        (
            partial(Member, name, boolean_field),
            "must be ASCII letters, digits and _, starting with a letter",
        ),
    ):
        refused = refuses(DefinitionError, made)
        assert str(refused) == f"{what}: {rule}"


def test_a_source_is_asked_for_as_it_is_written() -> None:
    plain = gives(Member, "shade", gives(TextField, max_length=1))
    one = gives(Schema, "Colours", (plain,))
    more = gives(one.extended, "K", one)
    for near in ("K ", " K", "\u212a"):
        same = gives(eq, gives(more.part, near), ())
        assert same


@pytest.mark.parametrize("near", [" K", "K ", "\u212a"])
def test_a_name_near_a_field_is_unknown(near: str) -> None:
    text_field = gives(TextField, max_length=1)
    one = gives(Schema, "Colours", (gives(Member, "K", text_field),))
    missing = gives(Refused, "K", (gives(IsMissing),))
    faults = (missing, gives(UnknownField, near))
    same = gives(eq, gives(one.validate, {near: "x"}), gives(Rejected, faults))
    assert same


@pytest.mark.parametrize("name", ["Shade", "Shade ", "\u212a"])
def test_a_field_that_is_refused_is_named_as_it_was_given(name: str) -> None:
    refused = refuses(DefinitionError, check_kind, name, 1)
    assert str(refused) == f"{name}: must be a field"


@pytest.mark.parametrize("name", [" Colours", "Colours "])
def test_space_around_the_name_of_a_record_is_refused(name: str) -> None:
    plain = gives(Member, "shade", gives(TextField, max_length=1))
    refused = refuses(DefinitionError, Schema, name, (plain,))
    assert str(refused) == f"{name}: must be a name"


def test_a_name_with_capitals_reads_its_value() -> None:
    capitals = gives(capitals_class)
    record = gives(capitals, Shade="red")
    held = read(record, "Shade")
    assert held == "red"
