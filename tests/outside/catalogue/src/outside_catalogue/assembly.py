"""The application: the only code that knows both authors."""

from typing import Final

from dotmac_core.doctype import AnyDocType, define
from dotmac_core.lifecycle import Life
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import schema_of

from outside_catalogue import lending, stock

COPY_SCHEMA: Final = schema_of(stock.Copy).extended(
    "lending", schema_of(lending.LoanRules)
)
FULL_COPY: Final = define("stock.copy", 1, stock.Copy, schema=COPY_SCHEMA).doctype


def _extended(owner: Owner, full: AnyDocType) -> Owner:
    """The same owner, with one of its DocTypes exchanged for its extended form."""
    return Owner(
        owner.name,
        tuple(full if one.key == full.key else one for one in owner.doctypes),
    )


STOCK: Final = _extended(stock.OWNER, FULL_COPY)
HERE: Final = Registry((STOCK, lending.OWNER))
LIVES: Final[tuple[Life, ...]] = (*stock.LIVES, *lending.LIVES)
