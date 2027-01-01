"""A link declared as one class and written as another: refused twice over."""

from dotmac_core.declared import Declared, field
from dotmac_core.link import Link
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref

from outside_catalogue import stock


class Label(Record):
    book: Declared[Ref[stock.Book]] = field(Link("stock.shelf", Ref[stock.Shelf]))  # refused: K07a
