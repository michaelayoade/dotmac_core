"""Links, as both type checkers see them."""

from typing import assert_type
from uuid import UUID

from dotmac_core.conformance import problems
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.link import (
    Link,
    OnDelete,
    Pointer,
    link_of,
    may_be_null,
)
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref


class Node(Record):
    """Points to its own kind."""

    parent: Declared[Ref["Node"] | None] = field(
        Nullable(Link("sample.node", Ref["Node"])), default=None
    )


class Item(Record):
    """Points to another kind, and to one that comes later."""

    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))
    other: Declared[Ref["Later"]] = field(Link("sample.later", Ref["Later"]))
    data: Declared[Ref[Record] | None] = field(
        Nullable(Link("sample.node", Ref[Record])), default=None
    )


class Later(Record):
    """Comes after what points to it."""

    item: Declared[Ref[Item]] = field(Link("sample.item", Ref[Item]))


NODE = define("sample.node", 1, Node).doctype
LATER = define("sample.later", 1, Later).doctype
SEVEN = UUID(int=7)

assert_type(Node().parent, Ref[Node] | None)
assert_type(Node(parent=Ref(NODE, SEVEN)).parent, Ref[Node] | None)
item = Item(node=Ref(NODE, SEVEN), other=Ref(LATER, SEVEN))
assert_type(item.node, Ref[Node])
assert_type(item.other, Ref[Later])
assert_type(item.data, Ref[Record] | None)
# The Ref and its DocType made in the same call.
Node(parent=Ref(define("sample.node", 1, Node).doctype, SEVEN))
record_from(Item, {"node": Ref(NODE, SEVEN)})

link = Link("sample.node", Ref[Node])
assert_type(link, Link[Node])
assert_type(link.target, str)
assert_type(link.to, type[object] | str)
assert_type(link.on_delete, OnDelete)
said = problems(link, good=(Ref(NODE, SEVEN),), wrong=(SEVEN,), not_made_again=(Ref,))
assert_type(said, tuple[str, ...])
pointer: Pointer = link
member = schema_of(Item).members[0]
assert_type(link_of(member), Pointer | None)
assert_type(may_be_null(member), bool)
