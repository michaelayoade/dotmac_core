"""First author: what the library owns. Knows nothing of lending."""

from typing import Final

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import NoLifecycle
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


# Copy comes first on purpose: both of its targets are declared further down.
class Copy(Record):
    """One physical copy. The copies of a book stand in an order."""

    book: Declared[Ref["Book"]] = field(Link("stock.book", Ref["Book"]))
    shelf: Declared[Ref["Shelf"] | None] = field(
        Nullable(Link("stock.shelf", Ref["Shelf"])), default=None
    )
    position: Declared[int] = field(IntegerField(minimum=1))


class Shelf(Record):
    """A shelf stands in a room, a room in a floor: a tree."""

    label: Declared[str] = field(TextField(max_length=20))
    parent: Declared[Ref["Shelf"] | None] = field(
        Nullable(Link("stock.shelf", Ref["Shelf"])), default=None
    )


class Book(Record):
    title: Declared[str] = field(TextField(max_length=80))
    pages: Declared[int] = field(IntegerField(minimum=1, maximum=5000))


COPY: Final = define("stock.copy", 1, Copy).doctype
SHELF: Final = define("stock.shelf", 1, Shelf).doctype
BOOK: Final = define("stock.book", 1, Book).doctype

OWNER: Final = Owner("stock", (COPY, SHELF, BOOK))

LIVES: Final = (NoLifecycle(BOOK), NoLifecycle(SHELF), NoLifecycle(COPY))
