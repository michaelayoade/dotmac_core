"""NOT RUN. Written from docs/K07b-structure.md alone; its module isn't joined yet."""

from typing import Final

from dotmac_core.structure import Structure, Tree

from outside_catalogue.library import PLACE, Place

STRUCTURES: Final[tuple[Structure, ...]] = (Tree(PLACE, by=Place.parent),)
