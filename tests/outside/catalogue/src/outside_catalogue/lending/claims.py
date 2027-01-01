"""A claim of the second author that is wrong only beside the first's: who owns a box.

Each side is right by itself. It names the other's type by its key, which is all it knows.
"""

from typing import Final

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref


class Box(Record):
    item: Declared[Ref[Record]] = field(Link("stock.item", Ref[Record]))
    number: Declared[int] = field(IntegerField(minimum=1))


BOX: Final = define("lending.box", 1, Box).doctype
