"""A kind of record under a name that stays."""

import copy
import pickle
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum
from functools import cache
from operator import eq, ne
from types import SimpleNamespace
from typing import ClassVar, override
from weakref import proxy

import pytest
from apart import authored
from fixed import anew, assert_fixed, gives, is_key, neighbours, read, said
from unasked import Watch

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
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import Record, Schema, schema_of
from dotmac_core.text_field import TextField


@pytest.fixture(autouse=True)
def _no_kind_is_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """K06a: "Making one with `define` reads nothing, asks no kind anything"."""
    Watch(monkeypatch).way(sys.modules[__name__], "define")


def _declare() -> SimpleNamespace:
    """Declare what these tests are asked with."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=20))

    class Other(Record):
        name: Declared[str] = field(TextField(max_length=20))

    class Grading(Record):
        grade: Declared[int] = field(IntegerField(), default=1)

    plain = schema_of(Node)

    full = plain.extended("hr", schema_of(Grading))

    @dataclass(frozen=True)
    class Exact[T](FieldType[T, Absence]):
        """Takes one value only, and counts how often it is asked."""

        asked: ClassVar[list[object]] = []
        allowed: T

        @property
        @override
        def value_type(self) -> type[object]:
            self.asked.append("value_type")
            return type(self.allowed)

        @property
        @override
        def basic(self) -> "Exact[T]":
            self.asked.append("basic")
            return self

        @property
        @override
        def written_type(self) -> type[object]:
            self.asked.append("written_type")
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

    class Tenanted(Record):
        only: Declared[int] = field(Exact(1), default=1)
        tenant: Declared[int] = field(Exact(1), default=1)

    class Versioned(Record):
        version: Declared[int] = field(IntegerField())

    class Owned(Record):
        name: Declared[str] = field(TextField(max_length=20))
        tenant: Declared[str] = field(TextField(max_length=20), default="a")

    class MoreSchema(Schema):
        """An honest subclass, which is not exactly a ``Schema``."""

    return SimpleNamespace(
        Node=Node,
        Other=Other,
        Grading=Grading,
        plain=plain,
        full=full,
        Exact=Exact,
        Number=Number,
        Truth=Truth,
        Counting=Counting,
        Tenanted=Tenanted,
        Versioned=Versioned,
        Owned=Owned,
        MoreSchema=MoreSchema,
    )


@cache
def own() -> SimpleNamespace:
    """Declare on first use, inside ``gives``: at no time of loading."""
    return gives(_declare)


def test_it_gives_what_it_was_given() -> None:
    node = gives(define, "sample.node", 3, own().Node).doctype
    said_of_it = read(node, "key"), read(node, "revision")
    assert said_of_it == ("sample.node", 3)
    assert node.record is own().Node
    assert node.schema is own().plain


def test_it_may_have_fields_from_elsewhere() -> None:
    node = gives(define, "sample.node", 1, own().Node, schema=own().full).doctype
    assert node.schema is own().full
    answer = gives(record_from, node.record, {"name": "a", "hr.grade": 2}, node.schema)
    assert isinstance(answer, Accepted)
    values = gives(values_of, answer.value)
    got = gives(values.of, "hr.grade")
    same = gives(eq, got, 2)
    assert same


def test_the_name_of_the_class_does_not_count() -> None:
    def declare() -> type[Record]:
        class Knot(Record):
            name: Declared[str] = field(gives(TextField, max_length=20))

        return Knot

    Knot = gives(declare)  # noqa: N806  # a class

    got = gives(define, "sample.node", 1, Knot)
    got_2 = gives(define, "sample.node", 1, own().Node)
    keys = read(got.doctype, "key"), read(got_2.doctype, "key")
    assert keys[0] == keys[1]


def test_it_is_compared_by_all_it_says() -> None:
    node = gives(define, "sample.node", 1, own().Node).doctype
    same = gives(define, "sample.node", 1, own().Node, schema=own().plain).doctype
    got = gives(eq, node, same)
    assert got
    got = gives(hash, node)
    got_2 = gives(hash, same)
    assert got == got_2
    got = gives(ne, node, gives(define, "other.node", 1, own().Node).doctype)
    assert got
    got = gives(ne, node, gives(define, "sample.node", 2, own().Node).doctype)
    assert got
    got = gives(ne, node, gives(define, "sample.node", 1, own().Other).doctype)
    assert got
    got = gives(
        ne, node, gives(define, "sample.node", 1, own().Node, schema=own().full).doctype
    )
    assert got


def test_making_one_asks_no_kind_anything() -> None:
    schema = gives(
        gives(schema_of, own().Counting).extended, "hr", gives(schema_of, own().Grading)
    )
    own().Exact.asked.clear()
    gives(define, "sample.count", 1, own().Counting)
    gives(define, "sample.count", 1, own().Counting, schema=schema)
    assert own().Exact.asked == []


def test_refusing_one_asks_no_kind_anything() -> None:
    counted = gives(schema_of, own().Counting)
    own().Exact.asked.clear()
    got = [
        said(define, "sample", 1, own().Counting),
        said(define, "sample.count", 0, own().Counting),
        said(define, "sample.count", 1, Record, schema=counted),
        said(define, "sample.count", 1, own().Tenanted),
        said(define, "sample.node", 1, own().Node, schema=counted),
    ]
    assert got == [
        "DefinitionError: sample: must be an owner and a name",
        "DefinitionError: sample.count: must have a whole number from 1",
        "DefinitionError: sample.count: must have a record with fields",
        "DefinitionError: sample.count.tenant: must not be a field of a record",
        "DefinitionError: sample.node: must have the schema of Node, extended",
    ]
    assert own().Exact.asked == []


def test_what_python_takes_for_equal_is_not_the_same_kind() -> None:
    """``1 == True``, but a field treats them otherwise."""
    one, other = (
        gives(
            define,
            "sample.node",
            1,
            own().Node,
            schema=gives(own().plain.extended, "x", gives(schema_of, more)),
        ).doctype
        for more in (own().Number, own().Truth)
    )
    got = gives(ne, one, other)
    assert got
    got = gives(set, (one, other))
    assert len(got) == 2
    got = gives(ne, one, "sample.node")
    assert got


def test_it_never_changes() -> None:
    assert_fixed(gives(define, "sample.node", 1, own().Node).doctype)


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
    got = said(define, key, 1, own().Node)
    assert got == (f"DefinitionError: {key}: must be an owner and a name")


@pytest.mark.parametrize("revision", [0, -1, True, 1.0, "1", None])
def test_a_wrong_revision_is_refused(revision: object) -> None:
    got = said(define, "sample.node", revision, own().Node)
    assert got == ("DefinitionError: sample.node: must have a whole number from 1")


def no_records() -> dict[str, object]:
    one = own()
    made = one.Node(name="a")
    return {
        "Record": Record,
        "a record": made,
        "dict": dict,
        "a schema": one.plain,
        "None": None,
    }


@pytest.mark.parametrize("label", ["Record", "a record", "dict", "a schema", "None"])
def test_what_is_no_record_is_refused(label: str) -> None:
    record = gives(no_records)[label]
    got = said(define, "sample.node", 1, record)
    assert got == ("DefinitionError: sample.node: must have a record with fields")


def other_schemas() -> dict[str, object]:
    one = own()
    grading = schema_of(one.Grading).members
    return {
        "another": schema_of(one.Other),
        "other fields": Schema("Node", grading),
        "a field too many": Schema("Node", one.plain.members + grading),
        "a record": one.Node,
        "text": "Node",
    }


@pytest.mark.parametrize(
    "label", ["another", "other fields", "a field too many", "a record", "text"]
)
def test_the_schema_of_something_else_is_refused(label: str) -> None:
    schema = gives(other_schemas)[label]
    got = said(define, "sample.node", 1, own().Node, schema=schema)
    assert got == (
        "DefinitionError: sample.node: must have the schema of Node, extended"
    )


def test_a_key_that_can_not_be_shown_is_refused_too() -> None:
    huge = 10**5000
    got = said(define, huge, 1, own().Node)
    assert got == ("DefinitionError: int: must be an owner and a name")


def test_a_key_and_a_doctype_can_be_asked_for_alone() -> None:
    gives(check_key, "sample.node")
    gives(check_doctype, gives(define, "sample.node", 1, own().Node).doctype)
    got = said(check_key, "node")
    assert got == ("DefinitionError: node: must be an owner and a name")
    got = said(check_doctype, own().Node)
    assert got == ("DefinitionError: doctype: must be a DocType")


@pytest.mark.parametrize(
    ("label", "name"), [("Versioned", "version"), ("Owned", "tenant")]
)
def test_what_the_application_says_is_no_field(label: str, name: str) -> None:
    """So nobody outside can say it by sending the values of a record."""
    record = getattr(gives(own), label)
    got = said(define, "sample.node", 1, record)
    assert got == (
        f"DefinitionError: sample.node.{name}: must not be a field of a record"
    )


def test_a_source_may_have_a_field_with_such_a_name() -> None:
    schema = gives(own().plain.extended, "hr", gives(schema_of, own().Versioned))
    got = gives(define, "sample.node", 1, own().Node, schema=schema)
    assert got.doctype.schema is schema


def test_it_gives_a_record_of_its_own_back() -> None:
    node = gives(own().Node, name="a")
    got = gives(gives(define, "sample.node", 1, own().Node).doctype.checked, node)
    assert got is node


def other_records() -> dict[str, object]:
    return {
        "of another class": own().Other(name="a"),
        "values": {"name": "a"},
        "None": None,
    }


@pytest.mark.parametrize("label", ["of another class", "values", "None"])
def test_another_record_is_refused(label: str) -> None:
    record = gives(other_records)[label]
    defined = gives(define, "sample.node", 1, own().Node)
    got = said(defined.doctype.checked, record)
    assert got == ("DefinitionError: sample.node: must have a record of this DocType")


class Silent:
    """Can't be shown, as a UUID that Python made of ``1.5``."""

    @override
    def __str__(self) -> str:
        raise TypeError


