"""The eight declarations that are refused, each with the corrected one accepted.

Of a refusal only its type and `setting` are looked at. After each one that a graph
refuses, an earlier graph is as it was.
"""

from collections.abc import Callable

from common import ABSENT, STRUCTURES, expect, refused, refuses
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.graph import Graph
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, check_structures
from outside_catalogue import lending, library, stock
from outside_catalogue.assembly import HERE, LIBRARY, OWNERS
from outside_catalogue.lending import LOAN, Loan, LoanState
from outside_catalogue.lending import claims as lending_claims
from outside_catalogue.library import restore
from outside_catalogue.stock import claims as stock_claims


# Notes with a misspelt key, and the same notes with it put right.
class MisspeltNote(Record):
    book: Declared[Ref[Record]] = field(Link("library.boook", Ref[Record]))


class Note(Record):
    book: Declared[Ref[Record]] = field(Link("library.book", Ref[Record]))


class MisspeltMending(Record):
    workshop: Declared[Ref[Record] | None] = field(
        Nullable(Link("restore.workshp", Ref[Record])), default=None
    )


class Mending(Record):
    workshop: Declared[Ref[Record] | None] = field(
        Nullable(Link("restore.workshop", Ref[Record])), default=None
    )


class RequiredMending(Record):
    workshop: Declared[Ref[Record]] = field(Link("restore.workshop", Ref[Record]))


def with_one_more(doctype: AnyDocType) -> Registry:
    """The whole application and one more type of a module of its own."""
    return Registry((*OWNERS, Owner("desk", (doctype,))))


def refuse_both(
    setting: str,
    registry: Registry,
    wrong: tuple[Structure, ...],
    corrected: tuple[Structure, ...],
) -> None:
    """Refused by `check_structures` and by `Graph`."""
    refuses(
        setting, lambda: check_structures(wrong), lambda: check_structures(corrected)
    )
    refuses(setting, lambda: Graph(registry, wrong), lambda: Graph(registry, corrected))


def refuse_two_owners() -> None:
    registry = Registry((LIBRARY, Owner("lending", (lending.LOAN, lending.SLIP))))
    slip = lending.Slip
    by_book = Owned(lending.SLIP, by=slip.book, order=slip.number)
    by_loan = Owned(lending.SLIP, by=slip.loan, order=slip.number)
    refuse_both("lending.slip", registry, (by_book, by_loan), (by_loan,))
    refused("two-owners")


def refuse_owner_circle() -> None:
    crate, bundle = stock_claims.Crate, lending_claims.Bundle
    crates = Owned(stock_claims.CRATE, by=crate.bundle, order=crate.number)
    bundles = Owned(lending_claims.BUNDLE, by=bundle.crate, order=bundle.number)
    registry = Registry(
        (
            Owner("stock", (stock_claims.CRATE,)),
            Owner("lending", (lending_claims.BUNDLE,)),
        )
    )
    setting = "lending.bundle, stock.crate"
    refuse_both(setting, registry, (crates, bundles), (crates,))
    refuse_both(setting, registry, (bundles, crates), (bundles,))
    refused("owner-circle")


def refuse_unknown_target() -> None:
    misspelt = with_one_more(define("desk.note", 1, MisspeltNote).doctype)
    right = with_one_more(define("desk.note", 1, Note).doctype)
    refuses("desk.note.book", lambda: Graph(misspelt), lambda: Graph(right))
    misspelt = with_one_more(define("desk.mending", 1, MisspeltMending).doctype)
    right = with_one_more(define("desk.mending", 1, Mending).doctype)
    refuses(
        "desk.mending.workshop",
        lambda: Graph(misspelt, may_be_absent=ABSENT),
        lambda: Graph(right, may_be_absent=ABSENT),
    )
    refused("unknown-target")


def refuse_wrong_revision() -> None:
    later = define("stock.copy", 2, stock.Copy).doctype
    registry = Registry((LIBRARY, restore.OWNER, Owner("stock", (later,))))
    copy = stock.Copy
    stale = Owned(stock.COPY, by=copy.book, order=copy.position)
    current = Owned(later, by=copy.book, order=copy.position)
    refuses(
        "stock.copy",
        lambda: Graph(registry, (stale,)),
        lambda: Graph(registry, (current,)),
    )
    refused("wrong-revision")


def refuse_dangling_way_back() -> None:
    back = Reverse(library.BOOK, "records", stock.COPY, by=stock.Copy.book)
    alone = Registry((LIBRARY, restore.OWNER))
    refuses(
        "library.book.stock.records",
        lambda: Graph(alone, (back,)),
        lambda: Graph(HERE, (back,)),
    )
    refused("dangling-way-back")


def refuse_conflicting_moves() -> None:
    start, out = LoanState.REQUESTED, LoanState.OUT
    first = Move("hand_over", start, out)
    second = Move("hand_over", start, LoanState.CANCELLED)
    renamed = Move("cancel", start, LoanState.CANCELLED)
    refuses(
        "hand_over",
        lambda: Lifecycle(LOAN, Loan.state, start=start, moves=(first, second)),
        lambda: Lifecycle(LOAN, Loan.state, start=start, moves=(first, renamed)),
    )
    refused("conflicting-moves")


def refuse_required_left_out() -> None:
    required = define("desk.mending", 1, RequiredMending).doctype
    optional = define("desk.mending", 1, Mending).doctype
    owners = (LIBRARY, stock.OWNER, lending.OWNER)
    refuses(
        "desk.mending.workshop",
        lambda: Graph(
            Registry((*owners, Owner("desk", (required,)))), may_be_absent=ABSENT
        ),
        lambda: Graph(
            Registry((*owners, Owner("desk", (optional,)))), may_be_absent=ABSENT
        ),
    )
    refused("required-left-out")


def refuse_twice_there() -> None:
    one = Owner("stock", (stock.COPY,))
    refuses(
        "stock.copy",
        lambda: Registry((Owner("stock", (stock.COPY, stock.COPY)),)),
        lambda: Registry((one,)),
    )
    again = define("shop.copy", 1, stock.Copy).doctype
    refuses(
        "Copy",
        lambda: Registry((one, Owner("shop", (again,)))),
        lambda: Registry((one, Owner("shop"))),
    )
    refused("twice-there")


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
