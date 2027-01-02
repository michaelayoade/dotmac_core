"""A graph, as both type checkers see it."""

from typing import assert_type

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.graph import Bond, Connection, Graph, Inactive, check_waits, link_at
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link, Pointer
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree


class Node(Record):
    """A node stands under a node."""

    parent: Declared[Ref["Node"] | None] = field(
        Nullable(Link("sample.node", Ref["Node"])), default=None
    )


class Item(Record):
    """An item belongs to a node."""

    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))
    position: Declared[int] = field(IntegerField())


NODE = define("sample.node", 1, Node).doctype
ITEM = define("sample.item", 1, Item).doctype
HERE = Registry((Owner("sample", (NODE, ITEM)),))

GRAPH = Graph(
    HERE,
    structures=(
        Owned(ITEM, by=Item.node, order=Item.position),
        Tree(NODE, by=Node.parent),
        Reverse(NODE, "items", ITEM, by=Item.node),
    ),
    may_be_absent=frozenset({"measure"}),
)

assert_type(GRAPH, Graph)
assert_type(GRAPH.registry, Registry)
assert_type(GRAPH.links, tuple[Connection, ...])
assert_type(GRAPH.inactive, tuple[Inactive, ...])
assert_type(GRAPH.pointing_to(NODE), tuple[Connection, ...])

for one in GRAPH.links:
    assert_type(one.start, AnyDocType)
    assert_type(one.end, AnyDocType)
    assert_type(one.by, str)
    assert_type(one.bond, Bond)
    assert_type(one.order, str)
    assert_type(one.reverse, str)

for gone in GRAPH.inactive:
    assert_type(gone.start, AnyDocType)
    assert_type(gone.by, str)
    assert_type(gone.target, str)
    assert_type(gone.reverse, str)

assert_type(
    check_waits("sample.item.node", schema_of(Item).members[0], "measure.point"), None
)
assert_type(link_at("sample.item.node", schema_of(Item).members[0]), Pointer | None)
Graph(HERE)
Graph(Registry(()), (), frozenset())
