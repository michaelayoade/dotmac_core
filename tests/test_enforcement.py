"""The checks themselves: each wrong example must be refused, for its reason."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import architecture  # noqa: E402

REFUSED = sorted((ROOT / "tests" / "refused").glob("*.py"))
PROJECT = (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def _expected(tool: str) -> dict[str, list[str]]:
    """File name: the reasons its first lines say that this tool gives."""
    said = {
        path.name: [
            line.removeprefix(f"# {tool}: ")
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith(f"# {tool}: ")
        ]
        for path in REFUSED
    }
    return {name: reasons for name, reasons in said.items() if reasons}


def _run(*command: str) -> str:
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-m", *command, *map(str, REFUSED)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1, done.stdout + done.stderr
    return done.stdout


def _missed(tool: str, lines: list[str]) -> list[str]:
    return [
        f"{name}: {reason}"
        for name, reasons in _expected(tool).items()
        for reason in reasons
        if not any(f"{name}:" in line and reason in line for line in lines)
    ]


def test_every_example_names_its_refusal() -> None:
    named = {n for t in ("mypy", "pyright", "architecture") for n in _expected(t)}
    assert named == {path.name for path in REFUSED}


def test_mypy_refuses() -> None:
    assert _missed("mypy", _run("mypy", "--no-incremental").splitlines()) == []


def test_pyright_refuses() -> None:
    said = json.loads(_run("pyright", "--outputjson"))["generalDiagnostics"]
    lines = [f"{Path(d['file']).name}: {d.get('rule', '')}" for d in said]
    assert _missed("pyright", lines) == []


@pytest.mark.parametrize("name", _expected("architecture"))
def test_architecture_refuses(name: str) -> None:
    path = ROOT / "tests" / "refused" / name
    found = architecture.refusals(path, "dotmac_core")
    for reason in _expected("architecture")[name]:
        assert any(reason in line for line in found), found


def test_an_unlisted_module_is_refused() -> None:
    assert architecture.refusals(REFUSED[0], "dotmac_core.invoice")


def test_the_project_file_is_accepted_as_it_is() -> None:
    assert architecture.setting_refusals(PROJECT) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("strict = true", "strict = false"),
        ("disallow_any_expr = true", ""),
        ('typeCheckingMode = "strict"', 'typeCheckingMode = "basic"'),
        ("enableTypeIgnoreComments = false", ""),
        ("dependencies = []", 'dependencies = ["fastapi"]'),
        ("fail_under = 100", "fail_under = 90"),
        ("show_missing = true", 'exclude_also = ["raise"]'),
        ("[tool.pyright]", "[[tool.mypy.overrides]]\n[tool.pyright]"),
    ],
)
def test_a_weaker_project_file_is_refused(old: str, new: str) -> None:
    assert old in PROJECT
    assert architecture.setting_refusals(PROJECT.replace(old, new, 1))
