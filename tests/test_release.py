"""The release check of Core 0.2 refuses a wheel that is not the one promised.

Run per candidate only, with the build tool: ``uv run --locked --only-group dev
--only-group release pytest tests/test_release.py``. ``release.py check`` runs it
and takes its names as a line of the evidence.
"""

import base64
import hashlib
import json
import sys
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import outside
from outside import WrongError, prove, run, success

import release

INFO = "dotmac_core-0.2.0.dist-info"
NAME = "dotmac_core-0.2.0-py3-none-any.whl"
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
        replaced(f"{INFO}/METADATA", "Version: 0.2.0", "Version: 0.2.1"),
        "version 0.2.1, not 0.2.0",
    ),
    (
        "page",
        replaced(f"{INFO}/METADATA", "# dotmac-core 0.2.0", "# dotmac-core"),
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


def outsider(place: Path, name: str, files: dict[str, str]) -> Path:
    """Make a consumer of the release with these files beside its package."""
    package = place / name
    inner = package / "src" / f"outside_{name}"
    inner.mkdir(parents=True)
    (inner / "__init__.py").write_text('"""Outside."""\n')
    (inner / "py.typed").write_text("")
    for file, text in files.items():
        (package / file).write_text(text)
    (package / "pyproject.toml").write_text(
        f'[project]\nname = "outside-{name}"\nversion = "0.0.1"\n'
        'requires-python = ">=3.12"\ndependencies = ["dotmac-core"]\n'
        '[build-system]\nrequires = ["hatchling"]\n'
        'build-backend = "hatchling.build"\n'
        f'[tool.hatch.build.targets.wheel]\npackages = ["src/outside_{name}"]\n'
    )
    return package


def walks(place: Path, app: str) -> Path:
    """Make a consumer of 0.1 with this program."""
    return outsider(place, "walks", {"app.py": app})


SHOWS = "".join(f'print("{line}")\n' for line in sorted(release.WALKS_SHOW))


@pytest.mark.parametrize(
    ("app", "said"),
    [
        ("", "outside_walks was not loaded"),
        ("raise SystemExit(0)\n", "outside_walks was not loaded"),
        (SHOWS, "outside_walks was not loaded"),
    ],
    ids=["empty", "ends early", "without its package"],
)
def test_a_consumer_that_does_nothing_is_refused(
    good: Path, tmp_path: Path, app: str, said: str
) -> None:
    python = release.install(tmp_path, good)
    with pytest.raises(WrongError, match=said):
        release.consumer(python, tmp_path, walks(tmp_path, app))


@pytest.mark.parametrize(
    ("app", "shown"),
    [
        ("import outside_walks\n_ = outside_walks\n", []),
        (
            f"import outside_walks\n_ = outside_walks\n{SHOWS}",
            sorted(release.WALKS_SHOW),
        ),
    ],
    ids=["nothing", "everything"],
)
def test_what_a_consumer_shows_is_read(
    good: Path, tmp_path: Path, app: str, shown: list[str]
) -> None:
    python = release.install(tmp_path, good)
    seen = release.consumer(python, tmp_path, walks(tmp_path, app))
    assert seen.found == shown
    assert seen.python.startswith("3.")


HEADINGS = list("abcdefghijk")


def whole() -> dict[str, object]:
    """Give the result of a proof in which nothing is wrong."""
    seen: dict[str, object] = {
        step: {"python": "3.12.9", "found": list(wanted)}
        for step, wanted in release.must_show(HEADINGS).items()
    }
    return seen | {"failed": []}


def said(result: object) -> str:
    return f"noise\n{release.RESULT} {json.dumps(result)}\n"


def test_a_whole_result_lacks_nothing() -> None:
    assert release.lacking(said(whole()), "3.12", HEADINGS) == []


@pytest.mark.parametrize("step", sorted(release.must_show(HEADINGS)))
def test_a_step_that_is_missing_or_short_is_refused(step: str) -> None:
    without, short, other = whole(), whole(), whole()
    del without[step]
    short[step] = {"python": "3.12.9", "found": []}
    other[step] = {"python": "3.13.1", "found": list(release.must_show(HEADINGS)[step])}
    for result in (without, short, other):
        (one,) = release.lacking(said(result), "3.12", HEADINGS)
        assert one.startswith(f"{step}: ")


@pytest.mark.parametrize(
    "output",
    ["", "pass\n", f"{release.RESULT} {{}}\n"],
    ids=["nothing", "a word", "an empty result"],
)
def test_a_proof_that_says_nothing_is_refused(output: str) -> None:
    assert release.lacking(output, "3.12", HEADINGS)


def test_a_type_checker_that_says_nothing_is_refused(tmp_path: Path) -> None:
    with pytest.raises(WrongError, match="Success"):
        success(("true",), "Success", tmp_path)


def test_the_consumers_come_from_the_commit_alone(tmp_path: Path) -> None:
    repo, into = tmp_path / "repo", tmp_path / "clone"
    repo.mkdir()
    (repo / ".gitignore").write_text("walks/\n")
    who = ("-c", "user.name=t", "-c", "user.email=t@t")
    for words in (("init", "-q"), ("add", "."), ("commit", "-qm", "one")):
        release.git(*who, *words, at=repo)
    (repo / "walks").mkdir()
    (repo / "walks" / "app.py").write_text("")
    release.checkout(into, "HEAD", repo)
    assert (into / ".gitignore").is_file()
    assert not (into / "walks").exists()


def spoil(copy: Path) -> None:
    copy.chmod(0o600)
    copy.write_bytes(copy.read_bytes() + b"\0")


def test_a_wheel_that_was_replaced_is_refused(good: Path, tmp_path: Path) -> None:
    copy, number = release.freeze(good, tmp_path)
    release.frozen(copy, number)
    spoil(copy)
    with pytest.raises(WrongError, match="the wheel changed"):
        release.frozen(copy, number)


def test_a_wheel_replaced_between_installations_fails(
    good: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    copy, number = release.freeze(good, tmp_path)

    def replacing(*_: object) -> release.Seen:
        spoil(copy)
        return release.Seen("3.12.0", sorted(release.WALKS_SHOW))

    monkeypatch.setattr(release, "consumer", replacing)
    seen, failed = release.observe(copy, number)
    assert not {"walks", "catalogue", "alone", "points", "pairs"} & set(seen)
    assert {"walks", "catalogue"} <= set(failed)


def test_a_changed_installed_tree_is_refused(good: Path, tmp_path: Path) -> None:
    python = release.install(tmp_path, good)
    release.as_in_wheel(python, good)
    (tree,) = python.parent.parent.glob("lib/python*/site-packages/dotmac_core")
    with (tree / "text_field.py").open("a") as file:
        file.write("#")
    with pytest.raises(WrongError, match="installed differs"):
        release.as_in_wheel(python, good)


def papers(name: str, old: str, new: str) -> Callable[[dict[str, bytes]], None]:
    return replaced(f"{INFO}/{name}", old, new)


@pytest.mark.parametrize(
    ("change", "said"),
    [
        (
            papers("WHEEL", "Root", "Wheel-Version: 1.9\nRoot"),
            "WHEEL is not written as expected",
        ),
        (
            papers("WHEEL", "py3-none-any\n", "py3-none-any\n\nmore\n"),
            "WHEEL is not written as expected",
        ),
        (
            papers("METADATA", "Name: ", "Name: dotmac-core\nName: "),
            "other metadata: [('Name', 'dotmac-core')]",
        ),
    ],
    ids=["second version", "text after", "twice"],
)
def test_the_papers_of_the_wheel_are_exact(
    good: Path,
    tmp_path: Path,
    change: Callable[[dict[str, bytes]], None],
    said: str,
) -> None:
    assert said in release.judge(rewrite(good, tmp_path, change), "HEAD")


@pytest.mark.parametrize(
    "line", ["dotmac_core/text_field.py,sha256=x,1\n", None], ids=["other", "same"]
)
def test_a_doubled_line_in_record_is_refused(
    good: Path, tmp_path: Path, line: str | None
) -> None:
    changed = tmp_path / NAME
    with zipfile.ZipFile(good) as made, zipfile.ZipFile(changed, "w") as out:
        for name in made.namelist():
            data = made.read(name)
            if name.endswith("/RECORD"):
                first = data.decode().splitlines(keepends=True)[0]
                data = (line or first).encode() + data
            out.writestr(name, data)
    said = "RECORD does not list each file once and rightly"
    assert said in release.judge(changed, "HEAD")


def test_bytes_outside_the_listed_files_are_refused(good: Path, tmp_path: Path) -> None:
    changed = tmp_path / NAME
    changed.write_bytes(b"#!/bin/sh\n" + good.read_bytes())
    assert "bytes beside the listed files" in release.judge(changed, "HEAD")


def test_a_wheel_that_is_there_already_is_not_built_over(good: Path) -> None:
    with pytest.raises(WrongError, match="already there"):
        release.build(good.parent)


def results(outcome: str) -> str:
    return "".join(
        f"tests/test_release.py::{name} {outcome} [ 1%]\n"
        for name in release.TOOL_TESTS
    )


def test_the_tests_of_the_tool_are_these() -> None:
    words = ("-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider")
    said = run(sys.executable, *words, "tests/test_release.py", cwd=release.ROOT)[0]
    here = [line.partition("::")[2] for line in said.splitlines() if "::" in line]
    assert sorted(here) == sorted(release.TOOL_TESTS)


def test_every_test_of_the_tool_must_have_passed() -> None:
    assert len(release.tests_ran(results("PASSED"))) == len(release.TOOL_TESTS)
    skipped = f"tests/test_release.py::{release.TOOL_TESTS[0]} SKIPPED\n"
    one_less = results("PASSED").split("\n", 1)[1]
    more = results("PASSED") + "tests/test_release.py::test_new PASSED\n"
    for output in ("", results("SKIPPED"), one_less, results("PASSED") + skipped, more):
        with pytest.raises(WrongError):
            release.tests_ran(output)


def page(headings: list[str], fence: str = "python") -> str:
    return "".join(f"## {one}\n\n```{fence}\nx = 1\n```\n\n" for one in headings)


def test_the_headings_are_those_of_the_page(good: Path) -> None:
    assert release.headings(page(["New", *HEADINGS[1:]]))[0] == "New"
    shipped = release.page_of(good)
    assert len(release.headings(shipped)) == shipped.count("```python")


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (page(HEADINGS[:-1]), "at least 11"),
        (page(HEADINGS) + page(["f"], "py"), "not a python example"),
        (page(HEADINGS) + "~~~\nx\n~~~\n", "not a python example"),
        (
            page(HEADINGS) + "> ```python\n> assert False\n> ```\n",
            "not a python example",
        ),
        (page(HEADINGS) + "- ```python\n  x\n  ```\n", "not a python example"),
    ],
    ids=["too few", "other fence", "tilde", "quoted", "in a list"],
)
def test_a_page_whose_examples_can_not_be_counted_is_refused(
    text: str, said: str
) -> None:
    with pytest.raises(WrongError, match=said):
        release.headings(text)


