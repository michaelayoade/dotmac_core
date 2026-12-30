"""A kind of record under a name that stays."""

import pytest
from fixed import assert_fixed

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType, check_doctype, check_key
from dotmac_core.fields import Accepted, DefinitionError
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import Record, Schema, schema_of
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=20))


class Other(Record):
    name: Declared[str] = field(TextField(max_length=20))


class Grading(Record):
    grade: Declared[int] = field(IntegerField(), default=1)


OWN = schema_of(Node)
FULL = OWN.extended("hr", schema_of(Grading))


def test_it_gives_what_it_was_given() -> None:
    node = DocType("sample.node", 3, Node)
    assert (node.key, node.revision, node.record) == ("sample.node", 3, Node)
    assert node.schema is OWN


def test_it_may_have_fields_from_elsewhere() -> None:
    node = DocType("sample.node", 1, Node, schema=FULL)
    assert node.schema is FULL
    answer = record_from(node.record, {"name": "a", "hr.grade": 2}, node.schema)
    assert isinstance(answer, Accepted)
    assert values_of(answer.value).of("hr.grade") == 2


def test_the_name_of_the_class_does_not_count() -> None:
    class Knot(Record):
        name: Declared[str] = field(TextField(max_length=20))

    assert DocType("sample.node", 1, Knot).key == DocType("sample.node", 1, Node).key


def test_it_is_compared_by_all_it_says() -> None:
    node = DocType("sample.node", 1, Node)
    same = DocType("sample.node", 1, Node, schema=OWN)
    assert node == same
    assert hash(node) == hash(same)
    assert node != DocType("other.node", 1, Node)
    assert node != DocType("sample.node", 2, Node)
    assert node != DocType("sample.node", 1, Other)
    assert node != DocType("sample.node", 1, Node, schema=FULL)


def test_it_never_changes() -> None:
    assert_fixed(DocType("sample.node", 1, Node))


@pytest.mark.parametrize(
    "key",
    [
        "",
        "node",
        "sample.",
        ".node",
        "a.b.c",
        "sample node",
        "a. b",
        "_a.b",
        "é.b",
        None,
    ],
)
def test_a_wrong_key_is_refused(key: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType(key, 1, Node)
    assert str(refused.value) == f"{key}: must be an owner and a name"


@pytest.mark.parametrize("revision", [0, -1, True, 1.0, "1", None])
def test_a_wrong_revision_is_refused(revision: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType("sample.node", revision, Node)
    assert str(refused.value) == "sample.node: must have a whole number from 1"


@pytest.mark.parametrize("record", [Record, Node(name="a"), dict, OWN, None], ids=repr)
def test_what_is_no_record_is_refused(record: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType("sample.node", 1, record)
    assert str(refused.value) == "sample.node: must have a record with fields"


@pytest.mark.parametrize(
    "schema",
    [
        schema_of(Other),
        Schema("Node", schema_of(Grading).members),
        Schema("Node", OWN.members + schema_of(Grading).members),
        Node,
        "Node",
    ],
    ids=["another", "other fields", "a field too many", "a record", "text"],
)
def test_the_schema_of_something_else_is_refused(schema: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType("sample.node", 1, Node, schema=schema)
    assert str(refused.value) == "sample.node: must have the schema of Node, extended"


def test_a_key_and_a_doctype_can_be_asked_for_alone() -> None:
    check_key("sample.node")
    check_doctype(DocType("sample.node", 1, Node))
    with pytest.raises(DefinitionError) as refused:
        check_key("node")
    assert str(refused.value) == "node: must be an owner and a name"
    with pytest.raises(DefinitionError) as refused:
        check_doctype(Node)
    assert str(refused.value) == "doctype: must be a DocType"