def test_what_is_no_text_is_named_by_its_class() -> None:
    silent = Silent()
    got = said(define, silent, 1, own().Node)
    assert got == ("DefinitionError: Silent: must be an owner and a name")


class Key(StrEnum):
    NODE = "sample.node"


def test_what_only_stands_for_a_text_is_named_by_its_class() -> None:
    """It says that it is a ``str``, and can't be used as one."""
    stand_in = proxy(Key.NODE)
    got = said(define, stand_in, 1, own().Node)
    assert got == (
        f"DefinitionError: {type(proxy(Key.NODE)).__name__}: "
        "must be an owner and a name"
    )


def test_it_shows_no_default() -> None:
    def declare() -> type[Record]:
        class Hidden(Record):
            name: Declared[str] = field(
                gives(TextField, max_length=20), default="hidden words"
            )

        return Hidden

    Hidden = gives(declare)  # noqa: N806  # a class

    shown = gives(repr, gives(define, "sample.node", 7, Hidden).doctype)
    assert "hidden words" not in shown
    assert shown == "DocType(sample.node, revision 7)"


def test_a_revision_that_can_not_be_shown_is_named_by_its_class() -> None:
    got = gives(repr, gives(define, "sample.node", 7, own().Node).doctype)
    assert got == "DocType(sample.node, revision 7)"
    huge = gives(define, "sample.node", 10**5000, own().Node).doctype
    got = gives(repr, huge)
    assert got == "DocType(sample.node, revision int)"


