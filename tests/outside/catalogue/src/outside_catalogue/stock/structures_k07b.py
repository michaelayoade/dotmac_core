"""NOT RUN. Written from docs/K07b-structure.md alone; its module isn't joined yet.

What the first author says about his own kinds: ownership, order, tree, ways back.
"""

from typing import Final

from dotmac_core.structure import Owned, Reverse, Structure, Tree

from outside_catalogue.stock import BOOK, COPY, SHELF, Copy, Shelf

STRUCTURES: Final[tuple[Structure, ...]] = (
    Owned(COPY, by=Copy.book, order=Copy.position),
    Tree(SHELF, by=Shelf.parent),
    Reverse(BOOK, "copies", COPY, by=Copy.book),
    Reverse(SHELF, "holds", COPY, by=Copy.shelf),
)
