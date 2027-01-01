"""NOT RUN. Written from docs/K07b-structure.md alone; its module isn't joined yet."""

import dataclasses

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Accepted
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree, check_structures

from outside_catalogue import lending, stock
from outside_catalogue.assembly import HERE
from outside_catalogue.expect import (
    NotAsExpected,
    expect,
    python_refuses,
    refused,
    shown,
    wrongly,
)
from outside_catalogue.lending import structures_k07b as lending_part
from outside_catalogue.stock import structures_k07b as stock_part


# Rows with two owners to choose from, and two numbers to order by.
class Slip(Record):
    loan: Declared[Ref[lending.Loan]] = field(Link("lending.loan", Ref[lending.Loan]))
    member: Declared[Ref[lending.Member]] = field(
        Link("lending.member", Ref[lending.Member])
    )
    first: Declared[int] = field(IntegerField())
    second: Declared[int] = field(IntegerField())


# Two kinds that each claim to own the other.
class Egg(Record):
    hen: Declared[Ref["Hen"]] = field(Link("farm.hen", Ref["Hen"]))
    number: Declared[int] = field(IntegerField())


class Hen(Record):
    egg: Declared[Ref[Egg]] = field(Link("farm.egg", Ref[Egg]))
    number: Declared[int] = field(IntegerField())


class Ring(Record):
    after: Declared[Ref["Ring"]] = field(Link("farm.ring", Ref["Ring"]))
    number: Declared[int] = field(IntegerField())


SLIP = define("lending.slip", 1, Slip).doctype
EGG = define("farm.egg", 1, Egg).doctype
HEN = define("farm.hen", 1, Hen).doctype
RING = define("farm.ring", 1, Ring).doctype


def way_back_from_the_application() -> Reverse:
    """The second author's loans at the first author's copy, said by who knows both."""
    found = HERE.find("stock.copy")
    if not isinstance(found, Accepted):
        raise NotAsExpected("a DocType that is there was not found")
    return Reverse(
        HERE[found.value.record].doctype, "loans", lending.LOAN, by=lending.Loan.copy
    )


def all_structures() -> tuple[Structure, ...]:
    return (
        *stock_part.STRUCTURES,
        *lending_part.STRUCTURES,
        way_back_from_the_application(),
    )


def show_structures() -> None:
    structures = all_structures()
    check_structures(structures)
    check_structures(tuple(reversed(structures)))
    owned = stock_part.STRUCTURES[0]
    if not isinstance(owned, Owned):
        raise NotAsExpected("the first structure is not the ownership")
    expect((owned.by, owned.order, owned.owner), ("book", "position", "stock.book"))
    back = way_back_from_the_application()
    expect((back.name, back.key), ("loans", "lending.loans"))
    check_structures(())
    shown("rows are owned and ordered, shelves form a tree, links have ways back")


def show_structure_refusals() -> None:
    copy = stock.Copy
    refused(
        "doctype: must be a DocType",
        wrongly(Owned, stock.Copy, by=copy.book, order=copy.position),
    )
    refused(
        "source: must be a DocType",
        wrongly(Reverse, stock.BOOK, "copies", stock.Copy, by=copy.book),
    )
    refused(
        "stock.copy: by must be a required link of its own",
        wrongly(Owned, stock.COPY, by=copy.shelf, order=copy.position),
    )
    refused(
        "farm.ring: must not own itself",
        lambda: Owned(RING, by=Ring.after, order=Ring.number),
    )
    refused(
        "stock.copy: order must be a required whole number of its own",
        wrongly(Owned, stock.COPY, by=copy.book, order=stock.Shelf.label),
    )
    refused(
        "stock.copy: by must be an optional link of its own to itself",
        wrongly(Tree, stock.COPY, by=copy.shelf),
    )
    refused(
        "a b: must be ASCII letters, digits and _, starting with a letter",
        lambda: Reverse(stock.BOOK, "a b", stock.COPY, by=copy.book),
    )
    refused(
        "stock.book.title: must not be a field too",
        lambda: Reverse(stock.BOOK, "title", stock.COPY, by=copy.book),
    )
    refused(
        "stock.shelf.copies: by must be a link of stock.copy to stock.shelf",
        wrongly(Reverse, stock.SHELF, "copies", stock.COPY, by=copy.book),
    )
    shown("a wrong way back and a wrong ownership or tree are refused")

    refused("structures: must be a tuple of structures", wrongly(check_structures, []))
    by_loan = Owned(SLIP, by=Slip.loan, order=Slip.first)
    by_member = Owned(SLIP, by=Slip.member, order=Slip.first)
    other_order = Owned(SLIP, by=Slip.loan, order=Slip.second)
    for twice in (by_member, other_order):
        for pair in ((by_loan, twice), (twice, by_loan)):
            refused("lending.slip: must be owned once", lambda: check_structures(pair))
    shown("two owners and an unclear order are refused")

    circle = (
        Owned(EGG, by=Egg.hen, order=Egg.number),
        Owned(HEN, by=Hen.egg, order=Hen.number),
    )
    for pair in (circle, (circle[1], circle[0])):
        refused(
            "farm.egg, farm.hen: must not own each other",
            lambda: check_structures(pair),
        )
    shown("a circle of owners is refused")

    copies = Reverse(stock.BOOK, "copies", stock.COPY, by=copy.book)
    others = Reverse(stock.BOOK, "others", stock.COPY, by=copy.book)
    refused(
        "stock.book.copies: must be there once",
        lambda: check_structures((copies, copies)),
    )
    refused(
        "stock.copy.book: must have one way back",
        lambda: check_structures((copies, others)),
    )
    python_refuses(
        (TypeError, ValueError), wrongly(dataclasses.replace, by_loan, owner="x")
    )
    shown("the same way back twice, and two ways back for one link, are refused")