def test_the_part_to_read_is_no_kind_by_itself() -> None:
    got = gives(define, "sample.node", 1, own().Node)
    assert isinstance(got.doctype, AnyDocType)
    answer = said(AnyDocType, "sample.node", 1, own().Node, own().plain)
    assert answer.startswith(("TypeError: ",)), answer


def test_nothing_of_it_can_be_replaced() -> None:
    """Pyright doesn't look at what ``replace`` is given."""
    node = gives(define, "sample.node", 1, own().Node).doctype
    for changes in (
        {},
        {"revision": 2},
        {"record": own().Other, "schema": gives(schema_of, own().Other)},
    ):
        answer = said(replace, node, **changes)
        assert answer.startswith(("TypeError: ", "ValueError: ")), answer


@pytest.mark.parametrize(
    "key",
    [
        "sample.tenant",
        "sample.version",
        "tenant.node",
        "version.node",
        "sample." + "x" * 56,
        "sample." + "x" * 57,
        "s." + "x" * 200,
        "x" * 200 + ".node",
    ],
)
def test_the_rule_of_a_key_keeps_no_word_and_no_length(key: str) -> None:
    """The two kept names are names of fields, and the paper gives no length."""
    made = gives(define, key, 1, own().Node)
    got = read(made.doctype, "key")
    assert got == key
    answer = said(check_key, key)
    assert answer == "made", answer


@pytest.mark.parametrize("source", ["tenant", "version"])
def test_a_source_may_be_called_by_a_kept_name(source: str) -> None:
    node = own().Node
    more = gives(schema_of, own().Other)
    schema = gives(gives(schema_of, node).extended, source, more)
    made = gives(define, "sample.node", 1, node, schema=schema)
    got = gives(eq, made.doctype.schema, schema)
    assert got


