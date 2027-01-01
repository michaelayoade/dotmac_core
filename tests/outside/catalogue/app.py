"""A tool that shows what the library application declares: section 2 of Core 0.2.

Run `python app.py` from this folder with dotmac-core and outside-catalogue installed.
What is refused when it runs is in refusals.py; what a type checker refuses, in wrong.py.
"""

import ast
from pathlib import Path
from uuid import UUID

import outside_catalogue
from common import STRUCTURES, NotAsExpected, composed, contents, expect, shown
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.fields import MISSING, Accepted, Rejected, WrongType
from dotmac_core.graph import Bond, Graph
from dotmac_core.lifecycle import (
    Blocked,
    NoLifecycle,
    NotFromHere,
    UnknownMove,
    UnknownState,
)
from dotmac_core.link import WrongTarget, link_of
from dotmac_core.record import record_from
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Refused, UnknownField
from dotmac_core.snapshot import BESIDE, ID, Ref
from outside_catalogue import base, lending, stock
from outside_catalogue.assembly import FULL_BOOK, HERE, LIVES, OWNERS
from outside_catalogue.lending import LOAN_LIFE, LoanState
from outside_catalogue.stock import selling
from refusals import ABSENT, WITHOUT, show_refusals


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
    shelf = base.Shelf(label="A")
    one = Ref(base.SHELF, first_id)
    other = Ref(base.SHELF, second_id)
    first = one.at(base.SHELF, 1, shelf)
    twin = other.at(base.SHELF, 1, base.Shelf(label="A"))
    expect(first.record, twin.record)
    expect((first.ref == twin.ref, first == twin), (False, False))
    # Two IDs, and each reference holds its own.
    expect((first_id == second_id, one.id, other.id), (False, first_id, second_id))
    expect((first.ref.id, twin.ref.id), (first_id, second_id))
    second = first.next(base.Shelf(label="B"))
    expect((second.ref.id, first.ref.id, one.id), (first_id, first_id, first_id))
    expect((first.ref.target, second.ref.target), ("base.shelf", "base.shelf"))
    expect((second.ref, second.version, second.record.label), (one, 2, "B"))
    expect((first.version, first.record.label), (1, "A"))
    expect(ID.validate("1"), Rejected((WrongType(),)))
    expect(
        record_from(base.Shelf, {"label": "A", "version": 2}),
        Rejected((UnknownField("version"),)),
    )
    shown("identity")


def check_links_in_data() -> None:
    """The part of the `links` row that needs no graph."""
    shelf = Ref(base.SHELF, UUID(int=3))
    answer = record_from(stock.Item, {"book": shelf, "position": 1})
    expect(answer, Rejected((Refused("book", (WrongTarget("base.book"),)),)))
    book = Ref(base.BOOK, UUID(int=4))
    item = stock.Item(book=book, position=1)
    expect((item.book, item.shelf), (book, None))


def links_of(graph: Graph) -> list[tuple[str, str, str, Bond, str, str]]:
    return [
        (one.start.key, one.by, one.end.key, one.bond, one.order, one.reverse)
        for one in graph.links
    ]


ALL_LINKS: list[tuple[str, str, str, Bond, str, str]] = [
    ("base.desk", "staffed_by", "base.librarian", Bond.LINK, "", ""),
    ("base.librarian", "desk", "base.desk", Bond.LINK, "", ""),
    ("base.shelf", "parent", "base.shelf", Bond.PARENT, "", ""),
    ("lending.loan", "book", "base.book", Bond.LINK, "", ""),
    ("lending.loan", "shelf", "base.shelf", Bond.LINK, "", "lending.items"),
    ("stock.item", "book", "base.book", Bond.OWNER, "position", ""),
    ("stock.item", "shelf", "base.shelf", Bond.LINK, "", "stock.items"),
    ("stock.item", "mended_by", "restore.workshop", Bond.LINK, "", "stock.mending"),
]


