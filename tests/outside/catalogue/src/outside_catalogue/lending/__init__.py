"""Second author: who has which book. Knows the base, knows nothing of stock."""

from enum import Enum
from typing import Final

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.registry import Owner
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref

from outside_catalogue.library import Book


class LoanState(Enum):
    REQUESTED = "requested"
    OUT = "out"
    RETURNED = "returned"
    CANCELLED = "cancelled"
    LOST = "lost"


class Loan(Record):
    book: Declared[Ref[Book]] = field(Link("library.book", Ref[Book]))
    state: Declared[LoanState] = field(
        ChoiceField(choices=LoanState), default=LoanState.REQUESTED
    )


class Slip(Record):
    """A row with two required links: it can be owned by one of them, not by both."""

    book: Declared[Ref[Book]] = field(Link("library.book", Ref[Book]))
    loan: Declared[Ref[Loan]] = field(Link("lending.loan", Ref[Loan]))
    number: Declared[int] = field(IntegerField(minimum=1))


class BookRules(Record):
    """What lending adds to a book of the base. The application adds it."""

    reference_only: Declared[bool] = field(BooleanField(), default=False)


LOAN: Final = define("lending.loan", 1, Loan).doctype
SLIP: Final = define("lending.slip", 1, Slip).doctype
OWNER: Final = Owner("lending", (LOAN,))

MOVES: Final = (
    Move("hand_over", LoanState.REQUESTED, LoanState.OUT, needs=("card_valid",)),
    Move("cancel", LoanState.REQUESTED, LoanState.CANCELLED),
    Move("renew", LoanState.OUT, LoanState.OUT),
    Move("take_back", LoanState.OUT, LoanState.RETURNED),
    Move("lose", LoanState.OUT, LoanState.LOST, needs=("member_told", "fee_entered")),
)
LOAN_LIFE: Final = Lifecycle(LOAN, Loan.state, start=LoanState.REQUESTED, moves=MOVES)
LIVES: Final = (LOAN_LIFE,)
