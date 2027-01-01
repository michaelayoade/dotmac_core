"""A tool that shows what the library application declares: section 2 of Core 0.2.

Run `python app.py` from this folder with dotmac-core and outside-catalogue installed.
What is refused is in wrong.py.
"""

import ast
from pathlib import Path
from uuid import UUID

import outside_catalogue
from common import ABSENT, STRUCTURES, NotAsExpected, expect, shown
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
from dotmac_core.link import WrongTarget
from dotmac_core.record import record_from
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Refused, UnknownField
from dotmac_core.snapshot import BESIDE, ID, Ref
from outside_catalogue import lending, library, stock
from outside_catalogue.assembly import FULL_BOOK, HERE, LIBRARY, LIVES, OWNERS
from outside_catalogue.lending import LOAN_LIFE, LoanState
from wrong import show_refusals

WITHOUT = Registry((LIBRARY, stock.OWNER, lending.OWNER))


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


def links_of(graph: Graph) -> list[tuple[str, str, str, Bond, str, str]]:
    return [
        (one.start.key, one.by, one.end.key, one.bond, one.order, one.reverse)
        for one in graph.links
    ]


ALL_LINKS: list[tuple[str, str, str, Bond, str, str]] = [
    ("lending.loan", "book", "library.book", Bond.LINK, "", "lending.records"),
    ("library.desk", "staffed_by", "library.librarian", Bond.LINK, "", ""),
    ("library.librarian", "desk", "library.desk", Bond.LINK, "", ""),
    ("library.place", "parent", "library.place", Bond.PARENT, "", ""),
    ("stock.copy", "book", "library.book", Bond.OWNER, "position", "stock.records"),
    ("stock.copy", "place", "library.place", Bond.LINK, "", ""),
    ("stock.copy", "mended_by", "restore.workshop", Bond.LINK, "", "stock.copies"),
]


def show_links(graph: Graph) -> None:
    check_links_in_data()
    expect(links_of(graph), ALL_LINKS)
    copy = {one.name: one for one in stock.COPY.schema.members}
    expect((copy["book"].takes_null, copy["place"].takes_null), (False, True))
    expect(
        [
            (one.start.key, one.by, one.reverse)
            for one in graph.pointing_to(library.BOOK)
        ],
        [
            ("lending.loan", "book", "lending.records"),
            ("stock.copy", "book", "stock.records"),
        ],
    )
    shown("links")


def show_rows(graph: Graph) -> None:
    owned = [
        (one.start.key, one.by, one.order)
        for one in graph.links
        if one.bond is Bond.OWNER
    ]
    expect(owned, [("stock.copy", "book", "position")])
    shown("rows")


def show_tree(graph: Graph) -> None:
    trees = [(one.start.key, one.by) for one in graph.links if one.bond is Bond.PARENT]
    expect(trees, [("library.place", "parent")])
    shown("tree")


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


def show_order(graph: Graph) -> None:
    backwards = Registry(
        tuple(
            Owner(owner.name, tuple(reversed(owner.doctypes)))
            for owner in reversed(OWNERS)
        )
    )
    other = Graph(backwards, tuple(reversed(STRUCTURES)))
    expect(other, graph)
    ends = {(one.start.key, one.by): one.end for one in other.links}
    expect(ends["library.desk", "staffed_by"], library.LIBRARIAN)
    expect(ends["library.librarian", "desk"], library.DESK)
    shown("order")


def show_left_out(graph: Graph) -> None:
    without = Graph(WITHOUT, STRUCTURES, may_be_absent=ABSENT)
    expect(
        [(one.start.key, one.by, one.target, one.reverse) for one in without.inactive],
        [("stock.copy", "mended_by", "restore.workshop", "stock.copies")],
    )
    expect(links_of(without), ALL_LINKS[:-1])
    expect(graph.inactive, ())
    expect(links_of(graph)[-1], ALL_LINKS[-1])
    shown("left-out")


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
    show_lifecycle()
    show_refusals(graph)


if __name__ == "__main__":
    main()
