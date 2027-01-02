"""Structures, as both type checkers see them."""

from typing import assert_type

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, DocType, define
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import (
    Owned,
    Reverse,
    Structure,
    Tree,
    check_structures,
)


class Node(Record):
    """A node stands under a node."""

    parent: Declared[Ref["Node"] | None] = field(
        Nullable(Link("sample.node", Ref["Node"])), default=None
    )


class Item(Record):
    """An item belongs to a node."""

    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))
    maybe: Declared[Ref[Node] | None] = field(Nullable(Link("sample.node", Ref[Node])))
    wide: Declared[Ref[Record]] = field(Link("sample.node", Ref[Record]))
    wide_up: Declared[Ref[Record] | None] = field(
        Nullable(Link("sample.node", Ref[Record]))
    )
    position: Declared[int] = field(IntegerField())


NODE = define("sample.node", 1, Node).doctype
ITEM = define("sample.item", 1, Item).doctype

OWNED = Owned(ITEM, by=Item.node, order=Item.position)
TREE = Tree(NODE, by=Node.parent)
ITEMS = Reverse(NODE, "items", ITEM, by=Item.node)
check_structures((OWNED, TREE, ITEMS))

assert_type(OWNED, Owned)
assert_type(OWNED.doctype, AnyDocType)
assert_type(OWNED.by, str)
assert_type(OWNED.order, str)
assert_type(OWNED.owner, str)
assert_type(TREE, Tree)
assert_type(TREE.doctype, AnyDocType)
assert_type(TREE.by, str)
assert_type(ITEMS, Reverse)
assert_type(ITEMS.doctype, AnyDocType)
assert_type(ITEMS.name, str)
assert_type(ITEMS.key, str)
assert_type(ITEMS.source, AnyDocType)
assert_type(ITEMS.by, str)

Owned(ITEM, by=Item.wide, order=Item.position)
Reverse(NODE, "maybes", ITEM, by=Item.maybe)
Reverse(NODE, "children", NODE, by=Node.parent)

# The DocTypes made in the call, and inside the tuple.
Owned(define("sample.item", 1, Item).doctype, by=Item.node, order=Item.position)
Tree(define("sample.node", 1, Node).doctype, by=Node.parent)
Reverse(
    define("sample.node", 1, Node).doctype,
    "items",
    define("sample.item", 1, Item).doctype,
    by=Item.node,
)
check_structures(
    (
        Owned(
            define("sample.item", 1, Item).doctype,
            by=Item.node,
            order=Item.position,
        ),
        Tree(define("sample.node", 1, Node).doctype, by=Node.parent),
        Reverse(
            define("sample.node", 1, Node).doctype,
            "items",
            define("sample.item", 1, Item).doctype,
            by=Item.maybe,
        ),
    )
)
one: Structure = OWNED
two: tuple[Structure, ...] = (TREE, ITEMS)
check_structures(())


def looked_up(kind: DocType[Record], source: DocType[Record]) -> None:
    """A link to any record is taken where the DocType says no more than that."""
    Tree(kind, by=Item.wide_up)
    Reverse(kind, "wide", source, by=Item.wide)
    Reverse(kind, "wide_up", source, by=Item.wide_up)
