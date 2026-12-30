"""Kinds of records, as both type checkers see them."""

from typing import assert_type

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import (
    Defined,
    DocType,
    define,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from
from dotmac_core.schema import Record, Schema, SchemaFault, schema_of
from dotmac_core.text_field import TextField


class Node(Record):
    """A record with a kind."""

    name: Declared[str] = field(TextField(max_length=9))


class Grading(Record):
    """Declared by a module."""

    grade: Declared[str] = field(TextField(max_length=2))


node = define("sample.node", 1, Node).doctype
assert_type(node, DocType[Node])
assert_type(node.key, str)
assert_type(node.revision, int)
assert_type(node.record, type[Node])
assert_type(node.schema, Schema)

full = define(
    "sample.node",
    1,
    Node,
    schema=schema_of(Node).extended("hr", schema_of(Grading)),
).doctype
assert_type(full.schema, Schema)
answer = record_from(full.record, {"name": "a"}, full.schema)
assert_type(answer, Accepted[Node] | Rejected[SchemaFault])


class Item(Record):
    """A record of another kind."""

    name: Declared[str] = field(TextField(max_length=9))


def batch[R: Record](doctype: DocType[R], record: R) -> list[R]:
    """Stand for what saves records of one kind."""
    return [doctype.checked(record)]


def kind_of[R: Record](record: type[R]) -> DocType[R]:
    """Make a kind for a record class that is given."""
    return define("sample.given", 1, record).doctype


assert_type(define("sample.item", 1, Item), Defined[Item])
assert_type(kind_of(Item), DocType[Item])
assert_type(define("sample.any", 1, Record).doctype, DocType[Record])

rows: list[Record] = []
rows.extend(batch(define("sample.item", 1, Item).doctype, Item(name="a")))
rows.extend(batch(kind_of(Item), Item(name="a")))
items: list[Item] = batch(define("sample.item", 1, Item).doctype, Item(name="a"))