def _as_copy_replace(made: object, /, **changes: object) -> object:
    """Do what ``copy.replace`` of Python 3.13 does; 3.12 has none."""
    how = getattr(type(made), "__replace__", None)
    if how is None:
        msg = "replacement isn't supported"
        raise TypeError(msg)
    return how(made, **changes)


def test_copy_replace_makes_no_kind() -> None:
    """3.13 has ``copy.replace``; on 3.12 its rule is asked by hand."""
    node = gives(define, "sample.node", 1, own().Node).doctype
    for replacing in (_as_copy_replace, getattr(copy, "replace", _as_copy_replace)):
        for changes in ({}, {"key": "sample.other"}, {"revision": 2}):
            answer = said(replacing, node, **changes)
            assert answer.startswith(("TypeError: ",)), answer


def test_a_kind_is_read_from_what_define_gives() -> None:
    made = gives(define, "sample.node", 1, own().Node)
    got = gives(eq, made.doctype, gives(define, "sample.node", 1, own().Node).doctype)
    assert got
    got = gives(eq, made, gives(Defined, made.doctype))
    assert got
    assert_fixed(made)


@pytest.mark.parametrize("label", ["a record class", "a key", "None"])
def test_what_is_no_kind_is_not_read_from_it(label: str) -> None:
    given = {"a record class": gives(own).Node, "a key": "sample.node", "None": None}[
        label
    ]
    got = said(Defined, given)
    assert got == ("DefinitionError: doctype: must be a DocType")


def test_the_class_of_a_kind_makes_none() -> None:
    """One value fits the constructor, and that one is refused."""
    got = said(DocType, None)
    assert got == ("DefinitionError: doctype: must be made by define")


@pytest.mark.parametrize(
    "call",
    [
        lambda: said(DocType),
        lambda: said(DocType, "sample.node", 1, own().Node),
        lambda: said(DocType, seal=None),
        lambda: said(DocType, record=own().Node),
    ],
    ids=["nothing", "as it was", "by name", "a keyword"],
)
def test_where_nothing_fits_python_says_so_itself(call: Callable[[], str]) -> None:
    answer = call()
    assert answer.startswith(("TypeError: ",)), answer


def test_nothing_of_a_made_kind_can_be_replaced() -> None:
    """Pyright doesn't look at what ``replace`` is given."""
    made = gives(define, "sample.node", 1, own().Node)
    other = gives(define, "sample.node", 1, own().Other).doctype
    for replacing in (replace, getattr(copy, "replace", replace)):
        for changes in ({}, {"doctype": other}):
            answer = said(replacing, made, **changes)
            assert answer.startswith(("TypeError: ", "ValueError: ")), answer


def test_a_copy_of_a_made_kind_is_equal_and_works() -> None:
    made = gives(define, "sample.node", 1, own().Node)
    node = gives(own().Node, name="a")
    for copied in (gives(copy.copy, made), gives(copy.deepcopy, made)):
        got = gives(eq, copied, made)
        assert got
        got = gives(eq, copied.doctype, made.doctype)
        assert got
        got = gives(copied.doctype.checked, node)
        assert got is node


def test_a_made_kind_that_was_stored_comes_back_equal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def declare() -> type[Record]:
        class Node(Record):
            __qualname__ = "Stored"  # Python stores a class by this name in a module
            name: Declared[str] = field(TextField(max_length=20))

        return Node

    node = gives(declare)
    monkeypatch.setattr(sys.modules[__name__], "Stored", node, raising=False)
    made = gives(define, "sample.node", 1, node)
    stored = gives(pickle.dumps, made)
    back = gives(pickle.loads, stored)  # our own bytes
    got = gives(eq, back, made)
    assert got


def test_the_schema_is_exactly_one() -> None:
    more_schema = gives(own().MoreSchema, own().plain.name, own().plain.members)
    got = said(define, "sample.node", 1, own().Node, schema=more_schema)
    assert got == (
        "DefinitionError: sample.node: must have the schema of Node, extended"
    )


def test_a_schema_made_again_from_data_is_the_same() -> None:
    again = gives(Schema, anew(own().plain.name), own().plain.members)
    got = gives(define, "sample.node", 1, own().Node, schema=again)
    assert got.doctype.schema is again


def test_each_name_of_a_signature_is_the_papers() -> None:
    """A right use by name: ``define(key, revision, record, *, schema=None)``."""
    one = gives(own)
    made = gives(define, key="sample.node", revision=1, record=one.Node, schema=None)
    got = gives(eq, made, gives(define, "sample.node", 1, one.Node))
    assert got
    gives(check_key, key="sample.node")
    gives(check_doctype, doctype=made.doctype)
    got = gives(eq, gives(Defined, doctype=made.doctype), made)
    assert got
    node = gives(one.Node, name="a")
    got = gives(made.doctype.checked, record=node)
    assert got is node


