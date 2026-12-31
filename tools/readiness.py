"""Report queue readiness without granting permission."""

import argparse
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

from tools import assurance

if TYPE_CHECKING:
    from collections.abc import Callable

ROOT = Path(__file__).resolve().parents[1]
DESIGN = re.compile(r"^[^,]+, design accepted `([a-f0-9]{7,40})`(?=$|[, (])")
AMENDMENT = re.compile(r", amendment `([a-f0-9]{7,40})` accepted(?=$|[, (])")
UNCERTAIN = re.compile(
    r"\b(?:withdrawn|superseded|draft|rejected|pending|historical|obsolete)\b"
    r"|\b(?:not|no longer) (?:accepted|approved|current)\b",
    re.IGNORECASE,
)


class Arguments(argparse.Namespace):
    """Typed destinations filled by the argument parser."""

    root: Path
    row: str | None


def design_references(row: assurance.Entry) -> tuple[str, ...]:
    """Read only an explicit pinned design acceptance in the current state cell.

    Unrecognised or qualified wording needs a person to reconcile it. References
    are candidates for review, not a finding that the design is still applicable.
    """
    if UNCERTAIN.search(row.detail):
        return ()
    match = DESIGN.match(row.detail)
    # One group in the pattern: each find is its text.
    find: Callable[[str], list[str]] = AMENDMENT.findall
    amendments = find(row.detail)
    if not match or len(amendments) != row.detail.lower().count("amendment"):
        return ()
    return (cast("str", match[1]), *amendments)


def describe(
    row: assurance.Entry, rows: dict[str, assurance.Entry], before: set[str]
) -> list[str]:
    """Keep recorded acceptance separate from unresolved ancestor guarantees."""
    unmet = sorted(
        name
        for name in before
        if name != assurance.BASE and rows[name].state != "Accepted"
    )
    references = design_references(row)
    lines = [
        f"{row.name}",
        f"  Queue state: {row.state}",
        f"  Recorded detail: {row.detail}",
        "  Accepted design references: " + (", ".join(references) or "none"),
        "  Outstanding transitive prerequisites: "
        + (", ".join(f"{name} ({rows[name].state})" for name in unmet) or "none"),
        "  design: review evidence and current contract before assignment",
        "  contract-provisional: not authorised by this report",
        "  integration: not verified by this report",
        "  acceptance: recorded state only, independently verify required proof",
    ]
    if unmet and row.state == "Open" and references:
        lines.append(
            "  Review needed: scope independent provisional work under the "
            "coordinator after QA; evidence and explicit assignment still required"
        )
        lines.append("  Upstream holds block integration and acceptance")
    elif unmet:
        lines.append(
            "  Review needed: reconcile prerequisite holds and containment "
            "with the coordinator before dependent work"
        )
        lines.append("  Upstream holds block integration and acceptance")
    else:
        lines.append("  Review needed: verify contract, evidence and assignment scope")
    if row.state == "Accepted" and unmet:
        lines.append(
            "  Acceptance reliance needs impact review of unresolved ancestors"
        )
    if row.state in {"Assigned", "Review", "Red", "Blocked"}:
        lines.append("  Active ownership caution: do not assign a second worker")
    else:
        lines.append(
            "  Ownership unverified: check active branches and existing owners"
        )
    return lines


def report(root: Path, name: str | None = None) -> str:
    """Summarise one row or the entire checked queue."""
    rows = assurance.check_sources(root)
    before = assurance.ancestors(rows)
    if name is not None and name not in rows:
        message = f"unknown row {name}"
        raise ValueError(message)
    selected = [rows[name]] if name is not None else list(rows.values())
    shortlist = [
        row.name for row in selected if row.state == "Open" and design_references(row)
    ]
    lines = [
        f"Readiness review from {root.resolve() / 'docs/kernel-plan/WORK.md'}",
        "Evidence and explicit assignment are required before any start.",
        (
            "This report grants no provisional work, actual integration, "
            "qualification or release."
        ),
    ]
    for row in selected:
        lines.extend(describe(row, rows, before[row.name]))
    lines.append("Coordinator review shortlist: " + (", ".join(shortlist) or "none"))
    lines.append(
        "Shortlist means open pinned contracts to review, never dispatch permission. "
        "Drafts are not permission. Confirm active ownership and current evidence."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the read-only report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="queue checkout root")
    parser.add_argument("row", nargs="?", help="one Kernel row, or all rows if omitted")
    arguments = Arguments()
    parser.parse_args(argv, namespace=arguments)
    try:
        print(report(arguments.root, arguments.row))
    except (ValueError, OSError) as error:
        print(f"Readiness report failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
