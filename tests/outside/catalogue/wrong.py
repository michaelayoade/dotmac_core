"""Never run, only type-checked: each marked line must be refused, and no other may be."""

from enum import Enum
from uuid import UUID

from dotmac_core.description import Description
from dotmac_core.graph import Graph
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.registry import Registry
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree, check_structures
from outside_catalogue import base, lending, stock
from outside_catalogue.assembly import HERE


class Other(Enum):
    OUT = "out"


book = Ref(base.BOOK, UUID(int=1))
shelf = Ref(base.SHELF, UUID(int=2))
start = lending.LoanState.REQUESTED
item = stock.Item
graph = Graph(HERE)
answer = HERE.find("stock.item")

Description(base.Book)  # expect-mypy: arg-type expect-pyright: reportArgumentType
book.expect(base.SHELF)  # expect-mypy: arg-type expect-pyright: reportArgumentType
book.at(base.BOOK, 1, base.Shelf(label="A"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Ref(base.BOOK, "1")  # expect-mypy: arg-type expect-pyright: reportArgumentType
stock.Item(book=shelf, position=1)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Link("base.book", base.Book)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Link("base.book", Ref[base.Book], on_delete="cascade")  # expect-mypy: arg-type expect-pyright: reportArgumentType
Registry((stock.ITEM,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
HERE[int]  # expect-mypy: type-var expect-pyright: reportArgumentType
saved: Registry = HERE[stock.Item].doctype  # expect-mypy: assignment expect-pyright: reportAssignmentType
Description(answer)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Lifecycle(lending.LOAN, lending.Loan.state, start=Other.OUT, moves=())  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(lending.LOAN, lending.Loan.state, start=start, moves=(Move("x", start, Other.OUT),))  # expect-mypy: misc expect-pyright: reportArgumentType

# K07b, its table "Must be refused by both".
Owned(stock.ITEM, by=item.shelf, order=item.position)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owned(stock.ITEM, by=item.book)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Tree(stock.ITEM, by=item.shelf)  # expect-mypy: misc expect-pyright: reportArgumentType
Reverse(base.SHELF, "items", stock.ITEM, by=item.book)  # expect-mypy: misc expect-pyright: reportArgumentType
check_structures([])  # expect-mypy: arg-type expect-pyright: reportArgumentType

# K08b, its table "Must be refused by both".
Graph()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Graph(())  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, may_be_absent={"restore"})  # expect-mypy: arg-type expect-pyright: reportArgumentType
graph.pointing_to("base.book")  # expect-mypy: arg-type expect-pyright: reportArgumentType
graph.structures = ()  # expect-mypy: attr-defined expect-pyright: reportAttributeAccessIssue
graph.links = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
