"""The native road: a record declared as a class."""

import importlib.util
import re
import sys
import typing
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from functools import cache
from inspect import get_annotations
from operator import eq, getitem
from typing import override
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, gives, read, refuses

from dotmac_core import schema
from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declaration, Declared, field, is_declared
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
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
from dotmac_core.uuid_field import UuidField
from dotmac_core.values import Value, Values


@cache
def the_name() -> object:
    return TextField(max_length=9)


@cache
def example_class() -> type:
    NAME = gives(the_name)  # noqa: N806

    class Example(Record):
        """The description of the class is allowed."""

        size: Declared[int] = field(IntegerField())
        name: Declared[str] = field(NAME)
        note: Declared[str | None] = field(Nullable(NAME))
        text: Declared[str] = field(NAME, default="x")
        both: Declared[str | None] = field(Nullable(NAME), default="y")

    return Example


def test_a_schema_holds_the_fields_as_they_were_written() -> None:
    Example = gives(example_class)  # noqa: N806
    NAME = gives(the_name)  # noqa: N806
    claim = gives(
        eq,
        gives(schema_of, Example),
        gives(
            Schema,
            name="Example",
            members=(
                gives(Member, "size", gives(IntegerField)),
                gives(Member, "name", NAME),
                gives(Member, "note", gives(Nullable, NAME)),
                gives(Member, "text", NAME, default="x"),
                gives(Member, "both", gives(Nullable, NAME), default="y"),
            ),
        ),
    )
    assert claim
    claim_2 = gives(getitem, gives(schema_of, Example).members, 1).field
    assert claim_2 is NAME


def test_on_the_class_a_name_is_its_declaration() -> None:
    Example = gives(example_class)  # noqa: N806
    NAME = gives(the_name)  # noqa: N806
    assert isinstance(Example.name, Declaration)
    assert Example.name.field is NAME
    assert Example.name.default is MISSING
    assert Example.text.default == "x"


def test_a_kind_says_whether_a_value_of_its_type_obeys() -> None:
    NAME = gives(the_name)  # noqa: N806
    claim = gives(NAME.accepts, "a")
    assert claim
    claim_2 = not gives(NAME.accepts, "")
    assert claim_2
    claim_3 = gives(gives(Nullable, NAME).accepts, None)
    assert claim_3


def test_the_type_checkers_are_told_how_a_record_is_made() -> None:
    told = Record.__dataclass_transform__
    assert told["field_specifiers"] == (field,)
    assert told["kw_only_default"]
    assert told["frozen_default"]


def test_a_field_may_be_reused_in_many_records() -> None:
    NAME = gives(the_name)  # noqa: N806
    Example = gives(example_class)  # noqa: N806

    def declared_other() -> type:
        class Other(Record):
            name: Declared[str] = field(NAME)
            more: Declared[str] = field(NAME)

        return Other

    Other = gives(declared_other)  # noqa: N806

    claim = gives(
        eq,
        gives(schema_of, Other).members,
        (gives(Member, "name", NAME), gives(Member, "more", NAME)),
    )
    assert claim
    claim_2 = gives(eq, gives(schema_of, Example).name, "Example")
    assert claim_2


# Wrong definitions: each is a class statement of its own.


class Custom(FieldType[str, str]):
    """A kind that can be changed."""

    limit = 1

    @override
    @property
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[str]:
        return Accepted("a") if value else Rejected(("no",))


class Holder:
    """Nothing special."""


def helper() -> Declared[str]:
    NAME = gives(the_name)  # noqa: N806
    return gives(field, NAME)


@cache
def the_prepared() -> object:
    NAME = gives(the_name)  # noqa: N806
    return field(NAME)


#: The body of a class that no class statement fills.
@cache
def the_body() -> object:
    NAME = gives(the_name)  # noqa: N806
    return {"__annotations__": {"name": Declared[str]}, "name": field(NAME)}


MAKER = type(Record)


