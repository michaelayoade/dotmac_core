"""NOT RUN. Written from docs/K08b-graph.md alone; its module isn't joined yet."""

import dataclasses

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.graph import Bond, Graph, check_waits
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse
from dotmac_core.text_field import TextField

from outside_catalogue import lending, stock
from outside_catalogue.assembly import HERE, STOCK
from outside_catalogue.expect import expect, python_refuses, refused, shown, wrongly
from outside_catalogue.show_structures_k07b import all_structures


# An optional part: nobody here installs the module "restore".
class Repair(Record):
    copy: Declared[Ref[stock.Copy]] = field(Link("stock.copy", Ref[stock.Copy]))
    restorer: Declared[Ref[Record] | None] = field(
        Nullable(Link("restore.restorer", Ref[Record])), default=None
    )


class Commission(Record):
    restorer: Declared[Ref[Record]] = field(Link("restore.restorer", Ref[Record]))


class OtherBook(Record):
    title: Declared[str] = field(TextField(max_length=80))


REPAIR = define("care.repair", 1, Repair).doctype
COMMISSION = define("care.commission", 1, Commission).doctype
ABSENT = frozenset({"restore"})


def links_of(graph: Graph) -> list[tuple[str, str, str, Bond, str, str]]:
    return [
        (one.start.key, one.by, one.end.key, one.bond, one.order, one.reverse)
        for one in graph.links
    ]


def show_graph() -> None:
    structures = all_structures()
    graph = Graph(HERE, structures)
    expect(
        links_of(graph),
        [
            ("lending.loan", "borrower", "lending.member", Bond.LINK, "", "loans"),
            ("lending.loan", "copy", "stock.copy", Bond.LINK, "", "lending.loans"),
            ("lending.note", "loan", "lending.loan", Bond.OWNER, "number", "notes"),
            ("stock.copy", "book", "stock.book", Bond.OWNER, "position", "copies"),
            ("stock.copy", "shelf", "stock.shelf", Bond.LINK, "", "holds"),
            ("stock.shelf", "parent", "stock.shelf", Bond.PARENT, "", ""),
        ],
    )
    expect(graph.inactive, ())
    expect(graph.links[3].end is HERE[stock.Book].doctype, True)
    backwards = Registry(
        (lending.OWNER, Owner("stock", tuple(reversed(STOCK.doctypes))))
    )
    expect(Graph(backwards, tuple(reversed(structures))), graph)
    expect(
        [(one.start.key, one.by) for one in graph.pointing_to(stock.SHELF)],
        [("stock.copy", "shelf"), ("stock.shelf", "parent")],
    )
    shown("the graph resolves every reference, and order of parts changes nothing")


def show_optional_part() -> None:
    registry = Registry((STOCK, lending.OWNER, Owner("care", (REPAIR,))))
    graph = Graph(registry, may_be_absent=ABSENT)
    expect(
        [(one.start.key, one.by, one.target, one.reverse) for one in graph.inactive],
        [("care.repair", "restorer", "restore.restorer", "")],
    )
    expect([one.by for one in graph.links if one.start.key == "care.repair"], ["copy"])
    shown("an optional part that is left out stays inactive")

    refused(
        "care.repair.restorer: must have its target restore.restorer",
        lambda: Graph(registry),
    )
    needing = Registry((STOCK, lending.OWNER, Owner("care", (COMMISSION,))))
    refused(
        "care.commission.restorer: must be optional, since restore may be absent",
        lambda: Graph(needing, may_be_absent=ABSENT),
    )
    member = schema_of(Commission).members[0]
    refused(
        "care.commission.restorer: must be optional, since restore may be absent",
        lambda: check_waits("care.commission.restorer", member, "restore.restorer"),
    )
    shown("what can't wait for its module is refused")


def show_graph_refusals() -> None:
    refused("registry: must be a Registry", wrongly(Graph, ()))
    refused(
        "may_be_absent: must be a frozen set of names",
        wrongly(Graph, HERE, (), {"restore"}),
    )
    refused(
        "lending.loan.copy: must have its target stock.copy",
        lambda: Graph(Registry((lending.OWNER,))),
    )
    shown("an unknown target is refused")

    later = define("stock.copy", 2, stock.Copy).doctype
    stale = Owned(later, by=stock.Copy.book, order=stock.Copy.position)
    refused(
        "stock.copy: must be described in revision 1, not 2",
        lambda: Graph(HERE, (stale,)),
    )
    shown("a wrong revision is refused")

    holds = Reverse(stock.SHELF, "holds", stock.COPY, by=stock.Copy.shelf)
    shelves_only = Registry((Owner("stock", (stock.SHELF,)),))
    refused(
        "stock.shelf.holds: must have both ends, and stock.copy isn't there",
        lambda: Graph(shelves_only, (holds,)),
    )
    shown("a way back to nothing is refused")

    other = define("stock.book", 1, OtherBook).doctype
    swapped = Owner(
        "stock", tuple(other if one.key == other.key else one for one in STOCK.doctypes)
    )
    refused(
        "stock.copy.book: must be written as the class of stock.book",
        lambda: Graph(Registry((swapped, lending.OWNER))),
    )
    refused(
        "care.repair: must be in the registry", lambda: Graph(HERE).pointing_to(REPAIR)
    )
    python_refuses((TypeError, ValueError), wrongly(dataclasses.replace, Graph(HERE)))
    shown(
        "another class under a key, and a question about what isn't there, are refused"
    )
