"""K06a to K06c: kinds of record, their identity and version, and their description."""

import dataclasses
from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.doctype import Defined, DocType, define
from dotmac_core.fields import Accepted, Rejected, WrongType
from dotmac_core.record import part_of, record_from
from dotmac_core.schema import Record, UnknownField, schema_of
from dotmac_core.snapshot import BESIDE, ID, Ref, Snapshot
from dotmac_core.text_field import TextField

from outside_catalogue import lending, stock
from outside_catalogue.assembly import COPY_SCHEMA, FULL_COPY
from outside_catalogue.expect import expect, python_refuses, refused, shown, wrongly

BOOK_ID = UUID(int=1)


class Stamped(Record):
    version: Declared[str] = field(TextField(max_length=9))


class Rented(Record):
    tenant: Declared[str] = field(TextField(max_length=9))


def show_identity() -> None:
    expect((stock.BOOK.key, stock.BOOK.revision), ("stock.book", 1))
    expect(stock.BOOK.record, stock.Book)
    expect(stock.BOOK.schema, schema_of(stock.Book))
    expect(define("stock.book", 1, stock.Book).doctype, stock.BOOK)
    expect(define("stock.book", 2, stock.Book).doctype == stock.BOOK, False)
    book = stock.Book(title="On Shelves", pages=120)
    expect(stock.BOOK.checked(book), book)
    shown("a kind of record has a stable key and a revision")

    one = Ref(stock.BOOK, BOOK_ID)
    first = one.at(stock.BOOK, 1, book)
    second = first.next(stock.Book(title="On Shelves", pages=128))
    expect((first.version, second.version), (1, 2))
    expect(second.ref, first.ref)
    expect(second.record.pages, 128)
    expect(first.record.pages, 120)
    expect(second == first, False)
    expect(one.expect(stock.BOOK), stock.BOOK)
    expect(one.expect(define("stock.book", 2, stock.Book).doctype).revision, 2)
    python_refuses((AttributeError,), lambda: setattr(first, "version", 7))
    shown("a snapshot says which version, and the first one stays")

    expect([member.name for member in BESIDE.members], ["id", "version"])
    expect(ID.validate(BOOK_ID), Accepted(BOOK_ID))
    expect(ID.validate("1"), Rejected((WrongType(),)))
    for name in ("version", "tenant"):
        given: dict[str, object] = {"title": "A", "pages": 1, name: 2}
        expect(record_from(stock.Book, given), Rejected((UnknownField(name),)))
    shown("identity and version can't come from data")


def show_description() -> None:
    about = Description(stock.BOOK)
    expect(about.doctype, stock.BOOK)
    expect([member.key for member in about.fields], ["title", "pages"])
    expect([member.name for member in about.beside], ["id", "version"])
    expect(
        constraints_of(about.fields[0]),
        (Constraint("max_length", 80), Constraint("min_length", 1)),
    )
    expect(
        constraints_of(about.fields[1]),
        (Constraint("minimum", 1), Constraint("maximum", 5000)),
    )
    expect(Description(define("stock.book", 1, stock.Book).doctype), about)
    python_refuses((AttributeError,), lambda: setattr(about, "doctype", stock.SHELF))
    shown("the description is read from the schema and nothing is copied")

    full = Description(FULL_COPY)
    expect(
        [(member.source, member.key) for member in full.fields],
        [
            ("", "book"),
            ("", "shelf"),
            ("", "position"),
            ("lending", "lending.reference_only"),
        ],
    )
    added = full.fields[-1]
    expect((added.required, added.default, added.takes_null), (False, False, False))
    given: dict[str, object] = {"book": Ref(stock.BOOK, BOOK_ID), "position": 1}
    answer = record_from(stock.Copy, given, COPY_SCHEMA)
    if not isinstance(answer, Accepted):
        expect(answer, "accepted")
        return
    expect(part_of(answer.value, "lending", lending.LoanRules).reference_only, False)
    copy = Ref(FULL_COPY, UUID(int=2)).at(FULL_COPY, 1, answer.value)
    expect(copy.record, answer.value)
    shown(
        "another author's field is added by the application and described with its source"
    )


def show_doctype_refusals() -> None:
    refused("doctype: must be made by define", wrongly(DocType, "stock.book"))
    python_refuses((TypeError,), wrongly(DocType))
    refused("doctype: must be a DocType", wrongly(Defined, "stock.book"))
    python_refuses((TypeError,), wrongly(dataclasses.replace, stock.BOOK))
    python_refuses(
        (TypeError, ValueError),
        wrongly(dataclasses.replace, define("a.b", 1, stock.Book)),
    )
    for key in ("book", "stock.book.old", "stock.", "2stock.book"):
        refused(
            f"{key}: must be an owner and a name", lambda: define(key, 1, stock.Book)
        )
    refused(
        "stock.book: must have a whole number from 1",
        lambda: define("stock.book", 0, stock.Book),
    )
    refused(
        "stock.book: must have a record with fields",
        lambda: define("stock.book", 1, Record),
    )
    refused(
        "stock.stamp.version: must not be a field of a record",
        lambda: define("stock.stamp", 1, Stamped),
    )
    refused(
        "stock.rent.tenant: must not be a field of a record",
        lambda: define("stock.rent", 1, Rented),
    )
    refused(
        "stock.book: must have the schema of Book, extended",
        lambda: define("stock.book", 1, stock.Book, schema=schema_of(stock.Shelf)),
    )
    plain = stock.Copy(book=Ref(stock.BOOK, BOOK_ID), position=1)
    refused(
        "stock.copy: must have a record of this DocType",
        lambda: FULL_COPY.checked(plain),
    )
    shown("a wrong DocType declaration is refused, naming what is wrong")


def show_snapshot_refusals() -> None:
    book = stock.Book(title="A", pages=1)
    one = Ref(stock.BOOK, BOOK_ID)
    refused("doctype: must be a DocType", wrongly(Ref, stock.Book, BOOK_ID))
    refused("snapshot: must be made by Ref.at", wrongly(Snapshot))
    refused("stock.book: must have a UUID as its ID", wrongly(Ref, stock.BOOK, "1"))
    refused(
        "stock.book: must be a reference to stock.shelf",
        wrongly(one.expect, stock.SHELF),
    )
    refused(
        "stock.book: must have a version from 1", lambda: one.at(stock.BOOK, 0, book)
    )
    plain = stock.Copy(book=one, position=1)
    refused(
        "stock.copy: must have a record of this DocType",
        lambda: Ref(FULL_COPY, BOOK_ID).at(FULL_COPY, 1, plain),
    )
    refused("doctype: must be a DocType", wrongly(Description, stock.Book))
    refused(
        "limit: must have a value that can't change", lambda: Constraint("limit", [])
    )
    refused("7: must be a name", wrongly(Constraint, 7, 1))
    refused("member: must be a Member", wrongly(constraints_of, "title"))
    shown("a wrong reference, version or description is refused")
