"""The base: books, shelves, desks and who sits at them."""

from typing import Final

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.lifecycle import NoLifecycle
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField

from outside_catalogue.base.isbn import IsbnField


class Book(Record):
    title: Declared[str] = field(TextField(max_length=80))
    subtitle: Declared[str | None] = field(
        Nullable(TextField(max_length=80)), default=None
    )
    isbn: Declared[str] = field(IsbnField())


class Shelf(Record):
    """A shelf stands in a room, a room on a floor: a tree."""

    label: Declared[str] = field(TextField(max_length=20))
    parent: Declared[Ref["Shelf"] | None] = field(
        Nullable(Link("base.shelf", Ref["Shelf"])), default=None
    )


# A desk and a librarian point to each other. Desk comes first, so its link is
# declared before its target and the other one after it.
class Desk(Record):
    label: Declared[str] = field(TextField(max_length=20))
    staffed_by: Declared[Ref["Librarian"] | None] = field(
        Nullable(Link("base.librarian", Ref["Librarian"])), default=None
    )


class Librarian(Record):
    badge: Declared[str] = field(TextField(max_length=12))
    desk: Declared[Ref[Desk]] = field(Link("base.desk", Ref[Desk]))


BOOK: Final = define("base.book", 1, Book).doctype
SHELF: Final = define("base.shelf", 1, Shelf).doctype
DESK: Final = define("base.desk", 1, Desk).doctype
LIBRARIAN: Final = define("base.librarian", 1, Librarian).doctype

LIVES: Final = (
    NoLifecycle(BOOK),
    NoLifecycle(SHELF),
    NoLifecycle(DESK),
    NoLifecycle(LIBRARIAN),
)
