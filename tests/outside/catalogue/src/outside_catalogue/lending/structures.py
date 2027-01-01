"""What this author says about ownership, order, trees and ways back (K07b)."""

from typing import Final

from dotmac_core.structure import Reverse, Structure

from outside_catalogue.lending import LOAN, Loan
from outside_catalogue.base import SHELF

# The same plain name as the other author's: the whole names differ.
STRUCTURES: Final[tuple[Structure, ...]] = (
    Reverse(SHELF, "items", LOAN, by=Loan.shelf),
)
