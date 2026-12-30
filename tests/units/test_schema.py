from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from pathlib import Path
from uuid import UUID

import pytest
from fixed import assert_fixed

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.optional import Optional, WithDefault
from dotmac_core.schema import (
    FIELD_KINDS,
    Member,
    Record,
    Refused,
    Schema,
    UnknownField,
    Value,
    Values,
    schema_of,
)
from dotmac_core.text_field import IsEmpty, TextFault, TextField
from dotmac_core.uuid_field import UuidField

NAME = TextField(max_length=9)


class Example(Record):
    """The description of the class is allowed."""

    size: IntegerField = IntegerField()
    name: TextField = NAME
    note: Optional[str, TextFault] = Optional(NAME)
    text: WithDefault[str, TextFault] = WithDefault(NAME, default="x")


def test_a_schema_holds_the_fields_as_they_were_written() -> None:
    assert schema_of(Example) == Schema(
        name="Example",
        members=(
            Member(name="size", field=IntegerField()),
            Member(name="name", field=NAME),
            Member(name="note", field=Optional(NAME)),
            Member(name="text", field=WithDefault(NAME, default="x")),
        ),
    )
    assert schema_of(Example).members[1].field is NAME


def test_on_the_class_a_name_is_the_field_itself() -> None:
    assert Example.name is NAME


def test_every_kind_of_field_is_known() -> None:
    told = Record.__dataclass_transform__
    assert told["field_specifiers"] == FIELD_KINDS
    assert told["kw_only_default"]
    assert told["frozen_default"]
    folder = Path(__file__).resolve().parents[2]
    made = {path.stem for path in (folder / "src/dotmac_core").glob("*_field.py")}
    assert len(FIELD_KINDS) == len(made) + 2
    proven = (folder / "tests" / "typing_schema.py").read_text("utf-8")
    for kind in FIELD_KINDS:
        assert proven.count(f"{kind.__name__}(") >= 4


def test_what_python_adds_to_a_class_is_no_member() -> None:
    own = {"__firstlineno__": 1, "__static_attributes__": (), "__module__": "a"}
    made = type("Made", (Record,), described(a=NAME) | own)
    assert schema_of(made).members == (Member("a", NAME),)


def test_one_record_does_not_change_another() -> None:
    other = type("Other", (Record,), described(a=NAME))
    assert schema_of(other) == Schema("Other", (Member("a", NAME),))
    assert schema_of(Example).name == "Example"


def described(**members: object) -> dict[str, object]:
    """The body of a class in which every member has its type written."""
    return {
        "__annotations__": {name: type(member) for name, member in members.items()},
        **members,
    }


class Unknown:
    def validate(self, value: object) -> object:
        return value


FIELD = "must be a field of a known kind"
NAMED = "must be ASCII letters, digits and _, starting with a letter"


