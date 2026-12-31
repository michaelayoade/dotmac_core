"""Native fields, those of a module, and those made from data, in one schema."""

import re
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from fixed import assert_fixed, tried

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
    schema_of,
)
from dotmac_core.text_field import IsEmpty, TextField
from dotmac_core.values import Value, Values


class Example(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Grading(Record):
    """Declared by a module that knows nothing of ``Example``."""

    grade: Declared[str] = field(TextField(max_length=2))
    name: Declared[str | None] = field(Nullable(TextField(max_length=9)), default=None)


def from_data() -> Schema:
    """What will later come from stored definitions."""
    stored = [("shade", "text", 5, None), ("size", "number", 0, 1)]
    kinds = {
        "text": lambda limit: Nullable(TextField(max_length=limit)),
        "number": lambda limit: IntegerField(minimum=limit),
    }
    return Schema(
        "Colours",
        tuple(
            Member(name, kinds[kind](limit), default=default)
            for name, kind, limit, default in stored
        ),
    )


def full() -> Schema:
    return (
        schema_of(Example)
        .extended("hr", schema_of(Grading))
        .extended("custom", from_data())
    )


def test_the_original_stays_as_it_was() -> None:
    before = schema_of(Example)
    full()
    assert schema_of(Example) is before
    assert before == Schema("Example", (Member("name", TextField(max_length=9)),))
    assert before.validate({"name": "a", "hr.grade": "A"}) == Rejected(
        (UnknownField("hr.grade"),)
    )


def test_every_field_says_where_it_comes_from() -> None:
    schema = full()
    assert schema.name == "Example"
    assert [(one.source, one.name, one.key) for one in schema.members] == [
        ("", "name", "name"),
        ("hr", "grade", "hr.grade"),
        ("hr", "name", "hr.name"),
        ("custom", "shade", "custom.shade"),
        ("custom", "size", "custom.size"),
    ]


def test_a_part_is_exactly_what_was_declared() -> None:
    schema = full()
    assert schema.part("") == schema_of(Example).members
    assert schema.part("hr") == schema_of(Grading).members
    assert schema.part("custom") == from_data().members
    assert schema.part("other") == ()


def test_all_sources_are_judged_alike() -> None:
    given = {"name": "a", "hr.grade": "A1", "custom.shade": None}
    assert full().validate(given) == Accepted(
        Values(
            (
                Value("name", "a", given=True),
                Value("hr.grade", "A1", given=True),
                Value("hr.name", None, given=False),
                Value("custom.shade", None, given=True),
                Value("custom.size", 1, given=False),
            )
        )
    )
    given = {"hr.grade": "", "custom.size": None, "size": 1, "hr.more": 1}
    assert full().validate(given) == Rejected(
        (
            Refused("name", (IsMissing(),)),
            Refused("hr.grade", (IsEmpty(),)),
            Refused("custom.size", (IsNull(),)),
            UnknownField("size"),
            UnknownField("hr.more"),
        )
    )


def test_an_added_field_can_be_looked_into() -> None:
    size = full().members[-1]
    assert size.value_type is int
    assert size.default == 1
    assert not size.takes_null
    assert not size.required
    assert size.basic == IntegerField(minimum=0)


def test_the_order_of_extending_is_the_order_of_the_members() -> None:
    turned = (
        schema_of(Example)
        .extended("custom", from_data())
        .extended("hr", schema_of(Grading))
    )
    assert [one.source for one in turned.members] == [
        "",
        "custom",
        "custom",
        "hr",
        "hr",
    ]


NAMED = "must be ASCII letters, digits and _, starting with a letter"
BAD_NAMES = ["", "_a", "1a", "a.b", "a b", "größe", "a-b", "a\n", None, 5]


@pytest.mark.parametrize("source", BAD_NAMES)
def test_a_wrong_source_is_refused(source: object) -> None:
    schema_of_made = schema_of(Example)
    schema_of_3 = schema_of(Grading)
    refused = tried(schema_of_made.extended, source, schema_of_3)
    assert isinstance(refused, DefinitionError)
    assert str(refused) == f"{source}: {NAMED}"


@pytest.mark.parametrize("name", BAD_NAMES)
def test_a_wrong_name_from_data_is_refused(name: object) -> None:
    text_field = TextField(max_length=1)
    with pytest.raises(DefinitionError) as refused:
        Member(name, text_field)
    assert str(refused.value) == f"{name}: {NAMED}"


@pytest.mark.parametrize("source", BAD_NAMES[1:])
def test_a_member_with_a_wrong_source_is_refused(source: str) -> None:
    text_field = TextField(max_length=1)
    with pytest.raises(DefinitionError) as refused:
        Member("shade", text_field, source=source)
    assert str(refused.value) == f"{source}: {NAMED}"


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

    @property
    def value_type(self) -> type[str]:
        return str

    def validate(self, value: object) -> Accepted[str] | Rejected[str]:
        return Accepted("a") if value else Rejected(("no",))


def test_nothing_gets_in_by_saying_it_is_equal() -> None:
    text_field = TextField(max_length=1)
    sly = Sly("bad.name")
    with pytest.raises(DefinitionError):
        Member("shade", text_field, source=sly)
    for kind in (Pretender(), Nullable(Pretender())):
        with pytest.raises(DefinitionError):
            Member("shade", kind)


def test_a_source_is_used_once_and_has_no_sources_itself() -> None:
    full_made = full()
    from_data_made = from_data()
    refused = tried(full_made.extended, "hr", from_data_made)
    assert isinstance(refused, DefinitionError)
    assert str(refused) == "hr: is already a source"
    schema_of_made = schema_of(Example)
    full_3 = full()
    refused = tried(schema_of_made.extended, "more", full_3)
    assert isinstance(refused, DefinitionError)
    assert str(refused) == "more: must not have sources itself"


class Changeable(FieldType[str, str]):
    """A kind whose rule can be changed afterwards."""

    limit = 1

    @property
    def value_type(self) -> type[str]:
        return str

    def validate(self, value: object) -> Accepted[str] | Rejected[str]:
        return Accepted("a") if value else Rejected(("no",))


@pytest.mark.parametrize(
    "kind",
    [None, "text", TextField, Changeable(), Nullable(Changeable())],
    ids=lambda one: type(one).__name__,
)
def test_from_data_only_fields_that_cannot_change_are_taken(kind: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Member("shade", kind)
    change = " that can't change" if isinstance(kind, FieldType) else ""
    assert str(refused.value) == f"shade: must be a field{change}"


@pytest.mark.parametrize("default", ["", "abc", 5, None, True])
def test_a_default_from_data_is_judged_too(default: object) -> None:
    text_field = TextField(max_length=2)
    with pytest.raises(DefinitionError) as refused:
        Member("shade", text_field, default=default)
    said = "shade: the default must be a value that the field accepts"
    assert str(refused.value) == said


@pytest.mark.parametrize("name", ["", "a b", None, 5])
def test_a_schema_from_data_has_a_name(name: object) -> None:
    member = Member("a", BooleanField())
    with pytest.raises(DefinitionError) as refused:
        Schema(name, (member,))
    assert str(refused.value) == f"{name}: must be a name"


@pytest.mark.parametrize("members", [None, [], [Member("a", BooleanField())], (1,)])
def test_a_schema_from_data_holds_members_only(members: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Schema("Loose", members)
    assert str(refused.value) == "Loose: must have a tuple of members"


def test_a_schema_from_data_has_members_each_name_once() -> None:
    with pytest.raises(DefinitionError) as refused:
        Schema("Empty", ())
    assert str(refused.value) == "Empty: must have a field"
    one = Member("shade", BooleanField())
    member = Member("shade", IntegerField())
    with pytest.raises(DefinitionError) as refused:
        Schema("Twice", (one, member))
    assert str(refused.value) == "shade: must be there once"


def test_reading_by_name_checks_the_type() -> None:
    schema = full().extended(
        "more",
        Schema("More", (Member("yes", BooleanField()), Member("day", DateField()))),
    )
    outcome = schema.validate(
        {"name": "a", "hr.grade": "A", "more.yes": True, "more.day": date(2026, 1, 1)}
    )
    assert isinstance(outcome, Accepted)
    values = outcome.value
    assert values.read("name", str) == "a"
    assert values.read("custom.size", int) == 1
    assert values.read("custom.shade", str) is None
    assert values.read("more.yes", bool) is True
    for key, wrong in (
        ("name", int),
        ("more.yes", int),
        ("more.day", datetime),
        ("custom.size", Decimal),
        ("custom.size", object),
    ):
        raised = tried(values.read, key, wrong)
        assert isinstance(raised, TypeError)
        assert re.search(f"^{key} is not of type {wrong.__name__}$", str(raised))
    raised = tried(values.read, "shade", str)
    assert isinstance(raised, KeyError)


def test_a_moment_is_not_read_as_a_day() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    values_made = Values((Value("at", now, given=True),))
    raised = tried(values_made.read, "at", date)
    assert isinstance(raised, TypeError)


def test_missing_null_and_default_stay_apart_for_added_fields() -> None:
    schema = full()
    for given, shade, size in (
        ({}, (None, False), (1, False)),
        ({"custom.shade": MISSING}, (None, False), (1, False)),
        ({"custom.shade": None, "custom.size": 1}, (None, True), (1, True)),
    ):
        outcome = schema.validate({"name": "a", "hr.grade": "A"} | given)
        assert isinstance(outcome, Accepted)
        found = {one.name: (one.value, one.given) for one in outcome.value.items}
        assert found["custom.shade"] == shade
        assert found["custom.size"] == size


def test_an_extended_schema_cannot_be_changed() -> None:
    assert_fixed(full())
    assert_fixed(full().members[-1])


@pytest.mark.parametrize("name", [10**5000, (10**5000,)], ids=["int", "tuple"])
def test_a_name_that_can_not_be_shown_is_refused_too(name: object) -> None:
    what = type(name).__name__
    member = Member("a", BooleanField())
    boolean_field = BooleanField()
    for made, rule in (
        (lambda: Schema(name, (member,)), "must be a name"),
        (
            lambda: Member(name, boolean_field),
            "must be ASCII letters, digits and _, starting with a letter",
        ),
    ):
        refused = tried(made)
        assert isinstance(refused, DefinitionError)
        assert str(refused) == f"{what}: {rule}"
