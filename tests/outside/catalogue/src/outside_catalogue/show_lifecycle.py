"""K15a: the allowed moves of a loan, and kinds that say they have none."""

from enum import Enum
from uuid import UUID

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.lifecycle import (
    Blocked,
    Lifecycle,
    Move,
    NoLifecycle,
    NotFromHere,
    UnknownMove,
    UnknownState,
)
from dotmac_core.nullable import Nullable
from dotmac_core.record import values_of
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref

from outside_catalogue import lending, stock
from outside_catalogue.assembly import HERE, LIVES
from outside_catalogue.expect import NotAsExpected, expect, refused, shown, wrongly
from outside_catalogue.lending import LOAN, LOAN_LIFE, Loan, LoanState


class Renewal(Record):
    """A state without a default: nothing says where a new one begins."""

    state: Declared[LoanState] = field(ChoiceField(choices=LoanState))


class Hold(Record):
    state: Declared[LoanState | None] = field(
        Nullable(ChoiceField(choices=LoanState)), default=LoanState.REQUESTED
    )


class Other(Enum):
    REQUESTED = "requested"
    OUT = "out"


def show_lifecycle() -> None:
    expect(
        [(life.doctype.key, type(life) is NoLifecycle) for life in LIVES],
        [
            ("stock.book", True),
            ("stock.shelf", True),
            ("stock.copy", True),
            ("lending.loan", False),
            ("lending.member", True),
            ("lending.note", True),
        ],
    )
    shown("one kind has a lifecycle, the others say that they have none")

    found = HERE.find("stock.copy")
    if not isinstance(found, Accepted):
        raise NotAsExpected("a DocType that is there was not found")
    copy = Ref(HERE[found.value.record].doctype, UUID(int=11))
    loan = Loan(borrower=Ref(lending.MEMBER, UUID(int=10)), copy=copy)
    state = {one.name: one for one in values_of(loan).items}["state"]
    expect((state.value, state.given), (LoanState.REQUESTED, False))
    card = frozenset({"card_valid"})
    now = LoanState.REQUESTED
    for code, met, after in (
        ("hand_over", card, LoanState.OUT),
        ("renew", frozenset[str](), LoanState.OUT),
        ("take_back", frozenset[str](), LoanState.RETURNED),
    ):
        answer = LOAN_LIFE.after(code, now, met)
        expect(answer, Accepted(after))
        if isinstance(answer, Accepted):
            now = answer.value
    expect(
        LOAN_LIFE.after("cancel", LoanState.REQUESTED), Accepted(LoanState.CANCELLED)
    )
    shown("the next state is a typed answer")

    expect(
        LOAN_LIFE.after("hand_over", LoanState.REQUESTED),
        Rejected((Blocked(("card_valid",)),)),
    )
    expect(
        LOAN_LIFE.after("lose", LoanState.OUT),
        Rejected((Blocked(("member_told", "fee_entered")),)),
    )
    expect(
        LOAN_LIFE.after(
            "lose", LoanState.OUT, frozenset({"member_told", "unheard_of"})
        ),
        Rejected((Blocked(("fee_entered",)),)),
    )
    shown("a condition that isn't met blocks the move and is named")

    expect(
        LOAN_LIFE.after("hand_over", LoanState.RETURNED, card),
        Rejected((NotFromHere(),)),
    )
    expect(LOAN_LIFE.after("burn", LoanState.OUT), Rejected((UnknownMove(),)))
    for unknown in ("out", None, Other.OUT):
        expect(LOAN_LIFE.after("burn", unknown), Rejected((UnknownState(),)))
    shown("an illegal move, an unknown move and an unknown state are three answers")


def show_lifecycle_refusals() -> None:
    start = LoanState.REQUESTED
    out = LoanState.OUT
    moves = (Move("hand_over", start, out),)
    refused(
        "doctype: must be a DocType",
        wrongly(Lifecycle, Loan, Loan.state, start=start, moves=moves),
    )
    not_own = "lending.loan: must have a choice of its own as its state"
    refused(not_own, wrongly(Lifecycle, LOAN, Loan.borrower, start=start, moves=moves))
    refused(
        "stock.book: must have a choice of its own as its state",
        lambda: Lifecycle(stock.BOOK, Loan.state, start=start, moves=moves),
    )
    renewal = define("lending.renewal", 1, Renewal).doctype
    refused(
        "lending.renewal: must have its start as the default of state",
        lambda: Lifecycle(renewal, Renewal.state, start=start, moves=moves),
    )
    hold = define("lending.hold", 1, Hold).doctype
    refused(
        "lending.hold: must have a choice of its own as its state",
        wrongly(Lifecycle, hold, Hold.state, start=start, moves=moves),
    )
    refused("doctype: must be a DocType", wrongly(NoLifecycle, Loan))
    refused(
        "lending.loan: must have its start as the default of state",
        lambda: Lifecycle(LOAN, Loan.state, start=out, moves=moves),
    )
    refused(
        "lending.loan: must have a tuple of moves",
        lambda: Lifecycle(LOAN, Loan.state, start=start, moves=()),
    )
    refused(
        "hand_over: must go from a state to a state of LoanState",
        wrongly(
            Lifecycle,
            LOAN,
            Loan.state,
            start=start,
            moves=(Move("hand_over", start, Other.OUT),),
        ),
    )
    refused(
        "hand_over: must leave REQUESTED once",
        lambda: Lifecycle(
            LOAN,
            Loan.state,
            start=start,
            moves=(*moves, Move("hand_over", start, LoanState.CANCELLED)),
        ),
    )
    refused(
        "hand over: must be ASCII letters, digits and _, starting with a letter",
        lambda: Move("hand over", start, out),
    )
    refused(
        "_paid: must be ASCII letters, digits and _, starting with a letter",
        lambda: Move("pay", start, out, needs=("_paid",)),
    )
    refused(
        "paid: must be there once",
        lambda: Move("pay", start, out, needs=("paid", "paid")),
    )
    shown("conflicting moves, a wrong start and wrong names are refused")
