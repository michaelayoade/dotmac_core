"""The rows that run today: those that need neither `structure` nor `graph` (K07b, K08b).

Run `python now.py` from this folder with outside-catalogue installed.
"""

import ast
from pathlib import Path
from uuid import UUID

import outside_catalogue
from common import NotAsExpected, expect, refused, refuses, shown
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.doctype import define
from dotmac_core.fields import MISSING, Accepted, Rejected, WrongType
from dotmac_core.lifecycle import (
    Blocked,
    Lifecycle,
    Move,
    NoLifecycle,
    NotFromHere,
    UnknownMove,
    UnknownState,
)
from dotmac_core.link import WrongTarget
from dotmac_core.record import record_from
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Refused, UnknownField
from dotmac_core.snapshot import BESIDE, ID, Ref
from outside_catalogue import lending, library, stock
from outside_catalogue.assembly import FULL_BOOK, HERE, LIVES, OWNERS
from outside_catalogue.lending import LOAN, LOAN_LIFE, Loan, LoanState


def show_types() -> None:
    about = Description(FULL_BOOK)
    told = [
        (
            one.name,
            one.source,
            one.value_type,
            one.written_type,
            one.default,
            one.takes_null,
            constraints_of(one),
        )
        for one in about.fields
    ]
    title = (Constraint("max_length", 80), Constraint("min_length", 1))
    expect(
        told,
        [
            ("title", "", str, str, MISSING, False, title),
            ("subtitle", "", str, str, None, True, title),
            ("isbn", "", str, str, MISSING, False, (Constraint("digits", 13),)),
            ("reference_only", "lending", bool, bool, False, False, ()),
        ],
    )
    expect(about.fields[-1].key, "lending.reference_only")
    expect(
        [(one.name, one.value_type) for one in about.beside],
        [
            ("id", UUID),
            ("version", int),
        ],
    )
    expect(about.beside, BESIDE.members)
    shown("types")


def show_identity() -> None:
    first_id, second_id = UUID(int=1), UUID(int=2)
    shelf = library.Place(label="A")
    one = Ref(library.PLACE, first_id)
    other = Ref(library.PLACE, second_id)
    first = one.at(library.PLACE, 1, shelf)
    twin = other.at(library.PLACE, 1, library.Place(label="A"))
    expect(first.record, twin.record)
    expect((first.ref == twin.ref, first == twin), (False, False))
    second = first.next(library.Place(label="B"))
    expect((second.ref, second.version, second.record.label), (one, 2, "B"))
    expect((first.version, first.record.label), (1, "A"))
    expect(ID.validate("1"), Rejected((WrongType(),)))
    expect(
        record_from(library.Place, {"label": "A", "version": 2}),
        Rejected((UnknownField("version"),)),
    )
    shown("identity")


def check_links_in_data() -> None:
    """The part of the `links` row that needs no graph."""
    place = Ref(library.PLACE, UUID(int=3))
    answer = record_from(stock.Copy, {"book": place, "position": 1})
    expect(answer, Rejected((Refused("book", (WrongTarget("library.book"),)),)))
    book = Ref(library.BOOK, UUID(int=4))
    copy = stock.Copy(book=book, position=1)
    expect((copy.book, copy.place), (book, None))


def show_authors() -> None:
    backwards = Registry(
        tuple(
            Owner(owner.name, tuple(reversed(owner.doctypes)))
            for owner in reversed(OWNERS)
        )
    )
    expect(backwards, HERE)
    expect(HERE[stock.Copy].doctype, stock.COPY)
    expect(HERE[lending.Loan].doctype, lending.LOAN)
    expect(HERE.find("stock.copy"), Accepted(stock.COPY))
    expect(HERE.find("stock.map"), Rejected((UnknownDocType("stock.map"),)))
    for mine, other in (("stock", "lending"), ("lending", "stock")):
        expect([name for name in _imports(mine) if other in name.split(".")], [])
    shown("authors")


def _imports(package: str) -> set[str]:
    """Every name that a module of this package imports, as its source says."""
    names: set[str] = set()
    folder = Path(outside_catalogue.__file__).parent / package
    for path in folder.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = "." * node.level + (node.module or "")
                names.update(f"{base}.{alias.name}" for alias in node.names)
    if not names:
        raise NotAsExpected(f"nothing was read of {package}")
    return names


def show_lifecycle() -> None:
    card = frozenset({"card_valid"})
    expect(
        LOAN_LIFE.after("hand_over", LoanState.REQUESTED, card), Accepted(LoanState.OUT)
    )
    expect(LOAN_LIFE.after("hand_over", "requested", card), Rejected((UnknownState(),)))
    expect(LOAN_LIFE.after("burn", LoanState.OUT), Rejected((UnknownMove(),)))
    expect(
        LOAN_LIFE.after("hand_over", LoanState.OUT, card), Rejected((NotFromHere(),))
    )
    expect(
        LOAN_LIFE.after("lose", LoanState.OUT, frozenset({"member_told"})),
        Rejected((Blocked(("fee_entered",)),)),
    )
    listed = [(one.code, one.before.name, one.after.name) for one in LOAN_LIFE.moves]
    expect(
        listed,
        [
            ("hand_over", "REQUESTED", "OUT"),
            ("cancel", "REQUESTED", "CANCELLED"),
            ("renew", "OUT", "OUT"),
            ("take_back", "OUT", "RETURNED"),
            ("lose", "OUT", "LOST"),
        ],
    )
    expect(LOAN_LIFE.moves[-1].needs, ("member_told", "fee_entered"))
    none = [one.doctype.key for one in LIVES if type(one) is NoLifecycle]
    expect("stock.copy" in none, True)
    expect("lending.loan" in none, False)
    shown("lifecycle")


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


def main() -> None:
    show_types()
    show_identity()
    check_links_in_data()
    show_authors()
    show_lifecycle()
    refuse_conflicting_moves()
    refuse_twice_there()


if __name__ == "__main__":
    main()