def no_field() -> None:
    class Wrong(Record):
        """Only words."""


def no_type() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name = field(NAME)


def only_a_type() -> None:
    class Wrong(Record):
        name: Declared[str]


def plain_value() -> None:
    class Wrong(Record):
        name: str = "a"


def without_a_class_statement() -> None:
    BODY = gives(the_body)  # noqa: N806
    MAKER("Wrong", (Record,), BODY)


def without_factory() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = NAME


def other_type() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[int] = field(NAME)


def wider_type() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str | None] = field(NAME)


def wider_type_with_default() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str | None] = field(NAME, default="x")


@cache
def the_optional_name() -> object:
    NAME = gives(the_name)  # noqa: N806
    return Nullable(NAME)


@cache
def the_number() -> object:
    return IntegerField()


CUSTOM = Custom()


@cache
def the_optional_custom() -> object:
    return Nullable(Custom())


@cache
def the_short_text() -> object:
    return TextField(max_length=9)


def narrower_type() -> None:
    OPTIONAL_NAME = gives(the_optional_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(OPTIONAL_NAME)


def bare_type() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared = field(NAME)


def not_declared() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: str = field(NAME)


def other_brackets() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: list[str] = field(NAME)


def not_declared_as_text() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: "Other[str]" = field(NAME)


def prepared_elsewhere() -> None:
    PREPARED = gives(the_prepared)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = PREPARED


def by_a_helper() -> None:
    class Wrong(Record):
        name: Declared[str] = helper()


def from_another_record() -> None:
    Example = gives(example_class)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = Example.name


def twice_in_one() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)
        more: Declared[str] = name


def from_a_namesake() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)

    first = Wrong

    class Wrong(Record):
        name: Declared[str] = first.name


def from_the_same_statement() -> None:
    NAME = gives(the_name)  # noqa: N806
    kept = None
    for _ in (1, 2):

        class Wrong(Record):
            name: Declared[str] = kept or field(NAME)

        kept = Wrong.name


def declared_again() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)
        name: Declared[str] = field(NAME, default="x")


def declared_over_something() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name = 1
        name: Declared[str] = field(NAME)


def something_over_declared() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)
        name = 1


def pythons_own_name() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        __doc__: Declared[str] = field(NAME)
        name: Declared[str] = field(NAME)


def pythons_own_name_without_type() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        __doc__ = field(NAME)
        name: Declared[str] = field(NAME)


def declared_slots() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        __slots__: Declared[str] = field(NAME)


def pythons_own_name_by_a_detour() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)
        locals().update(__doc__=field(NAME))


def pythons_own_name_with_a_type() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        """Words."""

        __doc__: str
        name: Declared[str] = field(NAME)


def bare_type_as_text() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: "Declared" = field(NAME)


def wrong_default() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME, default="")


def null_default() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME, default=None)


def truth_as_number() -> None:
    NUMBER = gives(the_number)  # noqa: N806

    class Wrong(Record):
        name: Declared[int] = field(NUMBER, default=True)


def unknown_kind() -> None:
    class Wrong(Record):
        name: Declared[str] = field(CUSTOM)


def unknown_kind_inside() -> None:
    OPTIONAL_CUSTOM = gives(the_optional_custom)  # noqa: N806

    class Wrong(Record):
        name: Declared[str | None] = field(OPTIONAL_CUSTOM)


def no_kind() -> None:
    class Wrong(Record):
        name: Declared[str] = field("text")


def underscore() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        _name: Declared[str] = field(NAME)


def not_ascii() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        größe: Declared[str] = field(NAME)


def another_value() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)
        limit = 5


def a_method() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)

        def act(self) -> None: ...


def own_making() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        name: Declared[str] = field(NAME)

        def __init__(self) -> None: ...


def slots() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record):
        __slots__ = ()
        name: Declared[str] = field(NAME)


def on_another_record() -> None:
    Example = gives(example_class)  # noqa: N806
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Example):
        more: Declared[str] = field(NAME)


