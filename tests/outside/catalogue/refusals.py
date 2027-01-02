"""What is refused when it runs, each with the corrected declaration accepted.

Of a refusal its type, its `setting` and who it names are looked at, never the wording.
Those with a star in the definition are refused by `check_structures` alone too. Right
after each refusal an earlier graph holds what it held before it.
"""

from dataclasses import dataclass
from typing import final, override
from uuid import UUID

from common import composed, expect, refused, refuses
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.fields import Accepted, FieldType, Rejected
from dotmac_core.graph import Graph
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link, LinkFault
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree, check_structures
from outside_catalogue import base, lending, stock
from outside_catalogue.assembly import BASE, FULL_BOOK, HERE
from outside_catalogue.base import restore
from outside_catalogue.lending import LOAN, Loan, LoanState
from outside_catalogue.lending import claims as lending_claims
from outside_catalogue.stock import claims as stock_claims

SHELF_ITEMS = "base.shelf.stock.items"
ABSENT = frozenset({"restore"})
# Everything but the feature that is left out.
WITHOUT = (BASE, stock.OWNER, lending.OWNER)


def refuse_both(
    earlier: Graph,
    setting: str,
    registry: Registry,
    wrong: tuple[Structure, ...],
    corrected: tuple[Structure, ...],
    names: tuple[str, ...] = (),
) -> None:
    """Refused by `Graph`, and a second time by `check_structures` alone."""
    refuses(
        earlier,
        setting,
        lambda: Graph(registry, wrong),
        lambda: Graph(registry, corrected),
        names,
    )
    refuses(
        earlier,
        setting,
        lambda: check_structures(wrong),
        lambda: check_structures(corrected),
        names,
    )


class TwoLinks(Record):
    """An item with two required links: it can be owned by one of them, not by both."""

    shelf: Declared[Ref[base.Shelf]] = field(Link("base.shelf", Ref[base.Shelf]))
    box: Declared[Ref[Record]] = field(Link("lending.box", Ref[Record]))
    position: Declared[int] = field(IntegerField(minimum=1))


def refuse_two_owners(earlier: Graph) -> None:
    item = define("stock.item", 1, TwoLinks).doctype
    by_shelf = Owned(item, by=TwoLinks.shelf, order=TwoLinks.position)
    by_box = Owned(item, by=TwoLinks.box, order=TwoLinks.position)
    refuse_both(
        earlier,
        "stock.item",
        composed(item, lending_claims.BOX),
        (by_shelf, by_box),
        (by_box,),
        ("stock.item.shelf", "stock.item.box"),
    )
    refused("two-owners")


def refuse_owner_circle(earlier: Graph) -> None:
    item, box = stock_claims.BoxedItem, lending_claims.Box
    items = Owned(stock_claims.ITEM, by=item.box, order=item.position)
    boxes = Owned(lending_claims.BOX, by=box.item, order=box.number)
    registry = composed(stock_claims.ITEM, lending_claims.BOX)
    setting = "lending.box, stock.item"
    both = ("lending.box", "stock.item")
    refuse_both(earlier, setting, registry, (items, boxes), (items,), both)
    refuse_both(earlier, setting, registry, (boxes, items), (boxes,), both)
    refused("owner-circle")


# `stock.item.shelf`, declared wrongly in several ways and put right.
class MisspeltKey(Record):
    shelf: Declared[Ref[Record]] = field(Link("base.shef", Ref[Record]))


class RightKey(Record):
    shelf: Declared[Ref[Record]] = field(Link("base.shelf", Ref[Record]))


class MisspeltFeature(Record):
    shelf: Declared[Ref[Record] | None] = field(
        Nullable(Link("restore.workshp", Ref[Record])), default=None
    )


class OptionalFeature(Record):
    shelf: Declared[Ref[Record] | None] = field(
        Nullable(Link("restore.workshop", Ref[Record])), default=None
    )


class RequiredFeature(Record):
    shelf: Declared[Ref[Record]] = field(Link("restore.workshop", Ref[Record]))


class DefaultFeature(Record):
    shelf: Declared[Ref[restore.Workshop] | None] = field(
        Nullable(Link("restore.workshop", Ref[restore.Workshop])),
        default=Ref(restore.WORKSHOP, UUID(int=1)),
    )