def show_links(graph: Graph) -> None:
    check_links_in_data()
    expect(links_of(graph), ALL_LINKS)
    item = {one.name: one for one in stock.ITEM.schema.members}
    expect((item["book"].required, item["book"].takes_null), (True, False))
    expect((item["shelf"].required, item["shelf"].takes_null), (False, True))
    expect(
        [(one.start.key, one.by, one.reverse) for one in graph.pointing_to(base.SHELF)],
        [
            ("base.shelf", "parent", ""),
            ("lending.loan", "shelf", "lending.items"),
            ("stock.item", "shelf", "stock.items"),
        ],
    )
    shown("links")


def show_rows(graph: Graph) -> None:
    owned = [
        (one.start.key, one.by, one.order)
        for one in graph.links
        if one.bond is Bond.OWNER
    ]
    expect(owned, [("stock.item", "book", "position")])
    shown("rows")


def show_tree(graph: Graph) -> None:
    trees = [(one.start.key, one.by) for one in graph.links if one.bond is Bond.PARENT]
    expect(trees, [("base.shelf", "parent")])
    shown("tree")


def show_authors() -> None:
    backwards = Registry(
        tuple(
            Owner(owner.name, tuple(reversed(owner.doctypes)))
            for owner in reversed(OWNERS)
        )
    )
    expect(backwards, HERE)
    expect(HERE[stock.Item].doctype, stock.ITEM)
    expect(HERE[lending.Loan].doctype, lending.LOAN)
    expect(HERE.find("stock.item"), Accepted(stock.ITEM))
    expect(HERE.find("lending.loan"), Accepted(lending.LOAN))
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


def show_order(graph: Graph) -> None:
    backwards = Registry(
        tuple(
            Owner(owner.name, tuple(reversed(owner.doctypes)))
            for owner in reversed(OWNERS)
        )
    )
    other = Graph(backwards, tuple(reversed(STRUCTURES)))
    expect(other, graph)
    expect(links_of(other), ALL_LINKS)
    expect(contents(other), contents(graph))
    # One link is written before its target, in quotes, the other after it.
    written = [link_of(one.schema.members[-1]) for one in (base.DESK, base.LIBRARIAN)]
    expect(
        [None if one is None else one.to for one in written], ["Librarian", base.Desk]
    )
    ends = {(one.start.key, one.by): one.end for one in other.links}
    expect(ends["base.desk", "staffed_by"], base.LIBRARIAN)
    expect(ends["base.librarian", "desk"], base.DESK)
    shown("order")


def show_left_out(graph: Graph) -> None:
    without = Graph(Registry(WITHOUT), STRUCTURES, may_be_absent=ABSENT)
    expect(
        [(one.start.key, one.by, one.target, one.reverse) for one in without.inactive],
        [("stock.item", "mended_by", "restore.workshop", "stock.mending")],
    )
    expect(links_of(without), ALL_LINKS[:-1])
    expect(graph.inactive, ())
    expect(links_of(graph)[-1], ALL_LINKS[-1])
    shown("left-out")


def show_never_seen() -> None:
    registry = composed(selling.LISTING)
    graph = Graph(registry, STRUCTURES, may_be_absent=frozenset({"market"}))
    expect(
        [(one.start.key, one.by, one.target, one.reverse) for one in graph.inactive],
        [("stock.listing", "stall", "market.stall", "")],
    )
    expect(links_of(graph), ALL_LINKS)
    shown("never-seen")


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
    expect("stock.item" in none, True)
    expect("lending.loan" in none, False)
    # Nothing holds lifecycles together: the application checks that each type has one.
    # A class may have its own `==` and hash: which class it is, is asked by `id`.
    said = sorted(
        (one.doctype.key, one.doctype.revision, id(one.doctype.record)) for one in LIVES
    )
    there = sorted((one.key, one.revision, id(one.record)) for one in HERE.doctypes)
    expect(said, there)
    shown("lifecycle")


def main() -> None:
    graph = Graph(HERE, STRUCTURES)
    show_types()
    show_identity()
    show_links(graph)
    show_rows(graph)
    show_tree(graph)
    show_authors()
    show_order(graph)
    show_left_out(graph)
    show_never_seen()
    show_lifecycle()
    show_refusals(graph)


if __name__ == "__main__":
    main()
