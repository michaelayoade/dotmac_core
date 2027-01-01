"""What this author says about ownership, order, trees and ways back (K07b)."""

from typing import Final

from dotmac_core.structure import Owned, Reverse, Structure

from outside_catalogue.library import BOOK
from outside_catalogue.library.restore import WORKSHOP
from outside_catalogue.stock import COPY, Copy

STRUCTURES: Final[tuple[Structure, ...]] = (
    Owned(COPY, by=Copy.book, order=Copy.position),
    Reverse(BOOK, "records", COPY, by=Copy.book),
    Reverse(WORKSHOP, "copies", COPY, by=Copy.mended_by),
)
