from pathlib import Path

import pytest
from dotmac_core.schema import FIELD_KINDS, Member, Record, Schema, schema_of
from fixed import assert_fixed

from dotmac_core.boolean_field import BooleanField
from dotmac_core.fields import DefinitionError
from dotmac_core.integer_field import IntegerField
from dotmac_core.optional import Optional, WithDefault
from dotmac_core.text_field import TextFault, TextField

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
    specifiers = Record.__dataclass_transform__["field_specifiers"]
    assert specifiers == FIELD_KINDS
    folder = Path(__file__).resolve().parents[2]
    made = {path.stem for path in (folder / "src/dotmac_core").glob("*_field.py")}
    assert len(FIELD_KINDS) == len(made) + 2
    proven = (folder / "tests" / "typing_schema.py").read_text("utf-8")
    for kind in FIELD_KINDS:
        assert proven.count(f"{kind.__name__}(") >= 4


def test_one_record_does_not_change_another() -> None:
    other = type("Other", (Record,), {"__annotations__": {"a": 1}, "a": NAME})
    assert schema_of(other) == Schema("Other", (Member("a", NAME),))
    assert schema_of(Example).name == "Example"


def described(**members: object) -> dict[str, object]:
    """The body of a class in which every member has its type written."""
    return {"__annotations__": dict.fromkeys(members, "a type"), **members}


class Unknown:
    def validate(self, value: object) -> object:
        return value


FIELD = "must be a field of a known kind"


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
        (described(_name=NAME), "_name", "must not start with an underscore"),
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
