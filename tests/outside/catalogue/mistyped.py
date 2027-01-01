"""Lines that a paper says both type checkers refuse, marked. check.py holds them to it."""

from enum import Enum
from uuid import UUID

from dotmac_core.description import Description
from dotmac_core.graph import Graph
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.registry import Registry
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree, check_structures
from outside_catalogue import lending, library, stock
from outside_catalogue.assembly import HERE


class Other(Enum):
    OUT = "out"


one = Ref(library.BOOK, UUID(int=1))
shelf = Ref(library.PLACE, UUID(int=2))
start = lending.LoanState.REQUESTED

Description(library.Book)  # refused: K06c
one.expect(library.PLACE)  # refused: K06b
one.at(library.BOOK, 1, library.Place(label="A"))  # refused: K06b
Ref(library.BOOK, "1")  # refused: K06b
stock.Copy(book=shelf, position=1)  # refused: K07a
Link("library.book", library.Book)  # refused: K07a
Link("library.book", Ref[library.Book], on_delete="cascade")  # refused: K07a
Registry((stock.COPY,))  # refused: K08a
HERE[int]  # refused: K08a
saved: Registry = HERE[stock.Copy].doctype  # refused: K08a
answer = HERE.find("stock.copy")
answer.value  # refused: K08a
Lifecycle(lending.LOAN, lending.Loan.state, start=Other.OUT, moves=())  # refused: K15a
other = Move("x", start, Other.OUT)
Lifecycle(lending.LOAN, lending.Loan.state, start=start, moves=(other,))  # refused: K15a

copy = stock.Copy
graph = Graph(HERE)

Owned(stock.COPY, by=copy.place, order=copy.position)  # refused: K07b
Owned(stock.COPY, by=copy.book)  # refused: K07b
Tree(stock.COPY, by=copy.book)  # refused: K07b
Reverse(library.PLACE, "copies", stock.COPY, by=copy.book)  # refused: K07b
check_structures([])  # refused: K07b
Graph(())  # refused: K08b
Graph(HERE, may_be_absent={"restore"})  # refused: K08b
graph.pointing_to("library.book")  # refused: K08b
graph.structures  # refused: K08b
