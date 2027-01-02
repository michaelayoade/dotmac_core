"""First author: the physical items. Knows the base, knows nothing of lending."""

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

from outside_catalogue.base import Book, Shelf
from outside_catalogue.base.restore import Workshop


class Item(Record):
    """One physical item. The items of a book stand in an order."""

    book: Declared[Ref[Book]] = field(Link("base.book", Ref[Book]))
    shelf: Declared[Ref[Shelf] | None] = field(
        Nullable(Link("base.shelf", Ref[Shelf])), default=None
    )
    mended_by: Declared[Ref[Workshop] | None] = field(
        Nullable(Link("restore.workshop", Ref[Workshop])), default=None
    )
    position: Declared[int] = field(IntegerField(minimum=1))


ITEM: Final = define("stock.item", 1, Item).doctype
OWNER: Final = Owner("stock", (ITEM,))
LIVES: Final = (NoLifecycle(ITEM),)
