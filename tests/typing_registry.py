"""Registries, as both type checkers see them."""

from typing import assert_type
from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, DocType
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


NODE = DocType("sample.node", 1, Node)
HERE = Registry(
    (
        Owner("sample", (NODE, DocType("sample.tag", 1, Tag))),
        Owner("empty"),
    )
)
assert_type(HERE, Registry)
assert_type(HERE.owners, tuple[Owner, ...])
assert_type(HERE.doctypes, tuple[AnyDocType, ...])
assert_type(HERE.owners[0].name, str)
assert_type(HERE.owners[0].doctypes, tuple[AnyDocType, ...])
assert_type(HERE[Node], DocType[Node])
assert_type(HERE[Tag], DocType[Tag])
assert_type(save(HERE[Node], Node(name="a")), Node)

one = Ref(HERE[Node], UUID(int=7))
assert_type(one, Ref[Node])
assert_type(load(HERE[Node], Ref(HERE[Node], UUID(int=7))), DocType[Node])
assert_type(one.at(HERE[Node], 1, Node(name="a")), Snapshot[Node])

found = HERE.find("sample.node")
assert_type(found, Accepted[AnyDocType] | Rejected[UnknownDocType])
if isinstance(found, Accepted):
    # The record shows only when the program runs, and the type says so.
    assert_type(HERE[found.value.record], DocType[Record])
else:
    assert_type(found.errors[0].key, str)
