"""The checks themselves: each wrong example must be refused, for its reason."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import architecture  # noqa: E402

REFUSED = sorted((ROOT / "tests" / "refused").glob("*.py"))
PROJECT = (ROOT / "pyproject.toml").read_text(encoding="utf-8")


type Refusal = tuple[str, int, str]


def _expected(tool: str) -> set[Refusal]:
    """File, line and exact code, as each wrong line says of itself."""
    return {
        (path.name, number, code)
        for path in REFUSED
        for number, line in enumerate(path.read_text("utf-8").splitlines(), 1)
        for code in re.findall(rf"expect-{tool}: ([\w-]+)", line)
    }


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


def _for_types(found: set[Refusal]) -> set[Refusal]:
    """Leave out the examples that only the architecture check judges."""
    return {one for one in found if one[0] not in ARCHITECTURE}


def _architecture_reason(path: Path) -> str:
    first = path.read_text("utf-8").splitlines()[0]
    return first.partition("# expect-architecture: ")[2]


ARCHITECTURE = {p.name: _architecture_reason(p) for p in REFUSED}
ARCHITECTURE = {name: reason for name, reason in ARCHITECTURE.items() if reason}


def test_every_example_names_its_refusal() -> None:
    named = {one[0] for tool in ("mypy", "pyright") for one in _expected(tool)}
    assert named | set(ARCHITECTURE) == {path.name for path in REFUSED}


def test_mypy_refuses_exactly_these() -> None:
    said = map(json.loads, _run("mypy", "--no-incremental", "-O", "json").splitlines())
    found = {(Path(d["file"]).name, d["line"], d["code"]) for d in said}
    assert _for_types(found) == _expected("mypy")


def test_pyright_refuses_exactly_these() -> None:
    said = json.loads(_run("pyright", "--outputjson"))["generalDiagnostics"]
    found = {
        (Path(d["file"]).name, d["range"]["start"]["line"] + 1, d["rule"]) for d in said
    }
    assert _for_types(found) == _expected("pyright")


@pytest.mark.parametrize("name", ARCHITECTURE)
def test_architecture_refuses(name: str) -> None:
    found = architecture.refusals(ROOT / "tests" / "refused" / name, "dotmac_core")
    assert any(ARCHITECTURE[name] in line for line in found), found


@pytest.mark.parametrize("name", architecture.OTHER_SETTINGS)
def test_a_second_settings_file_is_refused(name: str, tmp_path: Path) -> None:
    assert architecture.settings_beside(tmp_path) == []
    (tmp_path / name).touch()
    assert architecture.settings_beside(tmp_path) == [name]


def test_an_unlisted_module_is_refused() -> None:
    assert architecture.refusals(REFUSED[0], "dotmac_core.invoice")


def test_an_innocent_word_is_no_suppression(tmp_path: Path) -> None:
    path = tmp_path / "plain.py"
    path.write_text("value = 1  # a pragmatic choice\n", "utf-8")
    assert architecture.refusals(path, "dotmac_core") == []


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
        ("branch = true", "branch = false"),
        ("branch = true", 'branch = true\nomit = ["*/text_field.py"]'),
        ("exclude_lines = []", ""),
        ("fail_under = 100", "fail_under = 90"),
        ("show_missing = true", 'exclude_also = ["raise"]'),
        ("[tool.pyright]", "[[tool.mypy.overrides]]\n[tool.pyright]"),
    ],
)
def test_a_weaker_project_file_is_refused(old: str, new: str) -> None:
    assert old in PROJECT
    assert architecture.setting_refusals(PROJECT.replace(old, new, 1))
