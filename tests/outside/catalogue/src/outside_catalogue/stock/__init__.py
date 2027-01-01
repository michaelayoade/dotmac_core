"""First author: the physical copies. Knows the base, knows nothing of lending."""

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

from outside_catalogue.library import Book, Place
from outside_catalogue.library.restore import Workshop


class Copy(Record):
    """One physical copy. The copies of a book stand in an order."""

    book: Declared[Ref[Book]] = field(Link("library.book", Ref[Book]))
    place: Declared[Ref[Place] | None] = field(
        Nullable(Link("library.place", Ref[Place])), default=None
    )
    mended_by: Declared[Ref[Workshop] | None] = field(
        Nullable(Link("restore.workshop", Ref[Workshop])), default=None
    )
    position: Declared[int] = field(IntegerField(minimum=1))


COPY: Final = define("stock.copy", 1, Copy).doctype
OWNER: Final = Owner("stock", (COPY,))
LIVES: Final = (NoLifecycle(COPY),)
