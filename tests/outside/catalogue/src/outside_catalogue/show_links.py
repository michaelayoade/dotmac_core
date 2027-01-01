"""K07a: links by key, and the two authors who don't know each other."""

import ast
import runpy
from pathlib import Path
from uuid import UUID

from dotmac_core.fields import Accepted, IsMissing, IsNull, Rejected, WrongType
from dotmac_core.link import Link, OnDelete, WrongTarget, link_of, may_be_null
from dotmac_core.record import record_from
from dotmac_core.schema import Record, RecordError, Refused
from dotmac_core.snapshot import Ref

from outside_catalogue import lending, stock
from outside_catalogue.assembly import FULL_COPY, HERE
from outside_catalogue.expect import NotAsExpected, expect, refused, shown, wrongly

HERE_DIR = Path(__file__).parent
OTHERWISE = HERE_DIR.parent.parent / "refused" / "link_declared_otherwise.py"


def _imports(package: str) -> set[str]:
    names: set[str] = set()
    for path in (HERE_DIR / package).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = "." * node.level + (node.module or "")
                names.update(f"{base}.{alias.name}" for alias in node.names)
    return names


def show_strangers() -> None:
    for mine, other in (("stock", "lending"), ("lending", "stock")):
        found = _imports(mine)
        expect(bool(found), True)
        expect([name for name in found if other in name or name.startswith("..")], [])
    shown("the two authors don't import each other")


def _links() -> list[tuple[str, str, str, bool]]:
    links: list[tuple[str, str, str, bool]] = []
    for doctype in HERE.doctypes:
        for member in doctype.schema.members:
            link = link_of(member)
            if link is not None:
                expect(link.on_delete, OnDelete.RESTRICT)
                links.append(
                    (doctype.key, member.key, link.target, may_be_null(member))
                )
    return links


def show_links() -> None:
    expect(
        _links(),
        [
            ("lending.loan", "borrower", "lending.member", False),
            ("lending.loan", "copy", "stock.copy", False),
            ("lending.note", "loan", "lending.loan", False),
            ("stock.copy", "book", "stock.book", False),
            ("stock.copy", "shelf", "stock.shelf", True),
            ("stock.shelf", "parent", "stock.shelf", True),
        ],
    )
    shown("every link says its target by key, and whether it may be empty")

    # Copy is declared above both of its targets, Shelf points to itself.
    for _, _, target, _ in _links():
        expect(isinstance(HERE.find(target), Accepted), True)
    quoted = link_of(stock.COPY.schema.members[0])
    named = link_of(lending.LOAN.schema.members[0])
    if quoted is None or named is None:
        raise NotAsExpected("a link was not seen as a link")
    expect(quoted.to, "Book")
    expect(named.to, lending.Member)
    shown("a target is found whether it was declared before or after the link")

    member = Ref(lending.MEMBER, UUID(int=10))
    found = HERE.find("stock.copy")
    other = HERE.find("stock.shelf")
    if not isinstance(found, Accepted) or not isinstance(other, Accepted):
        raise NotAsExpected("a DocType that is there was not found")
    copy = Ref(HERE[found.value.record].doctype, UUID(int=11))
    loan = lending.Loan(borrower=member, copy=copy)
    expect(loan.copy.target, "stock.copy")
    expect(loan.copy.expect(HERE[found.value.record].doctype), FULL_COPY)
    shown("a link to another author's kind takes a reference made from its key")

    shelf = Ref(HERE[other.value.record].doctype, UUID(int=12))
    try:
        lending.Loan(borrower=member, copy=shelf)
    except RecordError as error:
        expect(error.errors, (Refused("copy", (WrongTarget("stock.copy"),)),))
    else:
        raise NotAsExpected("a shelf was lent")
    base: dict[str, object] = {"borrower": member, "copy": copy}
    for value, fault in (
        (shelf, WrongTarget("stock.copy")),
        (None, IsNull()),
        (UUID(int=11), WrongType()),
        (member.at(lending.MEMBER, 1, lending.Member(card="A1")), WrongType()),
    ):
        expect(
            record_from(lending.Loan, {**base, "copy": value}),
            Rejected((Refused("copy", (fault,)),)),
        )
    expect(
        record_from(lending.Loan, {"borrower": member}),
        Rejected((Refused("copy", (IsMissing(),)),)),
    )
    shown("a reference to the wrong kind, null, nothing or a bare ID is a typed answer")


def show_link_refusals() -> None:
    written = Ref[stock.Book]
    for key in ("book", "stock.book.old"):
        refused(f"{key}: must be an owner and a name", lambda: Link(key, written))
    refused(
        "stock.book: must be written as Ref[...]",
        wrongly(Link, "stock.book", stock.Book),
    )
    refused(
        "stock.book: must have a supported rule for deleting",
        wrongly(Link, "stock.book", written, on_delete="restrict"),
    )
    refused(
        "book: must have its type written as "
        "Declared[dotmac_core.snapshot.Ref[outside_catalogue.stock.Shelf]]",
        lambda: runpy.run_path(str(OTHERWISE)),
    )
    refused("member: must be a Member", wrongly(link_of, "book"))
    refused("member: must be a Member", wrongly(may_be_null, Record))
    shown("a wrong link declaration is refused")