class NullFeature(Record):
    shelf: Declared[Ref[restore.Workshop] | None] = field(
        Nullable(Link("restore.workshop", Ref[restore.Workshop])), default=None
    )


def without_feature(item: AnyDocType) -> Graph:
    registry = Registry((BASE, Owner("stock", (item,)), lending.OWNER))
    return Graph(registry, may_be_absent=ABSENT)


def item_of(record: type[Record]) -> AnyDocType:
    return define("stock.item", 1, record).doctype


def refuse_unknown_target(earlier: Graph) -> None:
    refuses(
        earlier,
        "stock.item.shelf",
        lambda: Graph(composed(item_of(MisspeltKey))),
        lambda: Graph(composed(item_of(RightKey))),
    )
    # The module is there, and may be absent.
    refuses(
        earlier,
        "stock.item.shelf",
        lambda: Graph(composed(item_of(MisspeltFeature)), may_be_absent=ABSENT),
        lambda: Graph(composed(item_of(OptionalFeature)), may_be_absent=ABSENT),
    )
    refused("unknown-target")


def refuse_wrong_revision(earlier: Graph) -> None:
    later = define("stock.item", 2, stock.Item).doctype
    registry = composed(later)
    item = stock.Item
    # What says the old revision is named: a way back by its name,
    stale_back = items_of_a_shelf()
    back = Reverse(base.SHELF, "items", later, by=item.shelf)
    refuses(
        earlier,
        "stock.item",
        lambda: Graph(registry, (stale_back,)),
        lambda: Graph(registry, (back,)),
        (SHELF_ITEMS,),
    )
    # and an owned row by its link.
    stale_rows = Owned(stock.ITEM, by=item.book, order=item.position)
    rows = Owned(later, by=item.book, order=item.position)
    refuses(
        earlier,
        "stock.item",
        lambda: Graph(registry, (stale_rows,)),
        lambda: Graph(registry, (rows,)),
        ("stock.item.book",),
    )
    refused("wrong-revision")


# A type that the application never registers.
class Crate(Record):
    book: Declared[Ref[base.Book]] = field(Link("base.book", Ref[base.Book]))
    inside: Declared[Ref["Crate"] | None] = field(
        Nullable(Link("stock.crate", Ref["Crate"])), default=None
    )
    position: Declared[int] = field(IntegerField(minimum=1))


def refuse_not_there(earlier: Graph) -> None:
    crate = define("stock.crate", 1, Crate).doctype
    rows = Owned(crate, by=Crate.book, order=Crate.position)
    tree = Tree(crate, by=Crate.inside)
    for about in (rows, tree):
        refuses(
            earlier,
            "stock.crate",
            lambda: Graph(HERE, (about,)),
            lambda: Graph(composed(crate), (about,)),
            ("stock.crate",),
        )
    refused("not-there")


# Another class than the registered one, under the same key and revision.
class OtherItem(Record):
    book: Declared[Ref[base.Book]] = field(Link("base.book", Ref[base.Book]))
    shelf: Declared[Ref[base.Shelf] | None] = field(
        Nullable(Link("base.shelf", Ref[base.Shelf])), default=None
    )
    mended_by: Declared[Ref[restore.Workshop] | None] = field(
        Nullable(Link("restore.workshop", Ref[restore.Workshop])), default=None
    )
    position: Declared[int] = field(IntegerField(minimum=1))


def refuse_other_class(earlier: Graph) -> None:
    other = define("stock.item", 1, OtherItem).doctype
    # The fields are those of the registered class: only the class differs.
    expect(other.schema.members, stock.ITEM.schema.members)
    expect(id(other.record) == id(stock.ITEM.record), False)
    # A way back is named by its name,
    other_back = Reverse(base.SHELF, "items", other, by=OtherItem.shelf)
    refuses(
        earlier,
        "stock.item",
        lambda: Graph(HERE, (other_back,)),
        lambda: Graph(HERE, (items_of_a_shelf(),)),
        ("stock.item", SHELF_ITEMS),
    )
    # and an owned row by its link.
    other_rows = Owned(other, by=OtherItem.book, order=OtherItem.position)
    rows = Owned(stock.ITEM, by=stock.Item.book, order=stock.Item.position)
    refuses(
        earlier,
        "stock.item",
        lambda: Graph(HERE, (other_rows,)),
        lambda: Graph(HERE, (rows,)),
        ("stock.item", "stock.item.book"),
    )
    refused("other-class")