def with_a_second_base() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record, Holder):
        more: Declared[str] = field(NAME)


def with_a_second_base_of_python() -> None:
    NAME = gives(the_name)  # noqa: N806

    class Wrong(Record, list):
        more: Declared[str] = field(NAME)


DECLARED = "must be declared with field(...)"
HERE = "must be made by field(...) in this class itself"
ONCE = "must be there once"
AGAIN = "must not be used a second time"
TEXT = "must have its type written as Declared[str]"
NULL = "must have its type written as Declared[str | None]"
DEFAULT = "the default must be a value that the field accepts"
KIND = "must be a field that can't change"
NAMED = "must be ASCII letters, digits and _, starting with a letter"
STANDS = "must stand directly on Record"


@pytest.mark.parametrize(
    ("define", "message"),
    [
        (lambda: refuses(DefinitionError, no_field), "Wrong: must have a field"),
        (lambda: refuses(DefinitionError, no_type), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, only_a_type), f"name: {DECLARED}"),
        (lambda: refuses(DefinitionError, plain_value), f"name: {DECLARED}"),
        (lambda: refuses(DefinitionError, without_a_class_statement), f"name: {HERE}"),
        (lambda: refuses(DefinitionError, without_factory), f"name: {DECLARED}"),
        (lambda: refuses(DefinitionError, other_type), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, wider_type), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, wider_type_with_default), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, narrower_type), f"name: {NULL}"),
        (lambda: refuses(DefinitionError, bare_type), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, not_declared), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, other_brackets), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, not_declared_as_text), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, prepared_elsewhere), f"name: {HERE}"),
        (lambda: refuses(DefinitionError, by_a_helper), f"name: {HERE}"),
        (lambda: refuses(DefinitionError, from_another_record), f"name: {HERE}"),
        (lambda: refuses(DefinitionError, twice_in_one), f"more: {AGAIN}"),
        (lambda: refuses(DefinitionError, from_a_namesake), f"name: {HERE}"),
        (lambda: refuses(DefinitionError, from_the_same_statement), f"name: {HERE}"),
        (lambda: refuses(DefinitionError, declared_again), f"name: {ONCE}"),
        (lambda: refuses(DefinitionError, declared_over_something), f"name: {ONCE}"),
        (lambda: refuses(DefinitionError, something_over_declared), f"name: {ONCE}"),
        (lambda: refuses(DefinitionError, pythons_own_name), f"__doc__: {NAMED}"),
        (
            lambda: refuses(DefinitionError, pythons_own_name_without_type),
            f"__doc__: {NAMED}",
        ),
        (lambda: refuses(DefinitionError, declared_slots), f"__slots__: {NAMED}"),
        (
            lambda: refuses(DefinitionError, pythons_own_name_by_a_detour),
            f"__doc__: {NAMED}",
        ),
        (
            lambda: refuses(DefinitionError, pythons_own_name_with_a_type),
            f"__doc__: {DECLARED}",
        ),
        (lambda: refuses(DefinitionError, bare_type_as_text), f"name: {TEXT}"),
        (lambda: refuses(DefinitionError, wrong_default), f"name: {DEFAULT}"),
        (lambda: refuses(DefinitionError, null_default), f"name: {DEFAULT}"),
        (lambda: refuses(DefinitionError, truth_as_number), f"name: {DEFAULT}"),
        (lambda: refuses(DefinitionError, unknown_kind), f"name: {KIND}"),
        (lambda: refuses(DefinitionError, unknown_kind_inside), f"name: {KIND}"),
        (lambda: refuses(DefinitionError, no_kind), "name: must be a field"),
        (lambda: refuses(DefinitionError, underscore), f"_name: {NAMED}"),
        (lambda: refuses(DefinitionError, not_ascii), f"größe: {NAMED}"),
        (lambda: refuses(DefinitionError, another_value), f"limit: {DECLARED}"),
        (lambda: refuses(DefinitionError, a_method), f"act: {DECLARED}"),
        (lambda: refuses(DefinitionError, own_making), f"__init__: {DECLARED}"),
        (lambda: refuses(DefinitionError, slots), f"__slots__: {DECLARED}"),
        (lambda: refuses(DefinitionError, on_another_record), f"Wrong: {STANDS}"),
        (lambda: refuses(DefinitionError, with_a_second_base), f"Wrong: {STANDS}"),
        (
            lambda: refuses(DefinitionError, with_a_second_base_of_python),
            f"Wrong: {STANDS}",
        ),
    ],
    ids=[
        "no_field-",
        "no_type-",
        "only_a_type-",
        "plain_value-",
        "without_a_class_statement-",
        "without_factory-",
        "other_type-",
        "wider_type-",
        "wider_type_with_default-",
        "narrower_type-",
        "bare_type-",
        "not_declared-",
        "other_brackets-",
        "not_declared_as_text-",
        "prepared_elsewhere-",
        "by_a_helper-",
        "from_another_record-",
        "twice_in_one-",
        "from_a_namesake-",
        "from_the_same_statement-",
        "declared_again-",
        "declared_over_something-",
        "something_over_declared-",
        "pythons_own_name-",
        "pythons_own_name_without_type-",
        "declared_slots-",
        "pythons_own_name_by_a_detour-",
        "pythons_own_name_with_a_type-",
        "bare_type_as_text-",
        "wrong_default-",
        "null_default-",
        "truth_as_number-",
        "unknown_kind-",
        "unknown_kind_inside-",
        "no_kind-",
        "underscore-",
        "not_ascii-",
        "another_value-",
        "a_method-",
        "own_making-",
        "slots-",
        "on_another_record-",
        "with_a_second_base-",
        "with_a_second_base_of_python-",
    ],
)
def test_a_wrong_definition_is_refused(
    define: Callable[[], None], message: str
) -> None:
    refused = define()
    assert str(refused) == message


