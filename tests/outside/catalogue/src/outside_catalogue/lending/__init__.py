"""Second author: who has what. Knows the other's DocTypes by their key only."""

from enum import Enum
from typing import Final

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import Lifecycle, Move, NoLifecycle
from dotmac_core.link import Link
from dotmac_core.registry import Owner
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


class LoanState(Enum):
    REQUESTED = "requested"
    OUT = "out"
    RETURNED = "returned"
    CANCELLED = "cancelled"
    LOST = "lost"


class Member(Record):
    card: Declared[str] = field(TextField(max_length=12))


class Loan(Record):
    borrower: Declared[Ref[Member]] = field(Link("lending.member", Ref[Member]))
    # The class of a copy is another author's, so only the key is said.
    copy: Declared[Ref[Record]] = field(Link("stock.copy", Ref[Record]))
    state: Declared[LoanState] = field(
        ChoiceField(choices=LoanState), default=LoanState.REQUESTED
    )


class LoanNote(Record):
    """A row that belongs to a loan and stands there in an order."""

    loan: Declared[Ref[Loan]] = field(Link("lending.loan", Ref[Loan]))
    number: Declared[int] = field(IntegerField(minimum=1))
    text: Declared[str] = field(TextField(max_length=200))


class LoanRules(Record):
    """What lending adds to somebody else's DocType. The application adds it."""

    reference_only: Declared[bool] = field(BooleanField(), default=False)


MEMBER: Final = define("lending.member", 1, Member).doctype
LOAN: Final = define("lending.loan", 1, Loan).doctype
NOTE: Final = define("lending.note", 1, LoanNote).doctype

OWNER: Final = Owner("lending", (MEMBER, LOAN, NOTE))

LOAN_LIFE: Final = Lifecycle(
    LOAN,
    Loan.state,
    start=LoanState.REQUESTED,
    moves=(
        Move("hand_over", LoanState.REQUESTED, LoanState.OUT, needs=("card_valid",)),
        Move("cancel", LoanState.REQUESTED, LoanState.CANCELLED),
        Move("renew", LoanState.OUT, LoanState.OUT),
        Move("take_back", LoanState.OUT, LoanState.RETURNED),
        Move(
            "lose", LoanState.OUT, LoanState.LOST, needs=("member_told", "fee_entered")
        ),
    ),
)

LIVES: Final = (LOAN_LIFE, NoLifecycle(MEMBER), NoLifecycle(NOTE))
