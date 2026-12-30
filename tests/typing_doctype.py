"""Kinds of records, as both type checkers see them."""

from typing import assert_type

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType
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


node = DocType("sample.node", 1, Node)
assert_type(node, DocType[Node])
assert_type(node.key, str)
assert_type(node.revision, int)
assert_type(node.record, type[Node])
assert_type(node.schema, Schema)

full = DocType(
    "sample.node",
    1,
    Node,
    schema=schema_of(Node).extended("hr", schema_of(Grading)),
)
assert_type(full.schema, Schema)
answer = record_from(full.record, {"name": "a"}, full.schema)
assert_type(answer, Accepted[Node] | Rejected[SchemaFault])
