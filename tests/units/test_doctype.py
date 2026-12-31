"""A kind of record under a name that stays."""

import copy
import pickle
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import ClassVar, override
from weakref import proxy

import pytest
from fixed import anew, assert_fixed, is_key, neighbours, said

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import (
    AnyDocType,
    Defined,
    DocType,
    check_doctype,
    check_key,
    define,
)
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
    node = define("sample.node", 3, Node).doctype
    assert (node.key, node.revision, node.record) == ("sample.node", 3, Node)
    assert node.schema is OWN


def test_it_may_have_fields_from_elsewhere() -> None:
    node = define("sample.node", 1, Node, schema=FULL).doctype
    assert node.schema is FULL
    answer = record_from(node.record, {"name": "a", "hr.grade": 2}, node.schema)
    assert isinstance(answer, Accepted)
    assert values_of(answer.value).of("hr.grade") == 2


def test_the_name_of_the_class_does_not_count() -> None:
    class Knot(Record):
        name: Declared[str] = field(TextField(max_length=20))

    assert (
        define("sample.node", 1, Knot).doctype.key
        == define("sample.node", 1, Node).doctype.key
    )


def test_it_is_compared_by_all_it_says() -> None:
    node = define("sample.node", 1, Node).doctype
    same = define("sample.node", 1, Node, schema=OWN).doctype
    assert node == same
    assert hash(node) == hash(same)
    assert node != define("other.node", 1, Node).doctype
    assert node != define("sample.node", 2, Node).doctype
    assert node != define("sample.node", 1, Other).doctype
    assert node != define("sample.node", 1, Node, schema=FULL).doctype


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
    define("sample.count", 1, Counting)
    define("sample.count", 1, Counting, schema=schema)
    assert Exact.asked == []


def test_what_python_takes_for_equal_is_not_the_same_kind() -> None:
    """``1 == True``, but a field treats them otherwise."""
    one, other = (
        define(
            "sample.node", 1, Node, schema=OWN.extended("x", schema_of(more))
        ).doctype
        for more in (Number, Truth)
    )
    assert one != other
    assert len({one, other}) == 2
    assert one != "sample.node"


def test_it_never_changes() -> None:
    assert_fixed(define("sample.node", 1, Node).doctype)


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
        define(key, 1, Node)
    assert str(refused.value) == f"{key}: must be an owner and a name"