@pytest.mark.parametrize("which", ["a file", "a folder", "the consumer"])
def test_a_consumer_with_a_link_is_refused(
    good: Path, tmp_path: Path, which: str
) -> None:
    package = walks(tmp_path, "")
    if which == "a file":
        (package / "app.py").rename(tmp_path / "app.py")
        (package / "app.py").symlink_to(tmp_path / "app.py")
    elif which == "a folder":
        (package / "src").rename(tmp_path / "src")
        (package / "src").symlink_to(tmp_path / "src")
    else:
        package.rename(tmp_path / "real")
        package.symlink_to(tmp_path / "real")
    python = release.install(tmp_path, good)
    with pytest.raises(WrongError, match="a link"):
        release.consumer(python, tmp_path, package)


@pytest.mark.parametrize(
    "block",
    [
        "",
        "# words\n",
        "pass\n",
        '"""Words."""\n...\n',
        "import sys\n",
        "if True:\n    pass\n",
        "for _ in ():\n    ...\nelse:\n    import sys\n",
        "try:\n    pass\nfinally:\n    pass\n",
    ],
    ids=["empty", "comment", "pass", "text", "import", "if", "loop", "try"],
)
def test_an_example_that_does_nothing_is_refused(block: str) -> None:
    text = page(HEADINGS[:-1]) + f"## k\n\n```python\n{block}```\n"
    with pytest.raises(WrongError, match="does nothing"):
        release.headings(text)


