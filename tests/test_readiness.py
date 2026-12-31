"""Readiness is a review aid, never permission inferred from prose."""

from pathlib import Path

import pytest

from tools import readiness

ACCEPTED = "[Accepted](evidence/K06a.md)"
REOPENED = "Reopened, [D-001](DEFECTS.md), before [accepted](evidence/K06a.md)"
PROOF = """# K06a · Evidence
| Accepted candidate | `abc1234` |
| Builder / independent reviewer | First / Second |
| Decision | accepted locally |
"""
QUEUE = f"""| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K06a | K05 | first | good | bad | {ACCEPTED} |
| K06b | K06a | next | good | bad | Open, design accepted `def5678` |
| K19e | K06b | last | good | bad | Open |
"""


def workspace(tmp_path: Path, queue: str = QUEUE) -> Path:
    plan = tmp_path / "docs/kernel-plan"
    (plan / "evidence").mkdir(parents=True)
    (plan / "WORK.md").write_text(queue)
    (plan / "DEFECTS.md").write_text(
        "| D-001 | row | test | rule | gap | yes | agent | case | open |"
    )
    (plan / "evidence/K06a.md").write_text(PROOF)
    for page in ("README.md", "ROADMAP.md"):
        (tmp_path / page).write_text("[Queue](docs/kernel-plan/WORK.md)")
    return tmp_path


def test_open_pinned_contract_is_only_a_review_shortlist(tmp_path: Path) -> None:
    result = readiness.report(workspace(tmp_path))
    assert "Queue state: Open" in result
    assert "Accepted design references: def5678" in result
    assert "Coordinator review shortlist: K06b" in result
    assert "contract-provisional: not authorised by this report" in result
    assert "Evidence and explicit assignment are required before any start" in result
    assert "integration: not verified by this report" in result
    assert "acceptance: recorded state only" in result


def test_design_reference_is_only_read_from_current_state_cell(tmp_path: Path) -> None:
    queue = QUEUE.replace("next |", "design accepted `abc1234` |").replace(
        "Open, design accepted `def5678`", "Open"
    )
    result = readiness.report(workspace(tmp_path, queue))
    assert "Coordinator review shortlist: none" in result
    assert "Accepted design references: none" in result


def test_pin_accepted_amendment_with_original_design(tmp_path: Path) -> None:
    queue = QUEUE.replace(
        "design accepted `def5678`",
        "design accepted `def5678` (DEC-010), amendment `ea29a00` accepted (DEC-020)",
    )
    result = readiness.report(workspace(tmp_path, queue))
    assert "Accepted design references: def5678, ea29a00\n" in result


def test_wording_revision_is_not_invented_as_an_accepted_design(tmp_path: Path) -> None:
    queue = QUEUE.replace(
        "design accepted `def5678`",
        "design accepted `def5678` ([DEC-001](../engineering/DECISIONS.md)), "
        "wording `aaa1111`, `work/specs`",
    )
    result = readiness.report(workspace(tmp_path, queue), "K06b")
    assert "Accepted design references: def5678\n" in result
    assert "Coordinator review shortlist: K06b" in result


@pytest.mark.parametrize(
    "detail",
    [
        "Open, draft `def5678`",
        "Open, design not accepted `def5678`",
        "Open, previously design accepted `def5678`",
        "Open, proposed design accepted `def5678`",
        "Open, design accepted pending review `def5678`",
        "Open, design accepted `not-a-revision`",
        "Open, before [accepted](evidence/K06a.md)",
        "Open, design accepted `def5678`, withdrawn",
        "Open, design accepted `def5678`, amendment `ea29a00` under review",
    ],
)
def test_misleading_or_historical_text_does_not_offer_a_contract(
    tmp_path: Path, detail: str
) -> None:
    queue = QUEUE.replace("Open, design accepted `def5678`", detail)
    result = readiness.report(workspace(tmp_path, queue))
    assert "Coordinator review shortlist: none" in result
    assert "Accepted design references: none" in result


def test_transitive_hold_requires_provisional_scoping_review(tmp_path: Path) -> None:
    root = workspace(tmp_path, QUEUE.replace(ACCEPTED, REOPENED))
    result = readiness.report(root, "K19e")
    assert "K06a (Reopened)" in result
    assert "K06b (Open)" in result
    contract = readiness.report(root, "K06b")
    assert (
        "scope independent provisional work under the coordinator after QA" in contract
    )
    assert "Upstream holds block integration and acceptance" in contract
    assert "contract-provisional: not authorised by this report" in contract
    assert "qualification or release" in contract


@pytest.mark.parametrize("state", ["Assigned", "Review", "Red", "Blocked"])
def test_occupied_rows_are_never_shortlisted(tmp_path: Path, state: str) -> None:
    queue = QUEUE.replace("Open, design accepted", f"{state}, design accepted")
    result = readiness.report(workspace(tmp_path, queue), "K06b")
    assert "Coordinator review shortlist: none" in result
    assert "do not assign a second worker" in result


def test_accepted_row_with_reopened_ancestor_needs_impact_review(
    tmp_path: Path,
) -> None:
    queue = QUEUE.replace(ACCEPTED, REOPENED).replace(
        "Open, design accepted `def5678`", ACCEPTED.replace("K06a", "K06b")
    )
    root = workspace(tmp_path, queue)
    (root / "docs/kernel-plan/evidence/K06b.md").write_text(
        PROOF.replace("K06a", "K06b")
    )
    result = readiness.report(root, "K06b")
    assert "Queue state: Accepted" in result
    assert "Acceptance reliance needs impact review" in result
    assert "K06a (Reopened)" in result


@pytest.mark.parametrize(
    ("before", "after", "reason"),
    [
        ("K06b | K06a", "K06b | K19e", "cycle"),
        ("K06b | K06a", "K06b | K99", "unknown prerequisite"),
        ("K06b | K06a", "K06a | K06a", "duplicate"),
        ("K19e | K06b", "K19e | K05", "disconnected"),
        ("| next |", "|", "malformed"),
    ],
)
def test_invalid_sources_fail_closed(
    tmp_path: Path, before: str, after: str, reason: str
) -> None:
    root = workspace(tmp_path, QUEUE.replace(before, after))
    with pytest.raises(ValueError, match=reason):
        readiness.report(root)


def test_cli_root_selection_unknown_row_and_unreadable_sources(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = workspace(tmp_path)
    assert readiness.main(["--root", str(root), "K06b"]) == 0
    result = capsys.readouterr()
    assert "K06b" in result.out
    assert "Queue state: Accepted" not in result.out
    assert readiness.main(["--root", str(root), "K99"]) == 1
    assert "unknown row" in capsys.readouterr().err
    (root / "docs/kernel-plan/WORK.md").unlink()
    assert readiness.main(["--root", str(root)]) == 1
    assert "Readiness report failed" in capsys.readouterr().err