def test_the_written_type_may_be_text() -> None:
    NAME = gives(the_name)  # noqa: N806

    def declared_made() -> type:
        class Made(Record):
            name: "Declared[str]" = field(NAME)
            note: "declared.Declared[a.B | None]" = field(gives(Nullable, NAME))

        return Made

    Made = gives(declared_made)  # noqa: N806

    claim = [one.name for one in gives(schema_of, Made).members]
    assert claim == ["name", "note"]


def test_what_python_adds_to_a_class_is_no_member() -> None:
    NAME = gives(the_name)  # noqa: N806

    def declared_made() -> type:
        class Made(Record):
            __firstlineno__ = 1
            __static_attributes__ = ()
            name: Declared[str] = field(NAME)

        return Made

    Made = gives(declared_made)  # noqa: N806

    claim = gives(eq, gives(schema_of, Made).members, (gives(Member, "name", NAME),))
    assert claim


def test_a_finished_definition_stays_as_it_is() -> None:
    Example = gives(example_class)  # noqa: N806
    NAME = gives(the_name)  # noqa: N806
    said = r"^a finished record stays as it is$"
    before = Example.name

    def attempt() -> None:
        Example.name = NAME

    refused = refuses(AttributeError, attempt)
    words = str(refused)
    claim_found = re.search(said, words)
    assert claim_found

    def attempt_2() -> None:
        Example.more = NAME

    refused = refuses(AttributeError, attempt_2)
    words = str(refused)
    claim_found = re.search(said, words)
    assert claim_found

    def attempt_3() -> None:
        del Example.name

    refused = refuses(AttributeError, attempt_3)
    words = str(refused)
    claim_found = re.search(said, words)
    assert claim_found
    assert Example.name is before

    def attempt_4() -> None:
        Example.__dataclass_transform__ = None

    refused = refuses(AttributeError, attempt_4)
    words = str(refused)
    claim_found = re.search(said, words)
    assert claim_found


