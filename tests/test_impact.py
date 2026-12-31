"""Advisory impact and exact evidence reuse regressions."""

import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from tools import impact


def git(root: Path, *args: str) -> str:
    return impact.git(root, *args).decode().strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "synthetic@example.invalid")
    git(tmp_path, "config", "user.name", "Synthetic")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/guide.md").write_text("Guide\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "baseline")
    return tmp_path


def test_docs_only_and_untracked_source(repo: Path) -> None:
    (repo / "docs/guide.md").write_text("Updated\n")
    assert impact.inspect(repo, "HEAD").kind == "documentation"
    (repo / "new\nsource.py").write_text("pass\n")
    report = impact.inspect(repo, "HEAD")
    assert report.kind == "broad"
    assert "new\nsource.py" in report.paths


@pytest.mark.parametrize(
    "path", ["uv.lock", ".github/workflows/check.yml", "tools/check.py"]
)
def test_shared_changes_broaden(repo: Path, path: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("changed\n")
    assert impact.inspect(repo, "HEAD").kind == "broad"


def test_staged_deleted_renamed_and_executable_docs_broaden(repo: Path) -> None:
    git(repo, "mv", "docs/guide.md", "docs/renamed.md")
    assert impact.inspect(repo, "HEAD").kind == "broad"
    git(repo, "reset", "--hard", "HEAD")
    (repo / "docs/guide.md").unlink()
    assert impact.inspect(repo, "HEAD").kind == "broad"
    git(repo, "reset", "--hard", "HEAD")
    (repo / "docs/guide.md").chmod(0o755)
    assert impact.inspect(repo, "HEAD").kind == "broad"


def test_missing_base_fails_closed(repo: Path) -> None:
    with pytest.raises(ValueError, match="base"):
        impact.inspect(repo, "missing-ref")


def test_staged_source_undone_in_worktree_still_broadens(repo: Path) -> None:
    source = repo / "source.py"
    source.write_text("old\n")
    git(repo, "add", "source.py")
    git(repo, "commit", "-qm", "source")
    source.write_text("new\n")
    git(repo, "add", "source.py")
    source.write_text("old\n")
    assert impact.inspect(repo, "HEAD").kind == "broad"


def test_untracked_recreation_cannot_hide_staged_deletion(repo: Path) -> None:
    git(repo, "rm", "docs/guide.md")
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs/guide.md").write_text("recreated prose")
    assert impact.inspect(repo, "HEAD").kind == "broad"


def test_staged_executable_docs_cannot_hide_behind_unstaged_prose(repo: Path) -> None:
    guide = repo / "docs/guide.md"
    guide.write_text("```python\npass\n```\n")
    git(repo, "add", "docs/guide.md")
    guide.write_text("Only prose now\n")
    assert impact.inspect(repo, "HEAD").kind == "broad"


@pytest.mark.parametrize("body", ["```python\npass\n```", "#!/bin/sh", ">>> example()"])
def test_executable_documentation_broadens(repo: Path, body: str) -> None:
    (repo / "docs/guide.md").write_text(body)
    assert impact.inspect(repo, "HEAD").kind == "broad"


def test_committed_changes_and_untracked_docs(repo: Path) -> None:
    base = git(repo, "rev-parse", "HEAD")
    (repo / "docs/guide.md").write_text("new\n")
    git(repo, "commit", "-qam", "guide")
    (repo / "docs/new\tguide.md").write_text("plain prose")
    report = impact.inspect(repo, base)
    assert report.kind == "documentation"
    assert report.paths == ("docs/guide.md", "docs/new\tguide.md")


def test_malformed_raw_diff_refused() -> None:
    with pytest.raises(ValueError, match="Malformed Git"):
        impact.raw_changes(b"missing-nul")


def test_duplicate_json_fields_refused() -> None:
    with pytest.raises(ValueError, match="Duplicate"):
        json.loads(
            '{"dirty": true, "dirty": false}', object_pairs_hook=impact.unique_object
        )


def identity() -> impact.Identity:
    return impact.Identity(
        revision="a" * 40,
        base="b" * 40,
        lock="c" * 64,
        tool="d" * 64,
        environment="e" * 64,
        python="3.12.9",
        cases=("case-one",),
        artifacts=("f" * 64,),
        configuration="1" * 64,
        guarantee="G4",
        scope="component",
    )


def test_exact_evidence_is_only_a_review_candidate() -> None:
    expected = identity()
    evidence = impact.Evidence(expected, complete=True, passed=True)
    assert impact.compare(expected, evidence, trusted=True) == ()
    assert impact.compare(expected, evidence, trusted=False)
    assert impact.compare(expected, replace(evidence, dirty=True), trusted=True)
    assert impact.compare(expected, replace(evidence, complete=False), trusted=True)
    assert impact.compare(expected, replace(evidence, passed=False), trusted=True)


@pytest.mark.parametrize("field", list(impact.Identity.__dataclass_fields__))
def test_every_identity_mismatch_is_rejected(field: str) -> None:
    expected = identity()
    value = getattr(expected, field)
    changed = ("different",) if isinstance(value, tuple) else "different"
    evidence = impact.Evidence(
        replace(expected, **{field: changed}), complete=True, passed=True
    )
    assert impact.compare(expected, evidence, trusted=True)


def test_missing_identity_and_nonboolean_outcome_are_refused() -> None:
    with pytest.raises(ValueError, match="missing"):
        impact.read_identity({})
    with pytest.raises(ValueError, match="booleans"):
        impact.read_evidence(
            {
                "identity": asdict(identity()),
                "complete": "false",
                "passed": True,
                "dirty": False,
            }
        )
    invalid = replace(identity(), lock="", cases=())
    assert impact.compare(
        invalid, impact.Evidence(invalid, complete=True, passed=True), trusted=True
    )


def test_cli_recommendation_and_missing_base(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "docs/guide.md").write_text("updated")
    assert impact.main(["recommend", "--base", "HEAD", "--root", str(repo)]) == 0
    assert "documentation" in capsys.readouterr().out
    assert impact.main(["recommend", "--base", "missing", "--root", str(repo)]) == 1
    assert "broaden" in capsys.readouterr().err


def test_cli_evidence_requires_trusted_exact_clean_candidate(
    repo: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    revision = git(repo, "rev-parse", "HEAD")
    expected = replace(identity(), revision=revision, base=revision)
    expected_file = tmp_path.parent / (tmp_path.name + "-expected.json")
    evidence_file = tmp_path.parent / (tmp_path.name + "-evidence.json")
    expected_file.write_text(json.dumps(asdict(expected)))
    evidence_file.write_text(
        json.dumps(asdict(impact.Evidence(expected, complete=True, passed=True)))
    )
    digest = hashlib.sha256(evidence_file.read_bytes()).hexdigest()
    args = [
        "compare",
        str(expected_file),
        str(evidence_file),
        "--root",
        str(repo),
        "--trusted-evidence-sha256",
        digest,
    ]
    assert impact.main(args) == 0
    assert "reviewer candidate only" in capsys.readouterr().out
    assert impact.main([*args[:-1], "0" * 64]) == 1
    assert "untrusted" in capsys.readouterr().out
    (repo / "untracked.py").write_text("pass")
    assert impact.main(args) == 1
    assert "dirty" in capsys.readouterr().out
    expected_file.unlink()
    evidence_file.unlink()
