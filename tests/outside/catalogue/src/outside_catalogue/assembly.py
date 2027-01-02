"""The application: the only code that knows the base and both modules."""

from typing import Final

from dotmac_core.doctype import define
from dotmac_core.lifecycle import Life
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import schema_of

from outside_catalogue import base, lending, stock
from outside_catalogue.base import restore

BOOK_SCHEMA: Final = schema_of(base.Book).extended(
    "lending", schema_of(lending.BookRules)
)
FULL_BOOK: Final = define("base.book", 1, base.Book, schema=BOOK_SCHEMA).doctype

BASE: Final = Owner("base", (FULL_BOOK, base.SHELF, base.DESK, base.LIBRARIAN))
OWNERS: Final = (BASE, stock.OWNER, lending.OWNER, restore.OWNER)
HERE: Final = Registry(OWNERS)
LIVES: Final[tuple[Life, ...]] = (
    *base.LIVES,
    *restore.LIVES,
    *stock.LIVES,
    *lending.LIVES,
)