# Each promise beside what looks like it: a text and its trimmed or folded form, a
# record class and something like one, identity and equality, a name and the class.


@pytest.mark.parametrize(
    "key",
    [
        " sample.node",
        "sample.node ",
        "\tsample.node",
        "sample.node\n",
        "sample .node",
        "sample. node",
        " sample.node ",
    ],
)
def test_no_space_is_taken_off_a_key(key: str) -> None:
    words = f"DefinitionError: {key}: must be an owner and a name"
    alone = said(check_key, key)
    assert alone == words
    made = said(define, key, 1, own().Node)
    assert made == words


def test_no_case_of_a_key_is_folded() -> None:
    kinds = [
        gives(define, key, 1, own().Node).doctype
        for key in ("sample.node", "Sample.node", "sample.Node")
    ]
    keys = [read(kind, "key") for kind in kinds]
    assert keys == ["sample.node", "Sample.node", "sample.Node"]
    distinct = gives(set, kinds)
    assert len(distinct) == 3


@pytest.mark.parametrize("name", ["Posing", "Record"])
def test_a_class_that_only_has_a_schema_is_no_record(name: str) -> None:
    base = authored("Record")
    posing = authored(name, base, __schema__=own().plain)
    got = said(define, "sample.node", 1, posing)
    assert got == "DefinitionError: sample.node: must have a record with fields"


class Claiming(type(Record)):
    """Calls its classes equal to every one, as an author's metaclass may."""

    @override
    def __eq__(cls, other: object) -> bool:
        return True

    @override
    def __ne__(cls, other: object) -> bool:
        return False

    __hash__ = type.__hash__


class Unhashed(type(Record)):
    """Makes classes that can be no key of a dictionary."""

    __hash__ = None


def of_an_author(meta: type) -> type[Record]:
    """Declare a record of the same name and fields each time it is asked."""

    class Twin(Record, metaclass=meta):
        name: Declared[str] = field(TextField(max_length=20))

    return Twin


def test_a_class_equal_to_record_is_still_a_record_of_its_own() -> None:
    odd = gives(of_an_author, Claiming)
    kind = gives(define, "sample.node", 1, odd).doctype
    assert kind.record is odd


@pytest.mark.parametrize("meta", [type(Record), Claiming], ids=["plain", "claiming"])
def test_two_classes_of_one_name_are_two_records(meta: type) -> None:
    one = gives(of_an_author, meta)
    two = gives(of_an_author, meta)
    assert one.__qualname__ == two.__qualname__
    first = gives(define, "sample.node", 1, one).doctype
    second = gives(define, "sample.node", 1, two).doctype
    unequal = gives(ne, first, second)
    assert unequal is True
    equal = gives(eq, first, second)
    assert equal is False
    again_made = gives(define, "sample.node", 1, one).doctype
    same = gives(eq, first, again_made)
    assert same is True


def test_a_kind_of_an_unhashable_class_has_a_hash() -> None:
    record = gives(of_an_author, Unhashed)
    first = gives(define, "sample.node", 1, record).doctype
    second = gives(define, "sample.node", 1, record).doctype
    hashed = gives(hash, first), gives(hash, second)
    assert hashed[0] == hashed[1]
    held = gives(set, (first, second))
    assert len(held) == 1


def test_a_key_one_character_away_is_another_kind_or_none() -> None:
    right = "s01.node_01"
    kind = gives(define, right, 1, own().Node).doctype
    wrong = []
    for near in neighbours(right):
        if not is_key(near):
            answer = said(define, near, 1, own().Node)
            if not answer.startswith("DefinitionError: "):
                wrong.append((near, answer))
            continue
        other = gives(define, near, 1, own().Node).doctype
        same = gives(eq, other, kind) or gives(eq, kind, other)
        if read(other, "key") != near or same:
            wrong.append((near, read(other, "key")))
    assert wrong == []


def near_names() -> type[Record]:
    """Declare the fields that are near the two kept names."""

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

    return Near


def test_only_the_very_name_is_kept_for_the_application() -> None:
    near = gives(near_names)
    members = gives(schema_of, near).members
    assert len(members) == 47
    answer = said(define, "sample.named", 1, near)
    assert answer == "made"