def test_changing_the_written_types_afterwards_changes_nothing() -> None:
    NAME = gives(the_name)  # noqa: N806

    def declared_made() -> type:
        class Made(Record):
            name: Declared[str] = field(NAME)

        return Made

    Made = gives(declared_made)  # noqa: N806

    before = gives(Schema, "Made", (gives(Member, "name", NAME),))
    get_annotations(Made)["name"] = int
    claim = gives(eq, gives(schema_of, Made), before)
    assert claim
    claim_2 = gives(
        eq,
        gives(gives(schema_of, Made).validate, {"name": "a"}),
        gives(before.validate, {"name": "a"}),
    )
    assert claim_2


@pytest.mark.parametrize(
    "name", ["__init__", "__schema__", "more", "__dataclass_transform__"]
)
def test_record_itself_stays_as_it_is(name: str) -> None:
    said = r"^a finished record stays as it is$"
    refused = refuses(AttributeError, setattr, Record, name, None)
    words = str(refused)
    claim_found = re.search(said, words)
    assert claim_found
    refused = refuses(AttributeError, delattr, Record, name)
    words = str(refused)
    claim_found = re.search(said, words)
    assert claim_found


# Values.

GOOD = {"size": 1, "name": "a", "note": "n"}


def test_values_that_obey_come_in_the_order_of_the_schema() -> None:
    Example = gives(example_class)  # noqa: N806
    given = {"both": "b", "text": "t", "note": "n", "name": "a", "size": 1}
    claim = gives(
        eq,
        gives(gives(schema_of, Example).validate, given),
        gives(
            Accepted,
            gives(
                Values,
                (
                    gives(Value, "size", 1, given=True),
                    gives(Value, "name", "a", given=True),
                    gives(Value, "note", "n", given=True),
                    gives(Value, "text", "t", given=True),
                    gives(Value, "both", "b", given=True),
                ),
            ),
        ),
    )
    assert claim


@pytest.mark.parametrize(
    ("given", "text", "both"),
    [
        ({}, ("x", False), ("y", False)),
        ({"text": MISSING, "both": MISSING}, ("x", False), ("y", False)),
        ({"both": None}, ("x", False), (None, True)),
        ({"text": "x", "both": "y"}, ("x", True), ("y", True)),
        ({"text": "t", "both": "b"}, ("t", True), ("b", True)),
    ],
)
def test_missing_null_and_default_stay_apart(
    given: dict[str, object], text: tuple[object, bool], both: tuple[object, bool]
) -> None:
    Example = gives(example_class)  # noqa: N806
    outcome = gives(gives(schema_of, Example).validate, GOOD | given)
    assert isinstance(outcome, Accepted)
    found = {one.name: (one.value, one.given) for one in outcome.value.items}
    assert found["text"] == text
    assert found["both"] == both


def test_null_must_be_said_and_a_default_is_no_null() -> None:
    Example = gives(example_class)  # noqa: N806
    schema = gives(schema_of, Example)
    claim = gives(
        eq,
        gives(schema.validate, {"size": 1, "name": "a"}),
        gives(Rejected, (gives(Refused, "note", (gives(IsMissing),)),)),
    )
    assert claim
    claim_2 = gives(
        eq,
        gives(schema.validate, GOOD | {"text": None}),
        gives(Rejected, (gives(Refused, "text", (gives(IsNull),)),)),
    )
    assert claim_2
    outcome = gives(schema.validate, GOOD | {"note": None})
    assert isinstance(outcome, Accepted)
    claim_3 = gives(
        eq,
        gives(getitem, outcome.value.items, 2),
        gives(Value, "note", None, given=True),
    )
    assert claim_3


