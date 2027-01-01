"""What this author says about ownership, order, trees and ways back (K07b)."""

from typing import Final

from dotmac_core.structure import Structure, Tree

from outside_catalogue.library import PLACE, Place

STRUCTURES: Final[tuple[Structure, ...]] = (Tree(PLACE, by=Place.parent),)
