"""The first author also names a feature that nobody here has: only its key is known."""

from typing import Final

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref


class Listing(Record):
    stall: Declared[Ref[Record] | None] = field(
        Nullable(Link("market.stall", Ref[Record])), default=None
    )


LISTING: Final = define("stock.listing", 1, Listing).doctype
