"""Negative controls for the queue and evidence checks."""

from pathlib import Path

import pytest

from tools import assurance

ACCEPTED = "[Accepted](evidence/K06a.md)"
REOPENED = "Reopened, [D-001](DEFECTS.md), formerly [accepted](evidence/K06a.md)"
PROOF = """# K06a · Evidence

| Accepted candidate | `abc1234` |
| Builder / independent reviewer | First / Second |
| Decision | accepted locally |
"""
LINK = "[Queue](docs/kernel-plan/WORK.md)"
QUEUE = f"""| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K06a | K05 | one | good | bad | {ACCEPTED} |
| K06b | K06a | two | good | bad | Open |
| K19e | K06b | end | good | bad | Open |
"""


def make_workspace(tmp_path: Path) -> Path:
    plan = tmp_path / "docs/kernel-plan"
    (plan / "evidence").mkdir(parents=True)
    (plan / "evidence/K06a.md").write_text(PROOF)
    (plan / "WORK.md").write_text(QUEUE)
    (plan / "DEFECTS.md").write_text(
        "| D-001 | row | test | rule | gap | yes | agent | case | open |"
    )
    (tmp_path / "ROADMAP.md").write_text(LINK)
    (tmp_path / "README.md").write_text(LINK)
    return tmp_path


def test_eligible_and_impact(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    summary = assurance.report(workspace)
    assert "Accepted 1" in summary
    assert "Eligible by prerequisites: K06b" in summary
    assert "K06a: Accepted" in summary
    assert "Downstream: K06b, K19e" in summary


def test_live_k17a_requires_k12a() -> None:
    rows = assurance.check_sources(assurance.ROOT)
    assert "K12a" in rows["K17a"].after


def test_historical_acceptance_is_not_current(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "docs/kernel-plan/WORK.md").write_text(
        QUEUE.replace(ACCEPTED, REOPENED)
    )
    summary = assurance.report(workspace)
    assert "Accepted 0" in summary
    assert "Reopened 1" in summary
    assert "Eligible by prerequisites: none" in summary


def test_accepted_dependent_does_not_clear_a_reopened_ancestor(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    plan = workspace / "docs/kernel-plan"
    (plan / "evidence/K06b.md").write_text(PROOF.replace("K06a", "K06b"))
    queue = QUEUE.replace(ACCEPTED, REOPENED).replace(
        "Open", ACCEPTED.replace("K06a", "K06b"), 1
    )
    (plan / "WORK.md").write_text(queue)
    summary = assurance.report(workspace)
    assert "K06b: Accepted" in summary
    assert "Eligible by prerequisites: none" in summary
    assert "Unresolved prerequisites: K06a" in summary


@pytest.mark.parametrize(
    ("before", "after", "reason"),
    [
        ("K06b | K06a", "K06a | K06a", "duplicate"),
        ("K06b | K06a", "K06b | K99", "unknown prerequisite"),
        ("K06b | K06a", "K06b | K19e", "cycle"),
        ("K19e | K06b", "K19e | K06a", "disconnected"),
        ("K19e |", "K19d |", "K19e"),
        ("| two |", "|", "malformed"),
        ("| bad |", "|  |", "malformed"),
        ("Open", "Complete", "state"),
        (ACCEPTED, "Accepted", "evidence"),
        (ACCEPTED, ACCEPTED.replace("K06a", "K06b"), "evidence"),
        (ACCEPTED, REOPENED.replace("D-001", "D-002"), "defect"),
        (ACCEPTED, "Reopened", "defect"),
    ],
)
def test_bad_queue(tmp_path: Path, before: str, after: str, reason: str) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "docs/kernel-plan/WORK.md").write_text(QUEUE.replace(before, after))
    with pytest.raises(ValueError, match=reason):
        assurance.report(workspace)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("K06a", "K06b"),
        ("accepted locally", "not accepted"),
        ("abc1234", "unknown"),
        ("First / Second", ""),
    ],
)
def test_unusable_evidence(tmp_path: Path, before: str, after: str) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "docs/kernel-plan/evidence/K06a.md").write_text(
        PROOF.replace(before, after)
    )
    with pytest.raises(ValueError, match="evidence"):
        assurance.report(workspace)


def test_missing_evidence(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "docs/kernel-plan/evidence/K06a.md").unlink()
    with pytest.raises(FileNotFoundError):
        assurance.report(workspace)


def test_parallel_ledger(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "README.md").write_text(LINK + "\n| K06 | example | accepted |")
    with pytest.raises(ValueError, match="ledger"):
        assurance.report(workspace)


def test_roadmap_without_live_queue(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "ROADMAP.md").write_text("no links")
    with pytest.raises(ValueError, match="ROADMAP"):
        assurance.report(workspace)


def test_a_current_acceptance_cannot_supersede_an_active_hold(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    with (workspace / "docs/kernel-plan/DEFECTS.md").open("a") as target:
        target.write("\nHold D-001: K06a\n")
    with pytest.raises(ValueError, match="contradicts defect hold"):
        assurance.report(workspace)


def test_cli_refuses_unreadable_or_invalid_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace = make_workspace(tmp_path)
    monkeypatch.setattr(assurance, "ROOT", workspace)
    assert assurance.main() == 0
    (workspace / "docs/kernel-plan/WORK.md").write_text("empty queue")
    assert assurance.main() == 1
    assert "missing final K19e" in capsys.readouterr().err


def test_reference_table_has_no_verdict(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    (workspace / "README.md").write_text(LINK + "\n| K06 | DocTypes | example |")
    assert "Accepted 1" in assurance.report(workspace)


@pytest.mark.parametrize("mode", ["duplicate", "extra cell"])
def test_reject_corrupt_defect_rows(tmp_path: Path, mode: str) -> None:
    workspace = make_workspace(tmp_path)
    path = workspace / "docs/kernel-plan/DEFECTS.md"
    item = path.read_text()
    path.write_text(item + "\n" + item if mode == "duplicate" else item + " |")
    with pytest.raises(ValueError, match="defect"):
        assurance.report(workspace)


def test_acknowledge_a_valid_defect_hold(tmp_path: Path) -> None:
    workspace = make_workspace(tmp_path)
    plan = workspace / "docs/kernel-plan"
    (plan / "WORK.md").write_text(QUEUE.replace(ACCEPTED, REOPENED))
    with (plan / "DEFECTS.md").open("a") as target:
        target.write("\nHold D-001: K06a\n")
    assert "Reopened 1" in assurance.report(workspace)
