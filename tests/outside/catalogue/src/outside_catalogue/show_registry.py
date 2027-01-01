"""K08a: one application, made from both authors' parts."""

from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField

from outside_catalogue import lending, stock
from outside_catalogue.assembly import FULL_COPY, HERE, STOCK
from outside_catalogue.expect import expect, python_refuses, refused, shown, wrongly


class Stranger(Record):
    book: Declared[str] = field(TextField(max_length=9))


def show_registry() -> None:
    backwards = Registry(
        (lending.OWNER, Owner("stock", tuple(reversed(STOCK.doctypes))))
    )
    expect(backwards, HERE)
    expect(hash(backwards), hash(HERE))
    expect(
        [one.key for one in backwards.doctypes],
        [
            "lending.loan",
            "lending.member",
            "lending.note",
            "stock.book",
            "stock.copy",
            "stock.shelf",
        ],
    )
    shown("either order of the two authors' parts gives the same registry")

    expect(HERE[stock.Book].doctype, stock.BOOK)
    expect(HERE[stock.Copy].doctype, FULL_COPY)
    expect(HERE.find("stock.book"), Accepted(stock.BOOK))
    for asked in ("stock.map", "Stock.book", " stock.book", "book"):
        expect(HERE.find(asked), Rejected((UnknownDocType(asked),)))
    expect(HERE.find([]), Rejected((UnknownDocType(""),)))
    shown("a kind is found by class and by key, and an unknown key is an answer")

    without = Registry((STOCK,))
    expect(without.find("lending.loan"), Rejected((UnknownDocType("lending.loan"),)))
    expect(Registry((STOCK, Owner("lending"))).find("stock.book"), Accepted(stock.BOOK))
    expect(Registry(()).doctypes, ())
    refused("Loan: must be in the registry", lambda: without[lending.Loan])
    shown("a part that is left out is not there, and nothing else changes")


def show_registry_refusals() -> None:
    refused("owners: must be a tuple of owners", wrongly(Registry, [STOCK]))
    refused("owners: must be a tuple of owners", wrongly(Registry, (stock.BOOK,)))
    refused("stock: must be an owner once", lambda: Registry((STOCK, Owner("stock"))))
    refused(
        "st ock: must be ASCII letters, digits and _, starting with a letter",
        lambda: Owner("st ock"),
    )
    refused(
        "stock: must have a tuple of DocTypes", wrongly(Owner, "stock", [stock.BOOK])
    )
    refused(
        "lending: must not own stock.book",
        lambda: Registry((Owner("lending", (stock.BOOK,)),)),
    )
    later = define("stock.book", 2, stock.Book).doctype
    for twice in ((stock.BOOK, stock.BOOK), (stock.BOOK, later), (later, stock.BOOK)):
        refused(
            "stock.book: must be there once",
            lambda: Registry((Owner("stock", twice),)),
        )
    copy_of_class = define("lending.book", 1, stock.Book).doctype
    message = "Book: must have one key, not lending.book and stock.book"
    stock_part = Owner("stock", (stock.BOOK,))
    lending_part = Owner("lending", (copy_of_class,))
    refused(message, lambda: Registry((stock_part, lending_part)))
    refused(message, lambda: Registry((lending_part, stock_part)))
    refused("Stranger: must be in the registry", lambda: HERE[Stranger])
    refused("int: must be in the registry", wrongly(HERE.__getitem__, int))
    refused("float: must be in the registry", wrongly(HERE.__getitem__, 1.5))
    refused("0: must be in the registry", wrongly(HERE.__getitem__, 0))
    python_refuses((AttributeError,), lambda: setattr(HERE, "owners", ()))
    expect(Ref(HERE[stock.Book].doctype, UUID(int=1)).target, "stock.book")
    shown(
        "a wrong composition is refused: the same name twice, a foreign key, two keys"
    )
