"""What is refused when it runs, each with the corrected declaration accepted.

Of a refusal only its type and `setting` are looked at. Those with a star in the
definition are refused by `check_structures` alone too. After each one that a graph
refuses, an earlier graph is as it was.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import final, override
from uuid import UUID

from common import STRUCTURES, composed, expect, refused, refuses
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
from dotmac_core.structure import Owned, Reverse, Structure, check_structures
from outside_catalogue import base, lending, stock
from outside_catalogue.assembly import BASE, HERE
from outside_catalogue.base import restore
from outside_catalogue.lending import LOAN, Loan, LoanState
from outside_catalogue.lending import claims as lending_claims
from outside_catalogue.stock import claims as stock_claims

SHELF_ITEMS = "base.shelf.stock.items"
ABSENT = frozenset({"restore"})
# Everything but the feature that is left out.
WITHOUT = (BASE, stock.OWNER, lending.OWNER)


def refuse_both(
    setting: str,
    registry: Registry,
    wrong: tuple[Structure, ...],
    corrected: tuple[Structure, ...],
) -> None:
    """Refused by `Graph`, and a second time by `check_structures` alone."""
    refuses(setting, lambda: Graph(registry, wrong), lambda: Graph(registry, corrected))
    refuses(
        setting, lambda: check_structures(wrong), lambda: check_structures(corrected)
    )


class TwoPlaces(Record):
    """An item with two required links: it can be owned by one of them, not by both."""

    book: Declared[Ref[base.Book]] = field(Link("base.book", Ref[base.Book]))
    shelf: Declared[Ref[base.Shelf]] = field(Link("base.shelf", Ref[base.Shelf]))
    position: Declared[int] = field(IntegerField(minimum=1))


def refuse_two_owners() -> None:
    item = define("stock.item", 1, TwoPlaces).doctype
    by_book = Owned(item, by=TwoPlaces.book, order=TwoPlaces.position)
    by_shelf = Owned(item, by=TwoPlaces.shelf, order=TwoPlaces.position)
    refuse_both("stock.item", composed(item), (by_book, by_shelf), (by_book,))
    refused("two-owners")


def refuse_owner_circle() -> None:
    item, box = stock_claims.BoxedItem, lending_claims.Box
    items = Owned(stock_claims.ITEM, by=item.box, order=item.position)
    boxes = Owned(lending_claims.BOX, by=box.item, order=box.number)
    registry = composed(stock_claims.ITEM, lending_claims.BOX)
    setting = "lending.box, stock.item"
    refuse_both(setting, registry, (items, boxes), (items,))
    refuse_both(setting, registry, (boxes, items), (boxes,))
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


def refuse_unknown_target() -> None:
    refuses(
        "stock.item.shelf",
        lambda: Graph(composed(item_of(MisspeltKey))),
        lambda: Graph(composed(item_of(RightKey))),
    )
    # The module is there, and may be absent.
    refuses(
        "stock.item.shelf",
        lambda: Graph(composed(item_of(MisspeltFeature)), may_be_absent=ABSENT),
        lambda: Graph(composed(item_of(OptionalFeature)), may_be_absent=ABSENT),
    )
    refused("unknown-target")


def refuse_wrong_revision() -> None:
    later = define("stock.item", 2, stock.Item).doctype
    item = stock.Item
    stale = Owned(stock.ITEM, by=item.book, order=item.position)
    current = Owned(later, by=item.book, order=item.position)
    registry = composed(later)
    refuses(
        "stock.item",
        lambda: Graph(registry, (stale,)),
        lambda: Graph(registry, (current,)),
    )
    refused("wrong-revision")


def items_of_a_shelf(name: str = "items") -> Reverse:
    return Reverse(base.SHELF, name, stock.ITEM, by=stock.Item.shelf)


def refuse_dangling_way_back() -> None:
    back = items_of_a_shelf()
    no_source = Registry((BASE, restore.OWNER, lending.OWNER))
    refuses(
        SHELF_ITEMS,
        lambda: Graph(no_source, (back,)),
        lambda: Graph(HERE, (back,)),
    )
    refused("dangling-way-back")


def refuse_conflicting_moves() -> None:
    start, out = LoanState.REQUESTED, LoanState.OUT
    first = Move("pick", start, out)
    second = Move("pick", start, LoanState.CANCELLED)
    renamed = Move("cancel", start, LoanState.CANCELLED)
    refuses(
        "pick",
        lambda: Lifecycle(LOAN, Loan.state, start=start, moves=(first, second)),
        lambda: Lifecycle(LOAN, Loan.state, start=start, moves=(first, renamed)),
    )
    refused("conflicting-moves")


def refuse_required_left_out() -> None:
    required, optional = item_of(RequiredFeature), item_of(OptionalFeature)
    refuses(
        "stock.item.shelf",
        lambda: without_feature(required),
        lambda: without_feature(optional),
    )
    refused("required-left-out")


def refuse_twice_there() -> None:
    one = Owner("stock", (stock.ITEM,))
    refuses(
        "stock.item",
        lambda: Registry((Owner("stock", (stock.ITEM, stock.ITEM)),)),
        lambda: Registry((one,)),
    )
    again = define("shop.item", 1, stock.Item).doctype
    refuses(
        "Item",
        lambda: Registry((one, Owner("shop", (again,)))),
        lambda: Registry((one, Owner("shop"))),
    )
    refused("twice-there")


def refuse_default_left_out() -> None:
    wrong, right = item_of(DefaultFeature), item_of(NullFeature)
    refuses(
        "stock.item.shelf",
        lambda: without_feature(wrong),
        lambda: without_feature(right),
    )
    refused("default-left-out")


class Trolley(Record):
    shelf: Declared[Ref[base.Shelf]] = field(Link("base.shelf", Ref[base.Shelf]))


def refuse_same_way_back() -> None:
    trolley = define("stock.trolley", 1, Trolley).doctype
    items = items_of_a_shelf()
    same = Reverse(base.SHELF, "items", trolley, by=Trolley.shelf)
    other = Reverse(base.SHELF, "trolleys", trolley, by=Trolley.shelf)
    refuse_both(SHELF_ITEMS, composed(trolley), (items, same), (items, other))
    refused("same-way-back")


def refuse_two_ways_back() -> None:
    items, others = items_of_a_shelf(), items_of_a_shelf("others")
    refuse_both("stock.item.shelf", HERE, (items, others), (items,))
    refused("two-ways-back")


# What the first author adds to a shelf.
class CountedShelf(Record):
    items: Declared[int] = field(IntegerField(minimum=0), default=0)


class NotedShelf(Record):
    item_count: Declared[int] = field(IntegerField(minimum=0), default=0)


def shelf_with(added: type[Record]) -> Registry:
    schema = schema_of(base.Shelf).extended("stock", schema_of(added))
    return composed(define("base.shelf", 1, base.Shelf, schema=schema).doctype)


def refuse_way_back_is_field() -> None:
    back = items_of_a_shelf()
    refuses(
        SHELF_ITEMS,
        lambda: Graph(shelf_with(CountedShelf), (back,)),
        lambda: Graph(shelf_with(NotedShelf), (back,)),
    )
    refused("way-back-is-field")


# WAITING for the repair of D-117, which the trial wheel doesn't have: not called below,
# and not counted. A kind from outside whose value is a reference, without being a link.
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


class OpenReference(Record):
    near: Declared[Ref[Record] | None] = field(
        Nullable(Link("base.shelf", Ref[Record])), default=None
    )


def refuse_hidden_reference() -> None:
    right = composed(item_of(OpenReference))
    for record in (HiddenReference, HiddenOptional):
        wrong = composed(item_of(record))
        refuses("stock.item.near", lambda: Graph(wrong), lambda: Graph(right))
    refused("hidden-reference")


def unchanged(graph: Graph, refuse: Callable[[], None]) -> None:
    """An earlier graph stays as it was."""
    before = (graph.links, graph.inactive, graph.registry)
    refuse()
    expect((graph.links, graph.inactive, graph.registry), before)
    expect(Graph(HERE, STRUCTURES), graph)


def show_refusals(graph: Graph) -> None:
    unchanged(graph, refuse_two_owners)
    unchanged(graph, refuse_owner_circle)
    unchanged(graph, refuse_unknown_target)
    unchanged(graph, refuse_wrong_revision)
    unchanged(graph, refuse_dangling_way_back)
    refuse_conflicting_moves()
    unchanged(graph, refuse_required_left_out)
    refuse_twice_there()
    unchanged(graph, refuse_default_left_out)
    unchanged(graph, refuse_same_way_back)
    unchanged(graph, refuse_two_ways_back)
    unchanged(graph, refuse_way_back_is_field)
    # unchanged(graph, refuse_hidden_reference)  # waits for D-117
