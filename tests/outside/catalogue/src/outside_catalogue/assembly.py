"""The application: the only code that knows the base and both modules."""

from typing import Final

from dotmac_core.doctype import define
from dotmac_core.lifecycle import Life
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import schema_of

from outside_catalogue import lending, library, stock
from outside_catalogue.library import restore

BOOK_SCHEMA: Final = schema_of(library.Book).extended(
    "lending", schema_of(lending.BookRules)
)
FULL_BOOK: Final = define("library.book", 1, library.Book, schema=BOOK_SCHEMA).doctype

LIBRARY: Final = Owner(
    "library", (FULL_BOOK, library.PLACE, library.DESK, library.LIBRARIAN)
)
OWNERS: Final = (LIBRARY, stock.OWNER, lending.OWNER, restore.OWNER)
HERE: Final = Registry(OWNERS)
LIVES: Final[tuple[Life, ...]] = (*library.LIVES, *stock.LIVES, *lending.LIVES)
