"""A claim of the first author that is wrong only beside the second's: who owns an item.

Each side is right by itself. It names the other's type by its key, which is all it knows.
"""

from typing import Final

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref


class BoxedItem(Record):
    box: Declared[Ref[Record]] = field(Link("lending.box", Ref[Record]))
    position: Declared[int] = field(IntegerField(minimum=1))


ITEM: Final = define("stock.item", 1, BoxedItem).doctype
