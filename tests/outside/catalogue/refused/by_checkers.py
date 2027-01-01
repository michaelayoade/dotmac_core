"""Lines that a paper says both type checkers refuse. check.py holds them to it."""

from enum import Enum
from uuid import UUID

from dotmac_core.description import Description
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.registry import Registry
from dotmac_core.snapshot import Ref

from outside_catalogue import lending, stock
from outside_catalogue.assembly import HERE


class Other(Enum):
    OUT = "out"


one = Ref(stock.BOOK, UUID(int=1))
book = stock.Book(title="A", pages=1)
start = lending.LoanState.REQUESTED

Description(stock.Book)  # refused: K06c
one.expect(stock.SHELF)  # refused: K06b
one.at(stock.BOOK, 1, stock.Shelf(label="A"))  # refused: K06b
Ref(stock.BOOK, "1")  # refused: K06b
stock.Copy(book=Ref(stock.SHELF, UUID(int=2)), position=1)  # refused: K07a
Link("stock.book", stock.Book)  # refused: K07a
Link("stock.book", Ref[stock.Book], on_delete="cascade")  # refused: K07a
Registry((stock.BOOK,))  # refused: K08a
HERE[int]  # refused: K08a
save: Registry = HERE[stock.Book].doctype  # refused: any
answer = HERE.find("stock.book")
answer.value  # refused: K08a
Lifecycle(lending.LOAN, lending.Loan.state, start=Other.OUT, moves=())  # refused: K15a
Lifecycle(lending.LOAN, lending.Loan.state, start=start, moves=(Move("x", start, Other.OUT),))  # refused: K15a