def test_the_copy_for_the_outside_packages_is_the_wheel(
    good: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = rewrite(good, tmp_path, papers("WHEEL", "1.27.0", "1.27.1"))

    def another(_: object, into: Path) -> None:
        (into / NAME).write_bytes(other.read_bytes())

    monkeypatch.setattr(outside.shutil, "copy", another)
    (tmp_path / "made").mkdir()
    with pytest.raises(WrongError, match="the copy of the wheel"):
        prove(tmp_path / "made", good, release.MODULES, release.consumer_build())


def test_a_failure_that_was_seen_is_final(
    good: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    copy, number = release.freeze(good, tmp_path)

    def failing(*_: object) -> release.Seen:
        raise WrongError(release.CONSUMER, "once")

    monkeypatch.setattr(release, "consumer", failing)
    assert release.proof(copy, number) == 1
    said_it = capsys.readouterr().out
    assert "walks: nothing" in release.lacking(said_it, "3.12", HEADINGS)
    assert any("failed" in one for one in release.lacking(said_it, "3.12", HEADINGS))
    whole_but_failed = whole() | {"failed": ["walks"]}
    assert release.lacking(said(whole_but_failed), "3.12", HEADINGS)


@pytest.mark.parametrize("part", ["comment", "extra"])
def test_a_note_on_an_entry_is_refused(good: Path, tmp_path: Path, part: str) -> None:
    changed = tmp_path / NAME
    with zipfile.ZipFile(good) as made, zipfile.ZipFile(changed, "w") as out:
        for at, info in enumerate(made.infolist()):
            data = made.read(info)
            if at == 0:
                setattr(info, part, b"\x99\x99\x04\x00note")
            out.writestr(info, data)
    assert "a note on an entry" in release.judge(changed, "HEAD")


def test_the_consumer_shows_every_row_of_the_paper() -> None:
    paper = (release.ROOT / "docs" / "releases" / "0.1.md").read_text("utf-8")
    table = paper.split("| It shows | With |\n|---|---|\n")[1].split("\n\n")[0]
    shown = {one for one in release.WALKS_SHOW if one.startswith("shown ")}
    assert len(shown) == len(table.splitlines())
    assert {"shown wrong-shapes", "shown wrong-kinds"} <= shown


def words(table: str) -> list[str]:
    """Give the word of each row of a table of 0.2's paper."""
    paper = (release.ROOT / "docs" / "releases" / "0.2.md").read_text("utf-8")
    (_, _, rest) = paper.partition(f"| It {table} | With")
    assert rest
    rows = rest.partition("\n\n")[0].splitlines()[2:]
    return [row.split("`")[1] for row in rows]


def test_the_catalogue_shows_every_row_of_its_paper() -> None:
    told, refused = words("shows"), words("refuses")
    assert (len(told), len(refused)) == (10, 15)
    of_graph = [
        one for one in refused if one not in {"conflicting-moves", "twice-there"}
    ]
    assert {
        *(f"shown {one}" for one in told),
        *(f"refused {one}" for one in refused),
        *(f"recovered {one}" for one in of_graph),
    } == release.CATALOGUE_SHOW


def test_the_names_are_those_of_the_paper() -> None:
    paper = (release.ROOT / "docs" / "releases" / "0.2.md").read_text("utf-8")
    promise = paper.partition("## 1.")[2].partition("**Internal:**")[0]
    lines = [one for one in promise.splitlines() if one.startswith("- `")]
    new = {one.split("`")[1]: one.partition("): ")[2].split("`")[1::2] for one in lines}
    assert len(new) == 8
    # A later module, in this list and in the paper's, would pass all the rest.
    assert len(release.PROMISED) == 27
    assert {module: release.PROMISED[module].split() for module in new} == new


#: The line that both checkers refuse, and the whole of the catalogue's two programs.
MARK = "  # expect-mypy: assignment expect-pyright: reportAssignmentType\n"
WRONG = f'x: int = "one"{MARK}'
LOADS = "import outside_catalogue\n_ = outside_catalogue\n"
CATALOGUE = {
    "app.py": f'{LOADS}print("shown types")\nprint("refused two-owners")\n',
    "recovery.py": f'{LOADS}print("recovered two-owners")\n',
    "wrong.py": WRONG,
    "check.py": "",
    "proof.py": "from typing import cast\nimport dotmac_core\n",
    "package_plants.py": "import dotmac_core\n",
}


def test_both_programs_and_the_marked_file_of_the_catalogue_are_judged(
    good: Path, tmp_path: Path
) -> None:
    python = release.install(tmp_path, good)
    seen = release.consumer(
        python, tmp_path, outsider(tmp_path, "catalogue", CATALOGUE)
    )
    assert seen.found == [
        "recovered two-owners",
        "refused two-owners",
        "shown types",
        "wrong 1: assignment, reportAssignmentType",
    ]


#: What is changed in the catalogue's files, and what is said about it. ``None`` takes
#: the file away.
SPOILED: dict[str, tuple[dict[str, str | None], str]] = {
    "no second program": ({"recovery.py": None}, "not there: .*recovery"),
    "no marked file": ({"wrong.py": None}, "not there: .*wrong"),
    "no proof": ({"proof.py": None}, "not there: .*proof"),
    "no plants": ({"package_plants.py": None}, "not there: .*package_plants"),
    "a second program without its package": (
        {"recovery.py": "x: int = 1\n"},
        "outside_catalogue was not loaded",
    ),
    "proof used by a program": (
        {"app.py": f"{LOADS}import proof\n_ = proof\n"},
        "No module named 'proof'",
    ),
    "plants used by a program": (
        {"recovery.py": f"{LOADS}import package_plants\n_ = package_plants\n"},
        "No module named 'package_plants'",
    ),
    "a cast elsewhere": (
        {"check.py": "from typing import cast\n_ = cast\n"},
        "Any, cast or suppression",
    ),
    "a suppression in the marked file": (
        {"wrong.py": f"{WRONG}y = 1  # noqa\n"},
        "Any, cast or suppression",
    ),
    "a private name in the marked file": (
        {"wrong.py": f"from dotmac_core.declared import check_name\n{WRONG}"},
        "not a promised name",
    ),
    "a further file with a wrong type": (
        {"more.py": 'x: int = "one"\n'},
        "Incompatible types",
    ),
}


@pytest.mark.parametrize("case", sorted(SPOILED))
def test_a_spoiled_catalogue_is_refused(good: Path, tmp_path: Path, case: str) -> None:
    changes, said = SPOILED[case]
    files = {
        name: text for name, text in (CATALOGUE | changes).items() if text is not None
    }
    python = release.install(tmp_path, good)
    with pytest.raises(WrongError, match=said):
        release.consumer(python, tmp_path, outsider(tmp_path, "catalogue", files))


#: What a marked file may hold, and what is said where it isn't what its marks say.
MARKED: dict[str, tuple[str, str]] = {
    "accepted where marked": (f"{WRONG}y: int = 1{MARK}", "mypy"),
    "refused without a mark": (f'{WRONG}y: int = "two"\n', "mypy"),
    "another code of mypy": (WRONG.replace("assignment", "arg-type"), "mypy"),
    "another rule of Pyright": (
        WRONG.replace("reportAssignmentType", "reportCallIssue"),
        "pyright",
    ),
    "twice on a line": (f'x: int = "one"; y: str = 1{MARK}', "found"),
    "only one checker named": (
        f'{WRONG}y: int = "two"  # expect-mypy: assignment\n',
        "a mark that isn't whole",
    ),
    "words after a mark": (WRONG.replace("\n", " too\n"), "a mark that isn't whole"),
    "nothing marked": ("x: int = 1\n", "nothing is marked"),
}


@pytest.mark.parametrize("case", sorted(MARKED))
def test_a_marked_file_that_says_otherwise_is_refused(
    installed: Path, tmp_path: Path, case: str
) -> None:
    text, said = MARKED[case]
    (tmp_path / "wrong.py").write_text(text)
    with pytest.raises(WrongError, match=said):
        release.wrong_uses(installed, tmp_path, "wrong.py")


def test_what_0_1_promised_is_kept() -> None:
    assert release.unkept("HEAD") == []


@pytest.mark.parametrize("place", ["walks/app.py", "points/new.py", "prove.py"])
def test_a_changed_consumer_of_0_1_is_seen(tmp_path: Path, place: str) -> None:
    outside_ = tmp_path / "tests" / "outside"
    for one in ("walks", "points", "pairs"):
        (outside_ / one).mkdir(parents=True)
        (outside_ / one / "app.py").write_text("")
    (outside_ / "prove.py").write_text("")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "surface.txt").write_text("a\nb\n")
    who = ("-c", "user.name=t", "-c", "user.email=t@t")

    def commit(what: str) -> str:
        for given in (("add", "."), ("commit", "-qm", what)):
            release.git(*who, *given, at=tmp_path)
        return release.git("rev-parse", "HEAD", at=tmp_path).decode().strip()

    release.git("init", "-q", at=tmp_path)
    first = commit("one")
    (tmp_path / "tools" / "surface.txt").write_text("a\na2\nb\n")
    assert release.unkept(commit("more"), first, tmp_path) == []
    (outside_ / place).write_text("changed\n")
    (tmp_path / "tools" / "surface.txt").write_text("a\na2\nc\n")
    assert release.unkept(commit("two"), first, tmp_path) == [
        f"changed since 0.1: tests/outside/{place}",
        "no longer promised: b",
    ]


#: A module, what is changed in it, and the line of the surface that then differs.
CHANGED: dict[str, tuple[str, tuple[tuple[str, str], ...], str]] = {
    "a default": (
        "text_field",
        (("    min_length: int = 1\n", "    min_length: int = 2\n"),),
        "text_field.TextField(",
    ),
    "a parameter": (
        "conformance",
        (("    good: tuple[T, ...],\n", "    fine: tuple[T, ...],\n"),),
        "conformance.problems(",
    ),
    "a code": (
        "kinds",
        (('ReadyKind("uuid"', 'ReadyKind("guid"'),),
        "built-in uuid",
    ),
    "a setting": (
        "kinds",
        (
            ("_Text(Record):\n    max_length", "_Text(Record):\n    most"),
            ("said.max_length", "said.most"),
        ),
        "built-in text",
    ),
    "positional only": (
        "values",
        (("def of(self, name: str)", "def of(self, name: str, /)"),),
        "values.Values.of(",
    ),
    "kinds swapped": (
        "kinds",
        (('("date", _Date, _date)', '("date", _DateTime, _datetime)'),),
        "built-in date:",
    ),
    "another field": (
        "kinds",
        (('ReadyKind("uuid", UuidField())', 'ReadyKind("uuid", BooleanField())'),),
        "built-in uuid:",
    ),
    "a method": (
        "values",
        (("def read_by[", "def fetch_by["),),
        "values.Values.read_by",
    ),
    "a parameter of 0.2": (
        "registry",
        (("def find(self, key: object)", "def find(self, key: object, /)"),),
        "registry.Registry.find(",
    ),
    "a type of a union of 0.2": (
        "structure",
        (("type Structure = Owned | Tree | Reverse", "type Structure = Owned | Tree"),),
        "structure.Structure = ",
    ),
}


@pytest.mark.parametrize("case", sorted(CHANGED))
def test_a_changed_promise_is_seen(
    good: Path, installed: Path, tmp_path: Path, case: str
) -> None:
    module, edits, line = CHANGED[case]
    before = release.surface(installed, tmp_path).found
    assert any(line in one for one in before)

    def change(held: dict[str, bytes]) -> None:
        for old, new in edits:
            replaced(f"dotmac_core/{module}.py", old, new)(held)

    python = release.install(tmp_path, rewrite(good, tmp_path, change))
    after = release.surface(python, tmp_path).found
    assert {one for one in before if line in one} - set(after)


def test_a_surface_that_differs_from_the_promise_is_refused() -> None:
    result = whole()
    result["surface"] = {"python": "3.12.9", "found": []}
    (one,) = release.lacking(said(result), "3.12", HEADINGS)
    assert one.startswith("surface: missing [")


def test_every_promised_name_stands_on_the_page() -> None:
    page = (release.ROOT / "release" / "README.md").read_text("utf-8")
    assert release.unnamed(page) == []
    assert release.unnamed(page.replace("TooShort", "Short")) == [
        "dotmac_core.text_field.TooShort"
    ]


def beside(tmp_path: Path, name: str, text: str) -> Path:
    """Make a consumer whose program brings in a file that stands beside it."""
    app = f"import {name}\nimport outside_walks\n_ = ({name}, outside_walks)\n{SHOWS}"
    package = walks(tmp_path, app)
    (package / f"{name}.py").write_text(text)
    return package


def test_a_file_beside_the_program_is_run_and_judged(
    good: Path, tmp_path: Path
) -> None:
    python = release.install(tmp_path, good)
    package = beside(tmp_path, "common", "NUMBER: int = 1\n")
    seen = release.consumer(python, tmp_path, package)
    assert seen.found == sorted(release.WALKS_SHOW)


#: What a file beside the program may not do, and what is said about it.
BESIDE: dict[str, tuple[str, str]] = {
    "a type": ("NUMBER: int = 'one'\n", "Incompatible types"),
    "a declaration": (
        (
            "from dotmac_core.declared import Declared, field\n"
            "from dotmac_core.schema import Record\n"
            "from dotmac_core.text_field import TextField\n\n"
            "NAME = field(TextField(max_length=1))\n\n\n"
            "class One(Record):\n"
            "    name: Declared[str] = field(TextField(max_length=1))\n"
        ),
        "declarations",
    ),
    "a name not promised": (
        "from dotmac_core.declared import check_name\n_ = check_name\n",
        "not a promised name",
    ),
    "a module as a whole": (
        "import dotmac_core.values\n_ = dotmac_core.values\n",
        "not a promised name",
    ),
}


@pytest.mark.parametrize("case", sorted(BESIDE))
def test_a_file_beside_the_program_is_refused(
    good: Path, tmp_path: Path, case: str
) -> None:
    text, said = BESIDE[case]
    python = release.install(tmp_path, good)
    with pytest.raises(WrongError, match=said):
        release.consumer(python, tmp_path, beside(tmp_path, "wrong", text))


@pytest.mark.parametrize(
    "comment", ["<!-- TooShort -->", "<!-- TooShort\n"], ids=["closed", "open"]
)
def test_a_name_that_is_hidden_does_not_count(comment: str) -> None:
    page = (release.ROOT / "release" / "README.md").read_text("utf-8")
    hidden = page.replace("TooShort", "Short") + comment
    assert release.unnamed(hidden) == ["dotmac_core.text_field.TooShort"]


#: What no file of the consumer may hold.
LOOSE = {
    "Any": "from typing import Any\n",
    "Any renamed": "from typing_extensions import Any as Whatever\n",
    "a star": "from typing import *\n",
    "Any by the module": "import typing as t\nx: t.Any = 1\n",
    "Any in text": 'import typing\nx: "typing.Any" = 1\n',
    "cast": "from typing import cast\n",
    "cast by the module": "import typing\n_ = typing.cast(int, 1)\n",
    "type ignore": "x: int = 'a'  # type: ignore\n",
    "pyright ignore": "x: int = 'a'  # pyright: ignore[x]\n",
    "pyright off": "# pyright: basic\n",
    "mypy off": "# mypy: ignore-errors\n",
    "noqa": "x = 1  # NOQA\n",
}


@pytest.mark.parametrize("case", sorted(LOOSE))
def test_any_cast_and_suppression_are_seen(case: str) -> None:
    assert release.loosened(LOOSE[case])


def test_words_that_only_look_loose_are_not_refused() -> None:
    text = (
        "import typing\n"
        'x = "noqa type: ignore typing.Any"\n'
        "y = memoryview(b'').cast('B')  # a cast of bytes\n"
        "z: typing.Final = 1\n"
    )
    assert release.loosened(text) == []


@pytest.mark.parametrize("place", ["app.py", "src/outside_walks/more.py"])
def test_a_loose_file_of_the_consumer_is_refused(
    good: Path, tmp_path: Path, place: str
) -> None:
    package = walks(tmp_path, f"import outside_walks\n_ = outside_walks\n{SHOWS}")
    file = package / place
    text = file.read_text() if file.exists() else ""
    file.write_text(text + "N: int = 1  # noqa\n")
    python = release.install(tmp_path, good)
    with pytest.raises(WrongError, match="Any, cast or suppression"):
        release.consumer(python, tmp_path, package)