def test_everything_wrong_is_told_at_once() -> None:
    Example = gives(example_class)  # noqa: N806
    given = {"more": 1, "note": "", "text": None, "size": "1", "other": None}
    claim = gives(
        eq,
        gives(gives(schema_of, Example).validate, given),
        gives(
            Rejected,
            (
                gives(Refused, "size", (gives(WrongType),)),
                gives(Refused, "name", (gives(IsMissing),)),
                gives(Refused, "note", (gives(IsEmpty),)),
                gives(Refused, "text", (gives(IsNull),)),
                gives(UnknownField, "more"),
                gives(UnknownField, "other"),
            ),
        ),
    )
    assert claim


def test_a_schema_shows_what_it_holds() -> None:
    Example = gives(example_class)  # noqa: N806
    NAME = gives(the_name)  # noqa: N806
    members = gives(schema_of, Example).members
    claim = [
        (
            one.name,
            read(one, "value_type"),
            read(one, "required"),
            read(one, "takes_null"),
            one.default,
        )
        for one in members
    ]
    assert claim == [
        ("size", int, True, False, MISSING),
        ("name", str, True, False, MISSING),
        ("note", str, True, True, MISSING),
        ("text", str, False, False, "x"),
        ("both", str, False, True, "y"),
    ]
    claim_2 = [read(one, "basic") for one in gives(getitem, members, slice(1, None))]
    assert claim_2 == [NAME] * 4
    claim_3 = read(gives(getitem, members, 2), "basic").max_length
    assert claim_3 == 9


def test_a_default_of_null_is_a_default() -> None:
    NAME = gives(the_name)  # noqa: N806
    member = gives(Member, "text", gives(Nullable, NAME), default=None)
    assert member.default is None
    claim = not read(member, "required")
    assert claim


class State(Enum):
    OPEN = "open"


@pytest.mark.parametrize(
    ("kind", "value_type", "value"),
    [
        (lambda: gives(the_name), str, "a"),
        (lambda: gives(IntegerField), int, 0),
        (
            lambda: gives(DecimalField, max_digits=1, decimal_places=0),
            Decimal,
            Decimal(1),
        ),
        (lambda: gives(BooleanField), bool, False),
        (lambda: gives(DateField), date, date(2026, 1, 1)),
        (lambda: gives(DateTimeField), datetime, datetime(2026, 1, 1, tzinfo=UTC)),
        (lambda: gives(UuidField), UUID, UUID(int=0)),
        (lambda: gives(ChoiceField, choices=State), State, State.OPEN),
    ],
    ids=[
        "TextField-type-str",
        "IntegerField-type-int",
        "DecimalField-type-Decimal",
        "BooleanField-type-bool",
        "DateField-type-date",
        "DateTimeField-type-datetime",
        "UuidField-type-UUID",
        "ChoiceField-EnumType-State",
    ],
)
def test_every_kind_works_in_every_form(
    kind: object, value_type: type, value: object
) -> None:
    kind = gives(kind)
    for around in (kind, gives(Nullable, kind)):
        plain = gives(Member, "name", around)
        preset = gives(Member, "name", around, default=value)
        for one in (plain, preset):
            claim_1_12 = read(one, "value_type")
            assert claim_1_12 is value_type
            claim_2_12 = read(one, "basic")
            assert claim_2_12 is kind
            claim_3_12 = gives(eq, gives(one.validate, value), gives(Accepted, value))
            assert claim_3_12
        claim_1_8 = gives(
            eq, gives(plain.validate, MISSING), gives(Rejected, (gives(IsMissing),))
        )
        assert claim_1_8
        claim_2_8 = gives(eq, gives(preset.validate, MISSING), gives(Accepted, value))
        assert claim_2_8


