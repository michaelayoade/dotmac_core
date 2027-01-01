"""NOT RUN. Written from docs/K07b-structure.md alone; its module isn't joined yet.

The second author's ownership and ways back. A way back at a copy can't be written
here: Reverse wants the DocType it ends at, and that is the other author's.
"""

from typing import Final

from dotmac_core.structure import Owned, Reverse, Structure

from outside_catalogue.lending import LOAN, MEMBER, NOTE, Loan, LoanNote

STRUCTURES: Final[tuple[Structure, ...]] = (
    Owned(NOTE, by=LoanNote.loan, order=LoanNote.number),
    Reverse(LOAN, "notes", NOTE, by=LoanNote.loan),
    Reverse(MEMBER, "loans", LOAN, by=Loan.borrower),
)
