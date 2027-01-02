"""What this author says about ownership, order, trees and ways back (K07b)."""

from typing import Final

from dotmac_core.structure import Owned, Reverse, Structure

from outside_catalogue.base import SHELF
from outside_catalogue.base.restore import WORKSHOP
from outside_catalogue.stock import ITEM, Item

STRUCTURES: Final[tuple[Structure, ...]] = (
    Owned(ITEM, by=Item.book, order=Item.position),
    Reverse(SHELF, "items", ITEM, by=Item.shelf),
    Reverse(WORKSHOP, "mending", ITEM, by=Item.mended_by),
)
