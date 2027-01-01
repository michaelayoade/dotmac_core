"""NOT RUN. Every row of section 2, in its order; the rows that need `structure` and
`graph` are written from docs/K07b-structure.md and docs/K08b-graph.md alone, and
neither module is joined yet. `now.py` runs the others.
"""

from collections.abc import Callable

import now
from common import expect, refused, refuses, shown
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.graph import Bond, Graph
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, check_structures
from outside_catalogue import lending, library, stock
from outside_catalogue.assembly import HERE, LIBRARY, OWNERS
from outside_catalogue.lending import claims as lending_claims
from outside_catalogue.lending import structures_k07b as lending_structures
from outside_catalogue.library import restore
from outside_catalogue.library import structures_k07b as library_structures
from outside_catalogue.stock import claims as stock_claims
from outside_catalogue.stock import structures_k07b as stock_structures

STRUCTURES: tuple[Structure, ...] = (
    *library_structures.STRUCTURES,
    *stock_structures.STRUCTURES,
    *lending_structures.STRUCTURES,
)
ABSENT = frozenset({"restore"})
WITHOUT = Registry((LIBRARY, stock.OWNER, lending.OWNER))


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
    now.check_links_in_data()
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


def unchanged(graph: Graph, refuse: Callable[[], None]) -> None:
    """An earlier graph stays as it was."""
    before = (graph.links, graph.inactive, graph.registry)
    refuse()
    expect((graph.links, graph.inactive, graph.registry), before)
    expect(Graph(HERE, STRUCTURES), graph)


def main() -> None:
    graph = Graph(HERE, STRUCTURES)
    now.show_types()
    now.show_identity()
    show_links(graph)
    show_rows(graph)
    show_tree(graph)
    now.show_authors()
    show_order(graph)
    show_left_out(graph)
    now.show_lifecycle()
    unchanged(graph, refuse_two_owners)
    unchanged(graph, refuse_owner_circle)
    unchanged(graph, refuse_unknown_target)
    unchanged(graph, refuse_wrong_revision)
    unchanged(graph, refuse_dangling_way_back)
    now.refuse_conflicting_moves()
    unchanged(graph, refuse_required_left_out)
    now.refuse_twice_there()


if __name__ == "__main__":
    main()