@pytest.mark.parametrize("revision", [0, -1, True, 1.0, "1", None])
def test_a_wrong_revision_is_refused(revision: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        define("sample.node", revision, Node)
    assert str(refused.value) == "sample.node: must have a whole number from 1"


@pytest.mark.parametrize("record", [Record, Node(name="a"), dict, OWN, None], ids=repr)
def test_what_is_no_record_is_refused(record: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        define("sample.node", 1, record)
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
        define("sample.node", 1, Node, schema=schema)
    assert str(refused.value) == "sample.node: must have the schema of Node, extended"


def test_a_key_that_can_not_be_shown_is_refused_too() -> None:
    huge = 10**5000
    with pytest.raises(DefinitionError) as refused:
        define(huge, 1, Node)
    assert str(refused.value) == "int: must be an owner and a name"


def test_a_key_and_a_doctype_can_be_asked_for_alone() -> None:
    check_key("sample.node")
    check_doctype(define("sample.node", 1, Node).doctype)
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
        define("sample.node", 1, record)
    assert str(refused.value) == f"sample.node.{name}: must not be a field of a record"


def test_a_source_may_have_a_field_with_such_a_name() -> None:
    schema = OWN.extended("hr", schema_of(Versioned))
    assert define("sample.node", 1, Node, schema=schema).doctype.schema is schema


def test_it_gives_a_record_of_its_own_back() -> None:
    node = Node(name="a")
    assert define("sample.node", 1, Node).doctype.checked(node) is node


@pytest.mark.parametrize("record", [Other(name="a"), {"name": "a"}, None], ids=repr)
def test_another_record_is_refused(record: object) -> None:
    defined = define("sample.node", 1, Node)
    with pytest.raises(DefinitionError) as refused:
        defined.doctype.checked(record)
    said = "sample.node: must have a record of this DocType"
    assert str(refused.value) == said


class Silent:
    """Can't be shown, as a UUID that Python made of ``1.5``."""

    @override
    def __str__(self) -> str:
        raise TypeError


def test_what_is_no_text_is_named_by_its_class() -> None:
    silent = Silent()
    with pytest.raises(DefinitionError) as refused:
        define(silent, 1, Node)
    assert str(refused.value) == "Silent: must be an owner and a name"


class Key(StrEnum):
    NODE = "sample.node"


def test_what_only_stands_for_a_text_is_named_by_its_class() -> None:
    """It says that it is a ``str``, and can't be used as one."""
    stand_in = proxy(Key.NODE)
    with pytest.raises(DefinitionError) as refused:
        define(stand_in, 1, Node)
    said = f"{type(proxy(Key.NODE)).__name__}: must be an owner and a name"
    assert str(refused.value) == said


def test_it_shows_no_default() -> None:
    class Hidden(Record):
        name: Declared[str] = field(TextField(max_length=20), default="hidden words")

    shown = repr(define("sample.node", 7, Hidden).doctype)
    assert "hidden words" not in shown
    assert shown == "DocType(sample.node, revision 7)"


def test_a_revision_that_can_not_be_shown_is_named_by_its_class() -> None:
    assert (
        repr(define("sample.node", 7, Node).doctype)
        == "DocType(sample.node, revision 7)"
    )
    huge = define("sample.node", 10**5000, Node).doctype
    assert repr(huge) == "DocType(sample.node, revision int)"


def test_the_part_to_read_is_no_kind_by_itself() -> None:
    assert isinstance(define("sample.node", 1, Node).doctype, AnyDocType)
    with pytest.raises(TypeError):
        AnyDocType("sample.node", 1, Node, OWN)


def test_nothing_of_it_can_be_replaced() -> None:
    """Pyright doesn't look at what ``replace`` is given."""
    node = define("sample.node", 1, Node).doctype
    for changes in ({}, {"revision": 2}, {"record": Other, "schema": schema_of(Other)}):
        with pytest.raises((TypeError, ValueError)):
            replace(node, **changes)


def test_a_kind_is_read_from_what_define_gives() -> None:
    made = define("sample.node", 1, Node)
    assert made.doctype == define("sample.node", 1, Node).doctype
    assert made == Defined(made.doctype)
    assert_fixed(made)


@pytest.mark.parametrize("given", [Node, "sample.node", None], ids=repr)
def test_what_is_no_kind_is_not_read_from_it(given: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Defined(given)
    assert str(refused.value) == "doctype: must be a DocType"


def test_the_class_of_a_kind_makes_none() -> None:
    """One value fits the constructor, and that one is refused."""
    with pytest.raises(DefinitionError) as refused:
        DocType(None)
    assert str(refused.value) == "doctype: must be made by define"


@pytest.mark.parametrize(
    "call",
    [
        DocType,
        lambda: DocType("sample.node", 1, Node),
        lambda: DocType(seal=None),
        lambda: DocType(record=Node),
    ],
    ids=["nothing", "as it was", "by name", "a keyword"],
)
def test_where_nothing_fits_python_says_so_itself(call: Callable[[], object]) -> None:
    with pytest.raises(TypeError):
        call()


def test_nothing_of_a_made_kind_can_be_replaced() -> None:
    """Pyright doesn't look at what ``replace`` is given."""
    made = define("sample.node", 1, Node)
    other = define("sample.node", 1, Other).doctype
    for replacing in (replace, getattr(copy, "replace", replace)):
        for changes in ({}, {"doctype": other}):
            with pytest.raises((TypeError, ValueError)):
                replacing(made, **changes)


def test_a_copy_of_a_made_kind_is_equal_and_works() -> None:
    made = define("sample.node", 1, Node)
    node = Node(name="a")
    for copied in (copy.copy(made), copy.deepcopy(made)):
        assert copied == made
        assert copied.doctype == made.doctype
        assert copied.doctype.checked(node) is node


def test_a_made_kind_that_was_stored_comes_back_equal() -> None:
    made = define("sample.node", 1, Node)
    assert pickle.loads(pickle.dumps(made)) == made  # noqa: S301 - our own bytes


class MoreSchema(Schema):
    """An honest subclass, which is not exactly a ``Schema``."""


def test_the_schema_is_exactly_one() -> None:
    more_schema = MoreSchema(OWN.name, OWN.members)
    with pytest.raises(DefinitionError) as wrong:
        define("sample.node", 1, Node, schema=more_schema)
    assert str(wrong.value) == "sample.node: must have the schema of Node, extended"


def test_a_schema_made_again_from_data_is_the_same() -> None:
    again = Schema(anew(OWN.name), OWN.members)
    assert define("sample.node", 1, Node, schema=again).doctype.schema is again


def test_a_key_one_character_away_is_another_kind_or_none() -> None:
    right = "s01.node_01"
    kind = define(right, 1, Node).doctype
    wrong = []
    for near in neighbours(right):
        if not is_key(near):
            answer = said(define, near, 1, Node)
            if not answer.startswith("DefinitionError: "):
                wrong.append((near, answer))
            continue
        other = define(near, 1, Node).doctype
        if other.key != near or other == kind or kind == other:
            wrong.append((near, other.key))
    assert wrong == []


class Near(Record):
    """One character added, replaced or removed at each place of the two names."""

    enant: Declared[str] = field(TextField(max_length=9))
    xenant: Declared[str] = field(TextField(max_length=9))
    tnant: Declared[str] = field(TextField(max_length=9))
    txnant: Declared[str] = field(TextField(max_length=9))
    teant: Declared[str] = field(TextField(max_length=9))
    texant: Declared[str] = field(TextField(max_length=9))
    tennt: Declared[str] = field(TextField(max_length=9))
    tenxnt: Declared[str] = field(TextField(max_length=9))
    tenat: Declared[str] = field(TextField(max_length=9))
    tenaxt: Declared[str] = field(TextField(max_length=9))
    tenan: Declared[str] = field(TextField(max_length=9))
    tenanx: Declared[str] = field(TextField(max_length=9))
    xtenant: Declared[str] = field(TextField(max_length=9))
    txenant: Declared[str] = field(TextField(max_length=9))
    texnant: Declared[str] = field(TextField(max_length=9))
    tenxant: Declared[str] = field(TextField(max_length=9))
    tenaxnt: Declared[str] = field(TextField(max_length=9))
    tenanxt: Declared[str] = field(TextField(max_length=9))
    tenantx: Declared[str] = field(TextField(max_length=9))
    Tenant: Declared[str] = field(TextField(max_length=9))
    tenant_: Declared[str] = field(TextField(max_length=9))
    tenant0: Declared[str] = field(TextField(max_length=9))
    ersion: Declared[str] = field(TextField(max_length=9))
    xersion: Declared[str] = field(TextField(max_length=9))
    vrsion: Declared[str] = field(TextField(max_length=9))
    vxrsion: Declared[str] = field(TextField(max_length=9))
    vesion: Declared[str] = field(TextField(max_length=9))
    vexsion: Declared[str] = field(TextField(max_length=9))
    verion: Declared[str] = field(TextField(max_length=9))
    verxion: Declared[str] = field(TextField(max_length=9))
    verson: Declared[str] = field(TextField(max_length=9))
    versxon: Declared[str] = field(TextField(max_length=9))
    versin: Declared[str] = field(TextField(max_length=9))
    versixn: Declared[str] = field(TextField(max_length=9))
    versio: Declared[str] = field(TextField(max_length=9))
    versiox: Declared[str] = field(TextField(max_length=9))
    xversion: Declared[str] = field(TextField(max_length=9))
    vxersion: Declared[str] = field(TextField(max_length=9))
    vexrsion: Declared[str] = field(TextField(max_length=9))
    verxsion: Declared[str] = field(TextField(max_length=9))
    versxion: Declared[str] = field(TextField(max_length=9))
    versixon: Declared[str] = field(TextField(max_length=9))
    versioxn: Declared[str] = field(TextField(max_length=9))
    versionx: Declared[str] = field(TextField(max_length=9))
    Version: Declared[str] = field(TextField(max_length=9))
    version_: Declared[str] = field(TextField(max_length=9))
    version0: Declared[str] = field(TextField(max_length=9))


def test_only_the_very_name_is_kept_for_the_application() -> None:
    assert len(schema_of(Near).members) == 47
    assert said(define, "sample.named", 1, Near) == "made"