@pytest.mark.parametrize(
    ("body", "setting", "rule"),
    [
        ({}, "Wrong", "must have a field"),
        ({"__doc__": "Only words."}, "Wrong", "must have a field"),
        ({"name": NAME}, "name", "must have its type written beside it"),
        ({"__annotations__": {"name": str}}, "name", FIELD),
        (described(name="a"), "name", FIELD),
        (described(name=None), "name", FIELD),
        (described(name=TextField), "name", FIELD),
        (described(name=Unknown()), "name", FIELD),
        (
            {"__annotations__": {"name": IntegerField}, "name": NAME},
            "name",
            "must be written as TextField",
        ),
        (
            {"__annotations__": {"name": "IntegerField"}, "name": NAME},
            "name",
            "must be written as TextField",
        ),
        (
            {"__annotations__": {"name": Optional[str, TextFault]}, "name": NAME},
            "name",
            "must be written as TextField",
        ),
        (described(_name=NAME), "_name", NAMED),
        (described(größe=NAME), "größe", NAMED),
        (described(name=NAME) | {"limit": 5}, "limit", FIELD),
        (described(name=NAME) | {"act": lambda _: 1}, "act", FIELD),
        (described(name=NAME) | {"__init__": print}, "__init__", FIELD),
        (described(name=NAME) | {"__slots__": ()}, "__slots__", FIELD),
        (described(name=NAME) | {"__eq__": print}, "__eq__", FIELD),
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    body: dict[str, object], setting: str, rule: str
) -> None:
    with pytest.raises(DefinitionError) as refused:
        type("Wrong", (Record,), body)
    assert str(refused.value) == f"{setting}: {rule}"


@pytest.mark.parametrize("bases", [(Example,), (Record, Unknown), (Unknown, Record)])
def test_a_record_is_defined_in_one_piece(bases: tuple[type, ...]) -> None:
    with pytest.raises(DefinitionError) as refused:
        type("Wrong", bases, described(more=NAME))
    assert str(refused.value) == "Wrong: must stand directly on Record"


@pytest.mark.parametrize(
    "written",
    [
        Optional,
        Optional[str, TextFault],
        "Optional[str, TextFault]",
        "optional.Optional[str, a.B[c]]",
    ],
)
def test_the_written_type_may_be_text(written: object) -> None:
    made = type(
        "Made",
        (Record,),
        {"__annotations__": {"name": written}, "name": Optional(NAME)},
    )
    assert schema_of(made).members[0].field == Optional(NAME)


def test_a_finished_definition_stays_as_it_is() -> None:
    with pytest.raises(AttributeError, match=r"^a finished record stays as it is$"):
        Example.name = TextField(max_length=1)
    with pytest.raises(AttributeError, match=r"^a finished record stays as it is$"):
        Example.more = NAME
    with pytest.raises(AttributeError, match=r"^a finished record stays as it is$"):
        del Example.name
    assert Example.name is NAME


GOOD = {"size": 1, "name": "a"}


def test_values_that_obey_come_in_the_order_of_the_schema() -> None:
    given = {"text": "t", "note": "n", "name": "a", "size": 1}
    assert schema_of(Example).validate(given) == Accepted(
        Values(
            (
                Value("size", 1, given=True),
                Value("name", "a", given=True),
                Value("note", "n", given=True),
                Value("text", "t", given=True),
            )
        )
    )


@pytest.mark.parametrize(
    ("given", "note", "text"),
    [
        ({}, (None, False), ("x", False)),
        ({"note": MISSING, "text": MISSING}, (None, False), ("x", False)),
        ({"note": None}, (None, True), ("x", False)),
        ({"text": "x"}, (None, False), ("x", True)),
        ({"note": "n", "text": "t"}, ("n", True), ("t", True)),
    ],
)
def test_missing_null_and_default_stay_apart(
    given: dict[str, object], note: tuple[object, bool], text: tuple[object, bool]
) -> None:
    outcome = schema_of(Example).validate(GOOD | given)
    assert isinstance(outcome, Accepted)
    found = {one.name: (one.value, one.given) for one in outcome.value.items}
    assert found["note"] == note
    assert found["text"] == text


def test_a_default_inside_which_null_is_allowed_keeps_all_three_apart() -> None:
    field = WithDefault(Optional(NAME), default="x")
    schema = schema_of(type("Made", (Record,), described(text=field)))
    for given, value in (
        ({}, Value("text", "x", given=False)),
        ({"text": None}, Value("text", None, given=True)),
        ({"text": "x"}, Value("text", "x", given=True)),
    ):
        assert schema.validate(given) == Accepted(Values((value,)))


def test_everything_wrong_is_told_at_once() -> None:
    given = {"more": 1, "note": "", "text": None, "size": "1", "other": None}
    assert schema_of(Example).validate(given) == Rejected(
        (
            Refused("size", (WrongType(),)),
            Refused("name", (IsMissing(),)),
            Refused("note", (IsEmpty(),)),
            Refused("text", (IsNull(),)),
            UnknownField("more"),
            UnknownField("other"),
        )
    )


def test_a_schema_shows_what_it_holds() -> None:
    size, name, note, text = schema_of(Example).members
    assert [one.name for one in (size, name, note, text)] == [
        "size",
        "name",
        "note",
        "text",
    ]
    assert [one.value_type for one in (size, name, note, text)] == [int, str, str, str]
    assert [one.required for one in (size, name, note, text)] == [
        True,
        True,
        False,
        False,
    ]
    assert [one.takes_null for one in (size, name, note, text)] == [
        False,
        False,
        True,
        False,
    ]
    assert [one.default for one in (size, name, note, text)] == [
        MISSING,
        MISSING,
        MISSING,
        "x",
    ]
    assert [one.basic for one in (name, note, text)] == [NAME, NAME, NAME]
    assert note.basic.max_length == 9


def test_a_default_of_no_value_is_a_default() -> None:
    member = Member("text", WithDefault(Optional(NAME), default=None))
    assert member.default is None
    assert member.basic is NAME
    assert not member.required


class State(Enum):
    OPEN = "open"


@pytest.mark.parametrize(
    ("field", "value_type"),
    [
        (NAME, str),
        (IntegerField(), int),
        (DecimalField(max_digits=1, decimal_places=0), Decimal),
        (BooleanField(), bool),
        (DateField(), date),
        (DateTimeField(), datetime),
        (UuidField(), UUID),
        (ChoiceField(choices=State), State),
    ],
)
def test_every_kind_knows_the_type_of_its_value(
    field: object, value_type: type
) -> None:
    for around in (field, Optional(field), WithDefault(Optional(field), default=None)):
        assert Member("name", around).value_type is value_type
        assert Member("name", around).basic is field


def test_record_itself_has_no_schema() -> None:
    with pytest.raises(DefinitionError) as refused:
        schema_of(Record)
    assert str(refused.value) == "Record: must have a field"


def test_no_record_is_made_yet() -> None:
    with pytest.raises(TypeError, match=r"^making a record comes with K05$"):
        Example(size=1, name="a", note=None)
    with pytest.raises(TypeError, match=r"^making a record comes with K05$"):
        Record()


@pytest.mark.parametrize(
    "field", [NAME, BooleanField(), Optional(NAME), WithDefault(NAME, default="x")]
)
def test_a_field_gives_and_takes_no_value_through_an_object(field: object) -> None:
    holder = type("Holder", (), {"name": field})
    assert holder.name is field
    with pytest.raises(AttributeError, match=r"^only a record holds values$"):
        _ = holder().name
    with pytest.raises(AttributeError, match=r"^a value can't be set$"):
        holder().name = "a"


def test_a_schema_cannot_be_changed() -> None:
    assert_fixed(schema_of(Example))
    assert_fixed(schema_of(Example).members[0])


@pytest.mark.parametrize(
    "answer",
    [Values(()), Value("a", 1, given=True), Refused("a", ()), UnknownField("a")],
    ids=lambda one: type(one).__name__,
)
def test_an_answer_cannot_be_changed(answer: object) -> None:
    assert_fixed(answer)