def test_a_schema_keeps_the_choices_it_was_declared_with() -> None:
    door = Enum("Door", {"OPEN": "open"})
    for kind in (
        gives(ChoiceField, choices=door),
        gives(Nullable, gives(ChoiceField, choices=door)),
    ):
        required = gives(Schema, "Made", (gives(Member, "door", kind),))
        preset = gives(
            Schema, "Made", (gives(Member, "door", kind, default=door["OPEN"]),)
        )
        door._member_map_["MORE"] = MISSING
        claim_1_8 = gives(
            eq,
            gives(required.validate, {}),
            gives(Rejected, (gives(Refused, "door", (gives(IsMissing),)),)),
        )
        assert claim_1_8
        claim_2_8 = gives(
            eq,
            gives(required.validate, {"door": MISSING}),
            gives(required.validate, {}),
        )
        assert claim_2_8
        claim_3_8 = gives(
            eq,
            gives(preset.validate, {}),
            gives(
                Accepted,
                gives(Values, (gives(Value, "door", door["OPEN"], given=False),)),
            ),
        )
        assert claim_3_8
        del door._member_map_["MORE"]


# What isn't there yet, and what never changes.


def test_record_itself_has_no_schema() -> None:
    refused = refuses(DefinitionError, schema_of, Record)
    assert str(refused) == "Record: must have a field"


def test_trying_to_reuse_a_declaration_leaves_it_as_it_was() -> None:
    Example = gives(example_class)  # noqa: N806

    def attempt() -> None:
        class Wrong(Record):
            other: Declared[str] = Example.name

    refuses(DefinitionError, attempt)

    assert Example(size=1, name="a", note=None).name == "a"


def test_a_declaration_gives_and_takes_no_value_through_an_object() -> None:
    NAME = gives(the_name)  # noqa: N806

    def declared_holder() -> type:
        class Holder:
            name = field(NAME)

        return Holder

    Holder = gives(declared_holder)  # noqa: N806

    holder = Holder()

    def attempt() -> None:
        _ = holder.name

    refused = refuses(AttributeError, attempt)
    words = str(refused)
    claim_found = re.search(r"^only a record holds values$", words)
    assert claim_found
    holder_made = Holder()

    def attempt_2() -> None:
        holder_made.name = "a"

    refused = refuses(AttributeError, attempt_2)
    words = str(refused)
    claim_found = re.search(r"^a value can't be set$", words)
    assert claim_found


def test_a_default_is_always_named() -> None:
    NAME = gives(the_name)  # noqa: N806
    refuses(TypeError, field, NAME, "x")


@pytest.mark.parametrize(
    "answer",
    [
        lambda: gives(schema_of, gives(example_class)),
        lambda: gives(getitem, gives(schema_of, gives(example_class)).members, 0),
        lambda: gives(example_class).name,
        lambda: gives(Values, ()),
        lambda: gives(Value, "a", 1, given=True),
        lambda: gives(Refused, "a", ()),
        lambda: gives(UnknownField, "a"),
    ],
    ids=[
        "Schema",
        "Member",
        "Declaration",
        "Values",
        "Value",
        "Refused",
        "UnknownField",
    ],
)
def test_nothing_can_be_changed(answer: object) -> None:
    answer = gives(answer)
    assert_fixed(answer)


def _claiming(other: type[object], base: type[type]) -> type[type]:
    """Give a metaclass whose classes call themselves ``other``."""

    class Meta(base):
        def __eq__(cls, one: object) -> bool:  # noqa: N805 - a metaclass
            return cls is one or one is other

        @override
        def __hash__(cls) -> int:  # noqa: N805 - a metaclass
            return hash(other)

    return Meta


def test_what_only_claims_to_be_a_field_stays_outside() -> None:
    @dataclass(frozen=True)
    class Plain:
        value_type = int
        written_type = int

    class Genuine(FieldType[int, str], metaclass=_claiming(Plain, type(FieldType))):
        pass

    # Python now remembers the answer about ``Genuine`` for ``Plain`` too.
    assert issubclass(Genuine, FieldType)
    plain_made = Plain()
    refused = refuses(DefinitionError, Member, "x", plain_made)
    assert str(refused) == "x: must be a field"
    plain_3 = Plain()
    refused = refuses(DefinitionError, Nullable, plain_3)
    assert str(refused) == "field: must be a field"


