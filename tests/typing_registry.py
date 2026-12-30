"""Registries, as both type checkers see them."""

from typing import assert_type
from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, Defined, DocType, define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref, Snapshot
from dotmac_core.text_field import TextField


class Node(Record):
    """A record with a kind."""

    name: Declared[str] = field(TextField(max_length=9))


class Tag(Record):
    """A record with another kind."""

    name: Declared[str] = field(TextField(max_length=9))


def load[R: Record](doctype: DocType[R], ref: Ref[R]) -> DocType[R]:
    """Stand for what reads a record by its reference."""
    return ref.expect(doctype)


def save[R: Record](doctype: DocType[R], record: R) -> R:
    """Stand for what writes a record."""
    return doctype.checked(record)


def batch[R: Record](doctype: DocType[R], record: R) -> list[R]:
    """Stand for what writes records of one kind."""
    return [doctype.checked(record)]


NODE = define("sample.node", 1, Node).doctype
HERE = Registry(
    (
        Owner("sample", (NODE, define("sample.tag", 1, Tag).doctype)),
        Owner("empty"),
    )
)
assert_type(HERE, Registry)
assert_type(HERE.owners, tuple[Owner, ...])
assert_type(HERE.doctypes, tuple[AnyDocType, ...])
assert_type(HERE.owners[0].name, str)
assert_type(HERE.owners[0].doctypes, tuple[AnyDocType, ...])
assert_type(HERE[Node], Defined[Node])
assert_type(HERE[Node].doctype, DocType[Node])
assert_type(HERE[Tag].doctype, DocType[Tag])
assert_type(save(HERE[Node].doctype, Node(name="a")), Node)

# Where the code around asks for a wider type, the right record is still taken.
rows: list[Record] = []
rows.extend(batch(HERE[Node].doctype, Node(name="a")))
rows.extend(batch(NODE, Node(name="a")))
nodes: list[Node] = batch(HERE[Node].doctype, Node(name="a"))

one = Ref(HERE[Node].doctype, UUID(int=7))
assert_type(one, Ref[Node])
assert_type(
    load(HERE[Node].doctype, Ref(HERE[Node].doctype, UUID(int=7))), DocType[Node]
)
assert_type(one.at(HERE[Node].doctype, 1, Node(name="a")), Snapshot[Node])

found = HERE.find("sample.node")
assert_type(found, Accepted[AnyDocType] | Rejected[UnknownDocType])
if isinstance(found, Accepted):
    # The record shows only when the program runs, and the type says so.
    assert_type(HERE[found.value.record].doctype, DocType[Record])
else:
    assert_type(found.errors[0].key, str)
