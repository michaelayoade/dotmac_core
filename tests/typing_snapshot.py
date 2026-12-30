"""References and snapshots, as both type checkers see them."""

from typing import assert_type
from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import (
    AnyDocType,
    DocType,
    define,
)
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref, Snapshot
from dotmac_core.text_field import TextField


class Node(Record):
    """A record with a kind."""

    name: Declared[str] = field(TextField(max_length=9))


def load[R: Record](doctype: DocType[R], ref: Ref[R]) -> DocType[R]:
    """Stand for what reads a record by its reference."""
    return ref.expect(doctype)


def keys(doctypes: tuple[AnyDocType, ...]) -> list[str]:
    """Stand for what takes kinds of any record."""
    return [one.key for one in doctypes]


NODE = define("sample.node", 1, Node).doctype
one = Ref(NODE, UUID(int=7))
assert_type(one, Ref[Node])
assert_type(one.target, str)
assert_type(one.id, UUID)
assert_type(one.expect(NODE), DocType[Node])
assert_type(load(NODE, one), DocType[Node])

first = one.at(NODE, 1, Node(name="a"))
assert_type(first, Snapshot[Node])
assert_type(first.doctype, DocType[Node])
assert_type(first.ref, Ref[Node])
assert_type(first.version, int)
assert_type(first.record.name, str)
assert_type(first.next(Node(name="b")), Snapshot[Node])
keys((NODE,))
assert_type(NODE.checked(Node(name="a")), Node)