def test_a_class_that_is_only_registered_is_no_field() -> None:
    @dataclass(frozen=True)
    class Registered:
        value_type = int
        written_type = int

    gives(FieldType.register, Registered)
    registered = Registered()
    refused = refuses(DefinitionError, Member, "x", registered)
    assert str(refused) == "x: must be a field"


def test_a_record_class_that_claims_to_be_record_is_no_base() -> None:
    NAME = gives(the_name)  # noqa: N806

    def declared_base() -> type:
        class Base(Record, metaclass=_claiming(Record, type(Record))):
            name: Declared[str] = field(NAME)

        return Base

    Base = gives(declared_base)  # noqa: N806

    def attempt() -> None:
        class Below(Base):
            pass

    refused = refuses(DefinitionError, attempt)

    assert str(refused) == "Below: must stand directly on Record"


class Word(str):
    """An honest subclass of a text."""

    __slots__ = ()


class Words(dict[str, object]):
    pass


class Members(tuple[Member, ...]):
    __slots__ = ()


class MoreMember(Member):
    pass


class MoreDeclaration(Declaration[str, str]):
    pass


def test_exactly_a_declaration() -> None:
    claim = not gives(
        is_declared, MoreDeclaration(gives(TextField, max_length=1), MISSING, None)
    )
    assert claim


@pytest.mark.parametrize(
    ("name", "members", "said"),
    [
        (Word("Example"), None, "Example: must be a name"),
        ("Example", Members, "Example: must have a tuple of members"),
        ("Example", MoreMember, "Example: must have a tuple of members"),
    ],
    ids=["name", "tuple", "member"],
)
def test_a_schema_takes_exact_classes(
    name: str, members: type | None, said: str
) -> None:
    Example = gives(example_class)  # noqa: N806
    own = gives(schema_of, Example).members
    given: object = own
    if members is Members:
        given = Members(own)
    if members is MoreMember:
        given = (MoreMember("name", gives(TextField, max_length=1)),)
    wrong = refuses(DefinitionError, Schema, name, given)
    assert str(wrong) == said


WORDS = Words(name=Declared[str])


def test_the_written_types_are_exactly_a_dictionary() -> None:
    SHORT_TEXT = gives(the_short_text)  # noqa: N806

    def make() -> None:
        class Odd(Record):
            __annotations__ = WORDS
            name = field(SHORT_TEXT)

    wrong = refuses(DefinitionError, make)
    assert wrong.setting == "name"


def test_a_source_is_found_by_an_equal_text() -> None:
    Example = gives(example_class)  # noqa: N806
    own = gives(schema_of, Example)
    full = gives(
        own.extended,
        "hr",
        gives(
            Schema, "More", (gives(Member, "grade", gives(TextField, max_length=1)),)
        ),
    )
    claim = [one.name for one in gives(full.part, anew("hr"))]
    assert claim == ["grade"]


def test_the_one_name_that_python_sets_may_be_an_equal_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``Record`` is decorated once, so the module is loaded a second time.

    ``setattr`` interns the name, so the method of the class of ``Record`` is
    asked directly.
    """

    def decorator(**_: object) -> Callable[[type], type]:
        def decorate(kind: type) -> type:
            told = anew("__dataclass_transform__")
            gives(type(kind).__setattr__, kind, told, {})
            return kind

        return decorate

    monkeypatch.setattr(typing, "dataclass_transform", decorator)
    spec = importlib.util.spec_from_file_location("loaded_again", schema.__file__)
    assert spec is not None
    assert spec.loader is not None
    again = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, again)
    spec.loader.exec_module(again)
    assert vars(again.Record)["__dataclass_transform__"] == {}


def test_a_name_that_is_no_text_is_not_judged_as_a_name() -> None:
    Example = gives(example_class)  # noqa: N806
    claim = gives(
        eq,
        gives(gives(schema_of, Example).validate, {1: "a"}),
        gives(Rejected, (gives(WrongType),)),
    )
    assert claim
