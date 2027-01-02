from dataclasses import replace

from dotmac_core.boolean_field import BooleanField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree, check_structures
from dotmac_core.text_field import TextField


class Node(Record):
    main: Declared[Ref["Node"]] = field(Link("sample.node", Ref["Node"]))
    parent: Declared[Ref["Node"] | None] = field(Nullable(Link("sample.node", Ref["Node"])))
    place: Declared[int] = field(IntegerField())
    wide_up: Declared[Ref[Record] | None] = field(Nullable(Link("sample.node", Ref[Record])))


class Item(Record):
    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))
    maybe: Declared[Ref[Node] | None] = field(Nullable(Link("sample.node", Ref[Node])))
    position: Declared[int] = field(IntegerField())
    perhaps: Declared[int | None] = field(Nullable(IntegerField()))
    flag: Declared[bool] = field(BooleanField())
    label: Declared[str] = field(TextField(max_length=9))
    wide: Declared[Ref[Record]] = field(Link("sample.node", Ref[Record]))
    wide_up: Declared[Ref[Record] | None] = field(Nullable(Link("sample.node", Ref[Record])))


class Tag(Record):
    node: Declared[Ref[Node] | None] = field(Nullable(Link("sample.node", Ref[Node])))


NODE = define("sample.node", 1, Node).doctype
ITEM = define("sample.item", 1, Item).doctype
TAG = define("sample.tag", 1, Tag).doctype
OWNED = Owned(ITEM, by=Item.node, order=Item.position)
TREE = Tree(NODE, by=Node.parent)
ITEMS = Reverse(NODE, "items", ITEM, by=Item.node)

Owned(ITEM, by=Item.maybe, order=Item.position)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.position, order=Item.position)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.label, order=Item.position)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.node, order=Item.perhaps)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.node, order=Item.flag)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.node, order=Item.node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.node, order=Item.label)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(Item, by=Item.node, order=Item.position)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(ITEM, by=Item.node)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Tree(NODE, by=Node.main)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Tree(NODE, by=Node.place)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Tree(TAG, by=Tag.node)  # expect-mypy: misc expect-pyright: reportArgumentType
Tree(define("sample.tag", 1, Tag).doctype, by=Tag.node)  # expect-mypy: misc expect-pyright: reportArgumentType
one: Structure = Tree(TAG, by=Tag.node)  # expect-mypy: misc expect-pyright: reportArgumentType
check_structures((Tree(TAG, by=Tag.node),))  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(TAG, "items", ITEM, by=Item.node)  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(TAG, "items", ITEM, by=Item.maybe)  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(define("sample.tag", 1, Tag).doctype, "items", ITEM, by=Item.node)  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(define("sample.tag", 1, Tag).doctype, "items", ITEM, by=Item.maybe)  # expect-mypy: misc expect-pyright: reportArgumentType
two: Structure = Reverse(TAG, "items", ITEM, by=Item.node)  # expect-mypy: misc expect-pyright: reportArgumentType
three: Structure = Reverse(TAG, "items", ITEM, by=Item.maybe)  # expect-mypy: misc expect-pyright: reportArgumentType
check_structures((Reverse(TAG, "items", ITEM, by=Item.node),))  # expect-mypy: misc expect-pyright: reportArgumentType
check_structures((Reverse(TAG, "items", ITEM, by=Item.maybe),))  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(NODE, "items", ITEM, by=Item.position)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Reverse(NODE, "items", ITEM, by=Item.label)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Reverse(NODE, 7, ITEM, by=Item.node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
check_structures([OWNED])  # expect-mypy: arg-type expect-pyright: reportArgumentType
check_structures(OWNED)  # expect-mypy: arg-type expect-pyright: reportArgumentType
check_structures((ITEM,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
OWNED.by = "maybe"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
OWNED.owner = "sample.tag"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
ITEMS.name = "rows"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
ITEMS.key = "rows"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
Tree(NODE, by=Node.wide_up)  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(NODE, "wide", ITEM, by=Item.wide)  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(NODE, "wide", ITEM, by=Item.wide_up)  # expect-mypy: misc expect-pyright: reportArgumentType
replace(OWNED, by=Item.node, order=Item.position)  # expect-mypy: arg-type
replace(TREE, by=Node.parent)  # expect-mypy: arg-type
replace(ITEMS, by=Item.node)  # expect-mypy: arg-type