def items_of_a_shelf(name: str = "items") -> Reverse:
    return Reverse(base.SHELF, name, stock.ITEM, by=stock.Item.shelf)


def refuse_dangling_way_back(earlier: Graph) -> None:
    back = items_of_a_shelf()
    no_source = Registry((BASE, restore.OWNER, lending.OWNER))
    refuses(
        earlier,
        SHELF_ITEMS,
        lambda: Graph(no_source, (back,)),
        lambda: Graph(HERE, (back,)),
    )
    # Without the target, the link that points to it is refused first.
    items = Owner("stock", (stock.ITEM,))
    books = Owner("base", (FULL_BOOK,))
    shelves = Owner("base", (FULL_BOOK, base.SHELF))
    refuses(
        earlier,
        "stock.item.shelf",
        lambda: Graph(Registry((books, items, restore.OWNER)), (back,)),
        lambda: Graph(Registry((shelves, items, restore.OWNER)), (back,)),
    )
    refused("dangling-way-back")


def refuse_conflicting_moves(earlier: Graph) -> None:
    """The DocType, the state left, and where the first two such moves lead (D-124)."""
    start, out = LoanState.REQUESTED, LoanState.OUT
    gone, lost = LoanState.CANCELLED, LoanState.LOST
    back, missing = LoanState.RETURNED, lost
    # The state left and those led to; then those named in this order, and unnamed.
    for left, ends, ordered, unnamed in (
        (start, (out, gone), ("OUT", "CANCELLED"), ()),
        (start, (gone, out), ("CANCELLED", "OUT"), ()),
        (start, (out, out), ("OUT",), ()),
        (start, (out, gone, lost), ("OUT", "CANCELLED"), ("LOST",)),
        (out, (back, missing), ("RETURNED", "LOST"), ()),
        (start, (out, out, gone), ("OUT",), ("CANCELLED",)),
    ):
        wrong = tuple(Move("pick", left, end) for end in ends)
        right = (wrong[0],) + tuple(
            Move(f"other_{number}", left, end) for number, end in enumerate(ends[1:], 1)
        )
        refuses(
            earlier,
            "pick",
            lambda: Lifecycle(LOAN, Loan.state, start=start, moves=wrong),
            lambda: Lifecycle(LOAN, Loan.state, start=start, moves=right),
            ("lending.loan", left.name),
            ordered,
            unnamed,
        )
    refused("conflicting-moves")


def refuse_required_left_out(earlier: Graph) -> None:
    required, optional = item_of(RequiredFeature), item_of(OptionalFeature)
    refuses(
        earlier,
        "stock.item.shelf",
        lambda: without_feature(required),
        lambda: without_feature(optional),
    )
    refused("required-left-out")


def refuse_twice_there(earlier: Graph) -> None:
    one = Owner("stock", (stock.ITEM,))
    refuses(
        earlier,
        "stock.item",
        lambda: Registry((Owner("stock", (stock.ITEM, stock.ITEM)),)),
        lambda: Registry((one,)),
    )
    again = define("shop.item", 1, stock.Item).doctype
    refuses(
        earlier,
        "Item",
        lambda: Registry((one, Owner("shop", (again,)))),
        lambda: Registry((one, Owner("shop"))),
    )
    refused("twice-there")


def refuse_default_left_out(earlier: Graph) -> None:
    wrong, right = item_of(DefaultFeature), item_of(NullFeature)
    refuses(
        earlier,
        "stock.item.shelf",
        lambda: without_feature(wrong),
        lambda: without_feature(right),
    )
    refused("default-left-out")


class Trolley(Record):
    shelf: Declared[Ref[base.Shelf]] = field(Link("base.shelf", Ref[base.Shelf]))


class Transfer(Record):
    """Two links of one type to a shelf."""

    source: Declared[Ref[base.Shelf]] = field(Link("base.shelf", Ref[base.Shelf]))
    goal: Declared[Ref[base.Shelf]] = field(Link("base.shelf", Ref[base.Shelf]))


