"""A kind of record under a name that stays."""

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import ClassVar, override
from weakref import proxy

import pytest
from fixed import assert_fixed

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, DocType, check_doctype, check_key
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)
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


@dataclass(frozen=True)
class Exact[T](FieldType[T, Absence]):
    """Takes one value only, and counts how often it is asked."""

    asked: ClassVar[list[object]] = []
    allowed: T

    @property
    @override
    def value_type(self) -> type[object]:
        return type(self.allowed)

    @override
    def validate(self, value: object) -> Accepted[T] | Rejected[Absence]:
        self.asked.append(value)
        fine = type(value) is type(self.allowed) and value == self.allowed
        return Accepted(self.allowed) if fine else absence(value)


class Number(Record):
    only: Declared[int] = field(Exact(1))


class Truth(Record):
    only: Declared[bool] = field(Exact(allowed=True))


class Counting(Record):
    count: Declared[int] = field(Exact(1), default=1)


def test_making_one_asks_no_kind_anything() -> None:
    schema = schema_of(Counting).extended("hr", schema_of(Grading))
    Exact.asked.clear()
    DocType("sample.count", 1, Counting)
    DocType("sample.count", 1, Counting, schema=schema)
    assert Exact.asked == []


def test_what_python_takes_for_equal_is_not_the_same_kind() -> None:
    """``1 == True``, but a field treats them otherwise."""
    one, other = (
        DocType("sample.node", 1, Node, schema=OWN.extended("x", schema_of(more)))
        for more in (Number, Truth)
    )
    assert one != other
    assert len({one, other}) == 2
    assert one != "sample.node"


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


def test_a_key_that_can_not_be_shown_is_refused_too() -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType(10**5000, 1, Node)
    assert str(refused.value) == "int: must be an owner and a name"


def test_a_key_and_a_doctype_can_be_asked_for_alone() -> None:
    check_key("sample.node")
    check_doctype(DocType("sample.node", 1, Node))
    with pytest.raises(DefinitionError) as refused:
        check_key("node")
    assert str(refused.value) == "node: must be an owner and a name"
    with pytest.raises(DefinitionError) as refused:
        check_doctype(Node)
    assert str(refused.value) == "doctype: must be a DocType"


class Versioned(Record):
    version: Declared[int] = field(IntegerField())


class Owned(Record):
    name: Declared[str] = field(TextField(max_length=20))
    tenant: Declared[str] = field(TextField(max_length=20), default="a")


@pytest.mark.parametrize(
    ("record", "name"), [(Versioned, "version"), (Owned, "tenant")]
)
def test_what_the_application_says_is_no_field(record: object, name: str) -> None:
    """So nobody outside can say it by sending the values of a record."""
    with pytest.raises(DefinitionError) as refused:
        DocType("sample.node", 1, record)
    assert str(refused.value) == f"sample.node.{name}: must not be a field of a record"


def test_a_source_may_have_a_field_with_such_a_name() -> None:
    schema = OWN.extended("hr", schema_of(Versioned))
    assert DocType("sample.node", 1, Node, schema=schema).schema is schema


def test_it_gives_a_record_of_its_own_back() -> None:
    node = Node(name="a")
    assert DocType("sample.node", 1, Node).checked(node) is node


@pytest.mark.parametrize("record", [Other(name="a"), {"name": "a"}, None], ids=repr)
def test_another_record_is_refused(record: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType("sample.node", 1, Node).checked(record)
    said = "sample.node: must have a record of this DocType"
    assert str(refused.value) == said


class Silent:
    """Can't be shown, as a UUID that Python made of ``1.5``."""

    @override
    def __str__(self) -> str:
        raise TypeError


def test_what_is_no_text_is_named_by_its_class() -> None:
    with pytest.raises(DefinitionError) as refused:
        DocType(Silent(), 1, Node)
    assert str(refused.value) == "Silent: must be an owner and a name"


class Key(StrEnum):
    NODE = "sample.node"


def test_what_only_stands_for_a_text_is_named_by_its_class() -> None:
    """It says that it is a ``str``, and can't be used as one."""
    with pytest.raises(DefinitionError) as refused:
        DocType(proxy(Key.NODE), 1, Node)
    said = f"{type(proxy(Key.NODE)).__name__}: must be an owner and a name"
    assert str(refused.value) == said


def test_it_shows_no_default() -> None:
    class Hidden(Record):
        name: Declared[str] = field(TextField(max_length=20), default="hidden words")

    shown = repr(DocType("sample.node", 7, Hidden))
    assert "hidden words" not in shown
    assert shown == "DocType(sample.node, revision 7)"


def test_a_revision_that_can_not_be_shown_is_named_by_its_class() -> None:
    assert repr(DocType("sample.node", 7, Node)) == "DocType(sample.node, revision 7)"
    huge = DocType("sample.node", 10**5000, Node)
    assert repr(huge) == "DocType(sample.node, revision int)"


def test_the_part_to_read_is_no_kind_by_itself() -> None:
    assert isinstance(DocType("sample.node", 1, Node), AnyDocType)
    with pytest.raises(TypeError):
        AnyDocType("sample.node", 1, Node, OWN)


def test_nothing_of_it_can_be_replaced() -> None:
    """Pyright doesn't look at what ``replace`` is given."""
    node = DocType("sample.node", 1, Node)
    for changes in ({}, {"revision": 2}, {"record": Other, "schema": schema_of(Other)}):
        with pytest.raises((TypeError, ValueError)):
            replace(node, **changes)
