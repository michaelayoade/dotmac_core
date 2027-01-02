"""What this author says about ownership, order, trees and ways back (K07b)."""

from typing import Final

from dotmac_core.structure import Structure, Tree

from outside_catalogue.base import SHELF, Shelf

STRUCTURES: Final[tuple[Structure, ...]] = (Tree(SHELF, by=Shelf.parent),)
