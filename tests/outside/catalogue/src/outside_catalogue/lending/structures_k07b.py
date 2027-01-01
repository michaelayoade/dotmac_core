"""NOT RUN. Written from docs/K07b-structure.md alone; its module isn't joined yet."""

from typing import Final

from dotmac_core.structure import Reverse, Structure

from outside_catalogue.lending import LOAN, Loan
from outside_catalogue.library import BOOK

# The same plain name as the other author's: the whole names differ.
STRUCTURES: Final[tuple[Structure, ...]] = (
    Reverse(BOOK, "records", LOAN, by=Loan.book),
)