def refuse_same_way_back(earlier: Graph) -> None:
    # Two links of two types.
    trolley = define("stock.trolley", 1, Trolley).doctype
    items = items_of_a_shelf()
    same = Reverse(base.SHELF, "items", trolley, by=Trolley.shelf)
    other = Reverse(base.SHELF, "trolleys", trolley, by=Trolley.shelf)
    registry = composed(trolley)
    refuse_both(earlier, SHELF_ITEMS, registry, (items, same), (items, other))
    # Two links of one type.
    transfer = define("stock.transfer", 1, Transfer).doctype
    leaving = Reverse(base.SHELF, "items", transfer, by=Transfer.source)
    coming = Reverse(base.SHELF, "items", transfer, by=Transfer.goal)
    renamed = Reverse(base.SHELF, "arrivals", transfer, by=Transfer.goal)
    registry = composed(transfer)
    refuse_both(earlier, SHELF_ITEMS, registry, (leaving, coming), (leaving, renamed))
    refused("same-way-back")


def refuse_two_ways_back(earlier: Graph) -> None:
    items, others = items_of_a_shelf(), items_of_a_shelf("others")
    refuse_both(earlier, "stock.item.shelf", HERE, (items, others), (items,))
    refused("two-ways-back")


# What the first author adds to a shelf.
class CountedShelf(Record):
    items: Declared[int] = field(IntegerField(minimum=0), default=0)


class NotedShelf(Record):
    item_count: Declared[int] = field(IntegerField(minimum=0), default=0)


def shelf_with(added: type[Record]) -> Registry:
    schema = schema_of(base.Shelf).extended("stock", schema_of(added))
    return composed(define("base.shelf", 1, base.Shelf, schema=schema).doctype)


def refuse_way_back_is_field(earlier: Graph) -> None:
    back = items_of_a_shelf()
    refuses(
        earlier,
        SHELF_ITEMS,
        lambda: Graph(shelf_with(CountedShelf), (back,)),
        lambda: Graph(shelf_with(NotedShelf), (back,)),
    )
    refused("way-back-is-field")


# A kind from outside whose value is a reference, without being a link.
@final
@dataclass(frozen=True, slots=True, kw_only=True)
class NearField(FieldType[Ref[Record], LinkFault]):
    @property
    @override
    def value_type(self) -> type[Ref[Record]]:
        return Ref

    @override
    def validate(self, value: object) -> Accepted[Ref[Record]] | Rejected[LinkFault]:
        return Link("base.shelf", Ref[Record]).validate(value)


class HiddenReference(Record):
    near: Declared[Ref[Record]] = field(NearField())


class HiddenOptional(Record):
    near: Declared[Ref[Record] | None] = field(Nullable(NearField()), default=None)


class LinkedReference(Record):
    near: Declared[Ref[Record]] = field(Link("base.shelf", Ref[Record]))


def check_linked_reference() -> None:
    """The control of `hidden-reference`: the same field as a required link is accepted."""
    graph = Graph(composed(item_of(LinkedReference)))
    expect(
        [(one.by, one.end.key) for one in graph.links if one.start.key == "stock.item"],
        [("near", "base.shelf")],
    )


def refuse_hidden_reference(earlier: Graph) -> None:
    check_linked_reference()
    right = composed(item_of(LinkedReference))
    for record in (HiddenReference, HiddenOptional):
        wrong = composed(item_of(record))
        refuses(
            earlier,
            "stock.item.near",
            lambda: Graph(wrong),
            lambda: Graph(right),
        )
    refused("hidden-reference")


def show_refusals(graph: Graph) -> None:
    refuse_two_owners(graph)
    refuse_owner_circle(graph)
    refuse_unknown_target(graph)
    refuse_wrong_revision(graph)
    refuse_not_there(graph)
    refuse_other_class(graph)
    refuse_dangling_way_back(graph)
    refuse_conflicting_moves(graph)
    refuse_required_left_out(graph)
    refuse_twice_there(graph)
    refuse_default_left_out(graph)
    refuse_same_way_back(graph)
    refuse_two_ways_back(graph)
    refuse_way_back_is_field(graph)
    refuse_hidden_reference(graph)
