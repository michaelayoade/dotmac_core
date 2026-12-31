"""The release check of Core 0.1 refuses a wheel that is not the one promised.

Run per candidate only, with the build tool: ``uv run --locked --group release
pytest tests/test_release.py``.
"""

import base64
import hashlib
import sys
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from outside import WrongError

import release

INFO = "dotmac_core-0.1.0.dist-info"
NAME = "dotmac_core-0.1.0-py3-none-any.whl"
TEXT = "dotmac_core/text_field.py"


@pytest.fixture(scope="session")
def good(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return release.build(tmp_path_factory.mktemp("good"))


def rewrite(
    wheel: Path, place: Path, change: Callable[[dict[str, bytes]], None]
) -> Path:
    """Make the wheel again with a change; its ``RECORD`` stays right."""
    with zipfile.ZipFile(wheel) as made:
        held = {name: made.read(name) for name in made.namelist()}
    del held[f"{INFO}/RECORD"]
    change(held)
    lines = []
    for name, data in held.items():
        said = base64.urlsafe_b64encode(hashlib.sha256(data).digest())
        lines.append(f"{name},sha256={said.rstrip(b'=').decode()},{len(data)}\n")
    held[f"{INFO}/RECORD"] = "".join([*lines, f"{INFO}/RECORD,,\n"]).encode()
    changed = place / NAME
    with zipfile.ZipFile(changed, "w") as out:
        for name, data in held.items():
            out.writestr(name, data)
    return changed


def replaced(name: str, old: str, new: str) -> Callable[[dict[str, bytes]], None]:
    def change(held: dict[str, bytes]) -> None:
        assert old.encode() in held[name]
        held[name] = held[name].replace(old.encode(), new.encode(), 1)

    return change


def one_too_many(held: dict[str, bytes]) -> None:
    held["dotmac_core/actor.py"] = b""


def one_missing(held: dict[str, bytes]) -> None:
    del held[TEXT]


REFUSED: list[tuple[str, Callable[[dict[str, bytes]], None], str]] = [
    ("too many", one_too_many, "not in the release: dotmac_core/actor.py"),
    ("missing", one_missing, f"missing: {TEXT}"),
    ("changed", replaced(TEXT, "a", "b"), f"differs from the commit: {TEXT}"),
    (
        "licence",
        replaced(f"{INFO}/licenses/LICENSE", "2026", "2027"),
        "the licence differs from LICENSE",
    ),
    (
        "dependency",
        replaced(f"{INFO}/METADATA", "Name:", "Requires-Dist: attrs\nName:"),
        "a dependency: attrs",
    ),
    (
        "version",
        replaced(f"{INFO}/METADATA", "Version: 0.1.0", "Version: 0.1.1"),
        "version 0.1.1, not 0.1.0",
    ),
    (
        "page",
        replaced(f"{INFO}/METADATA", "# dotmac-core 0.1.0", "# dotmac-core"),
        "the page in the metadata differs from release/README.md",
    ),
]


def test_the_good_one_passes_and_is_built_twice_alike(
    good: Path, tmp_path: Path
) -> None:
    assert release.judge(good, "HEAD") == []
    again = release.build(tmp_path)
    assert again.read_bytes() == good.read_bytes()
    assert again.name == NAME


@pytest.mark.parametrize(
    ("change", "said"),
    [(change, said) for _, change, said in REFUSED],
    ids=[name for name, _, _ in REFUSED],
)
def test_a_wrong_wheel_is_refused(
    good: Path, tmp_path: Path, change: Callable[[dict[str, bytes]], None], said: str
) -> None:
    assert release.judge(rewrite(good, tmp_path, change), "HEAD") == [said]


@pytest.fixture(scope="session")
def installed(good: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    return release.install(tmp_path_factory.mktemp("env"), good)


def test_the_examples_of_the_page_run_and_are_typed(
    good: Path, installed: Path, tmp_path: Path
) -> None:
    release.examples(installed, release.page_of(good), tmp_path)


@pytest.mark.parametrize(
    ("example", "said"),
    [
        ("assert 1 + 1 == 3\n", "AssertionError"),
        ("number: int = 'one'\n", "Incompatible types"),
    ],
    ids=["does not run", "wrong type"],
)
def test_an_example_that_fails_is_refused(
    installed: Path, tmp_path: Path, example: str, said: str
) -> None:
    with pytest.raises(WrongError, match=said):
        release.examples(installed, f"text\n\n```python\n{example}```\n", tmp_path)


def test_a_page_without_examples_is_refused(installed: Path, tmp_path: Path) -> None:
    with pytest.raises(WrongError, match="no example"):
        release.examples(installed, "text only\n", tmp_path)


def test_every_promised_name_is_there(installed: Path, tmp_path: Path) -> None:
    release.names(installed, tmp_path)


def test_a_promised_name_that_is_not_there_is_refused(
    good: Path, tmp_path: Path
) -> None:
    change = replaced("dotmac_core/conformance.py", "def problems[", "def troubles[")
    python = release.install(tmp_path, rewrite(good, tmp_path, change))
    with pytest.raises(WrongError, match=r"dotmac_core\.conformance.*problems"):
        release.names(python, tmp_path)


def test_a_missing_consumer_is_refused(installed: Path, tmp_path: Path) -> None:
    with pytest.raises(WrongError, match="not there"):
        release.consumer(installed, tmp_path, tmp_path / "walks")
