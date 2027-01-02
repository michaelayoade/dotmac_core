"""The checks themselves: each wrong example must be refused, for its reason."""

import ast
import contextlib
import importlib.util
import io
import json
import re
import runpy
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, dataclass
from pathlib import Path
from types import ModuleType
from typing import cast

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "units"))
import architecture  # noqa: E402
import check  # noqa: E402
import declarations  # noqa: E402
import faults  # noqa: E402
import fixed  # noqa: E402
import gate  # noqa: E402
import sources  # noqa: E402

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


def _ran(
    command: list[str], env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        command, cwd=ROOT, env=env, capture_output=True, text=True, check=False
    )


def _run(*command: str) -> str:
    done = _ran([*command, *map(str, REFUSED)])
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
    named = {
        one[0]
        for tool in ("mypy", "pyright", "declarations")
        for one in _expected(tool)
    }
    assert named | set(ARCHITECTURE) == {path.name for path in REFUSED}


def test_mypy_refuses_exactly_these() -> None:
    said = map(
        json.loads,
        _run(*check.REFUSE_MYPY, "--no-incremental", "-O", "json").splitlines(),
    )
    found = {(Path(d["file"]).name, d["line"], d["code"]) for d in said}
    assert _for_types(found) == _expected("mypy")


def test_pyright_refuses_exactly_these() -> None:
    said = json.loads(_run(*check.PYRIGHT, "--outputjson"))["generalDiagnostics"]
    found = {
        (Path(d["file"]).name, d["range"]["start"]["line"] + 1, d["rule"]) for d in said
    }
    assert _for_types(found) == _expected("pyright")


@pytest.mark.parametrize("version", ["3.12", "3.13", "3.99"])
def test_the_checkers_are_asked_for_the_running_version(
    version: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = (*map(int, version.split(".")), 0)
    monkeypatch.setattr(sys, "version_info", running)
    checks = runpy.run_path(str(ROOT / "tools" / "check.py"))["CHECKS"]
    for name, option in (("mypy", "--python-version"), ("pyright", "--pythonversion")):
        (command,) = checks[name]
        assert command[command.index(option) + 1] == version
    outside = runpy.run_path(str(ROOT / "tools" / "outside.py"))
    assert outside["SETTINGS"]["pythonVersion"] == version


def _outside() -> ModuleType:
    """Load the tool under its own name: a test of the units is also ``outside``."""
    spec = importlib.util.spec_from_file_location(
        "tool_outside", ROOT / "tools/outside.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


outside = _outside()


def _passing_over(
    monkeypatch: pytest.MonkeyPatch, made: Path, modules: tuple[str, ...]
) -> tuple[list[str], list[str]]:
    """Let ``outside.prove`` choose its packages; nothing is built or run."""
    (made / "ours").mkdir()
    (made / "ours" / "ours.whl").write_bytes(b"")
    (made / "env" / "lib" / "python" / "site-packages" / "dotmac_core").mkdir(
        parents=True
    )
    proved: list[str] = []

    def checked(name: str, *_: object) -> tuple[str, list[str]]:
        proved.append(name)
        return "", []

    monkeypatch.setattr(outside, "run", lambda *_, **__: ("", ""))
    monkeypatch.setattr(outside.shutil, "copytree", lambda *_: None)
    monkeypatch.setattr(outside, "check_package", checked)
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        said = outside.prove(made, None, modules)
    # All that is said, but for the two hashes; the last line is what check.py shows.
    ours = ("wheel ", "installed ")
    shown = [one for one in said.splitlines() if not one.startswith(ours)]
    return proved, [*printed.getvalue().splitlines(), *shown]


_ALL = tuple(architecture.UNITS)


@pytest.mark.parametrize(
    ("modules", "proved", "passed_over"),
    [
        (_ALL, ["points", "pairs", "modules"], []),
        (
            tuple(
                one
                for one in _ALL
                if one not in {"dotmac_core.assembly", "dotmac_core.module"}
            ),
            ["points", "pairs"],
            ["modules: not proved, no assembly in this release"],
        ),
        (
            tuple(one for one in _ALL if one != "dotmac_core.conformance"),
            ["modules"],
            [
                "points: not proved, no conformance in this release",
                "pairs: not proved, no conformance in this release",
            ],
        ),
    ],
    ids=["all units", "no assembly", "no conformance"],
)
def test_a_package_is_passed_over_only_if_the_release_lacks_what_it_needs(
    modules: tuple[str, ...],
    proved: list[str],
    passed_over: list[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    got = _passing_over(monkeypatch, tmp_path, modules)
    said = f"{len(proved)} packages from outside; ours stayed the same"
    names = ", ".join(one.partition(":")[0] for one in passed_over)
    last = [f"not proved: {names}"] if passed_over else []
    assert got == (proved, [*passed_over, said, *last])


def test_a_listed_module_that_is_none_of_ours_stops_the_run(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setitem(outside.PACKAGES, "points", (9, ("declared", "nothing")))
    with pytest.raises(outside.WrongError):
        _passing_over(monkeypatch, tmp_path, _ALL)


def test_our_own_check_refuses_what_no_type_checker_sees() -> None:
    expected = _expected("declarations")
    names = {name for name, _, _ in expected}
    assert names == {"declared_indirectly.py", "external_used_wrongly.py"}
    found = {
        (path.name, *one)
        for path in REFUSED
        if path.name in names
        for one in declarations.refusals(path.read_text("utf-8"))
    }
    assert found == expected


TWICE = """
from dotmac_core.schema import Record
from dotmac_core.declared import Declared, field
class A(Record):
    a: Declared[int] = field(1)
    a: Declared[int]
"""
SOMEBODY_ELSES = """
from dataclasses import field
from dotmac_core.schema import Record
from dotmac_core.declared import Declared
class A(Record): a: Declared[int] = field(1)
"""


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("import dotmac_core.schema", "import"),
        ("def f():\n from dotmac_core.declared import field", "import"),
        ("if 1:\n from dotmac_core.schema import Record", "import"),
        ("from dotmac_core.schema import Record\nkinds = [Record]", "rename"),
        ("import dotmac_core.schema as s", "import"),
        ("from dotmac_core import declared", "import"),
        ("from dotmac_core.declared import *", "import"),
        ("from dotmac_core.schema import Record as R", "import"),
        ("from dotmac_core.declared import field\ndef f(field): ...", "place"),
        ("from dotmac_core.declared import field\ndef field(): ...", "place"),
        ("from dotmac_core.declared import field\nmake = field", "place"),
        ("from dotmac_core.declared import Declared\nDeclared(1, 2, 3)", "rename"),
        ("from dotmac_core.declared import Declared\nDeclared[str](1, 2, 3)", "rename"),
        ("from dotmac_core.schema import Record\nclass A(Record): a = 1", "form"),
        ("from dotmac_core.schema import Record\nclass A(Record): a: int", "form"),
        (TWICE, "form"),
        (
            SOMEBODY_ELSES,
            "form",
        ),
    ],
)
def test_no_way_around_a_direct_declaration(text: str, kind: str) -> None:
    assert {said for _, said in declarations.refusals(text)} == {kind}


@pytest.mark.parametrize(
    "text",
    [
        "from dotmac_core.schema import Record, schema_of\nschema = schema_of(Record)",
        "from dotmac_core.schema import Record\nsize = 1 if Record else 2",
        """
from dotmac_core.declared import Declared, field
from dotmac_core.schema import Record
class A(Record):
    field: Declared[int] = field(1)
""",
    ],
)
def test_right_code_is_accepted(text: str) -> None:
    assert declarations.refusals(text) == set()


def test_other_code_is_left_alone() -> None:
    text = (
        "from dataclasses import field\nclass Record: ...\nclass B(Record): b = field"
    )
    assert declarations.refusals(text) == set()


@pytest.mark.parametrize("name", ARCHITECTURE)
def test_architecture_refuses(name: str) -> None:
    found = architecture.refusals(ROOT / "tests" / "refused" / name, "dotmac_core")
    assert any(ARCHITECTURE[name] in line for line in found), found


@pytest.mark.parametrize("name", architecture.OTHER_SETTINGS)
def test_a_second_settings_file_is_refused(name: str, tmp_path: Path) -> None:
    assert architecture.settings_beside(tmp_path) == []
    (tmp_path / name).touch()
    assert architecture.settings_beside(tmp_path) == [name]


def test_the_schema_module_takes_no_lock(tmp_path: Path) -> None:
    path = tmp_path / "schema.py"
    path.write_text("import threading\n", encoding="utf-8")
    found = architecture.refusals(path, "dotmac_core.schema")
    assert found == ["schema.py: imports threading"]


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
        ("strict = true", 'python_version = "3.12"\nstrict = true'),
        (
            'typeCheckingMode = "strict"',
            'pythonVersion = "3.12"\ntypeCheckingMode = "strict"',
        ),
    ],
)
def test_a_weaker_project_file_is_refused(old: str, new: str) -> None:
    assert old in PROJECT
    assert architecture.setting_refusals(PROJECT.replace(old, new, 1))


WRONG_ON_PURPOSE = """
from datetime import timezone

class Colour(Enum):
    RED = 1

class Pair:
    one: UUID
    other: UUID
    colour: Colour

def use(pair: Pair, first: UUID, x: object) -> None:
    pair.one == first
    pair.colour == Colour.RED
    len(x) != 2
    type(x) == Pair
    type(x) is Pair
    type(x) is not bool
    type(x) is Colour
    type(x) is timezone
"""


def test_the_faults_that_reviewers_found_by_hand() -> None:
    made = {said.partition(": ")[2] for said, _ in faults.faults(WRONG_ON_PURPOSE)}
    assert {
        "pair.one == first -> pair.one is first",
        "pair.one -> pair.other",
        "type(x) is Pair -> isinstance(x, Pair)",
    } <= made
    assert (
        not {
            "pair.colour == Colour.RED -> pair.colour is Colour.RED",
            "len(x) != 2 -> len(x) is not 2",
            "type(x) == Pair -> type(x) is Pair",
            "type(x) is not bool -> not isinstance(x, bool)",
            "type(x) is Colour -> isinstance(x, Colour)",
            "type(x) is timezone -> isinstance(x, timezone)",
        }
        & made
    )


#: A made-up module, and made-up test files against it.
MODULE = "LIMIT = 1\n\n\ndef limit():\n    return LIMIT\n"
WRONG = MODULE.replace("= 1", "= 2")
STOPS = "import thing\n\nassert thing.LIMIT == 1\n\n\ndef test_nothing():\n    pass\n"
FAILS = "def test_limit():\n    import thing\n\n    assert thing.limit() == 1\n"
PASSES = "def test_nothing():\n    pass\n"
#: Of the module, and asks nothing of it.
OWN_PASSES = "def test_own():\n    import thing\n"
STOPS_NOW = "raise ValueError\n"
NOT_RAISED = """
import pytest

def test_refused():
    import thing

    if thing.limit() == 1:
        with pytest.raises(ValueError):
            int("x")
    else:
        with pytest.raises(ValueError):
            int("1")
"""
RAISES = """
def test_raises():
    import thing

    if thing.limit() != 1:
        raise ValueError("odd")
"""
SETUP = """
import pytest

@pytest.fixture
def one():
    import thing

    assert thing.limit() == 1

def test_one(one):
    pass
"""
TEARDOWN = SETUP.replace("    import thing", "    yield\n    import thing")
STOPPED = """
def test_stopped():
    import thing

    if thing.limit() != 1:
        raise KeyboardInterrupt
"""
GONE = """
import os

def test_gone():
    import thing

    if thing.limit() != 1:
        os._exit(1)
"""
SLOW = """
import time

def test_slow():
    import thing

    if thing.limit() != 1:
        time.sleep(60)
"""

#: The program raises an ``AssertionError``: that is no assertion of a test.
PROGRAM_ASSERTS = MODULE.replace("return LIMIT", "raise AssertionError(42)")
XFAILS = """
import pytest

def test_expected():
    import thing

    if thing.limit() != 1:
        pytest.xfail("expected")
"""
SKIPS = XFAILS.replace('pytest.xfail("expected")', 'pytest.skip("skipped")')
MARKED = """
import pytest

import thing

@pytest.mark.xfail(thing.LIMIT == 2, reason="probe", strict=True)
def test_marked():
    pass
"""
MARKED_FAILS = """
import pytest

@pytest.mark.xfail(reason="probe")
def test_marked():
    import thing

    assert thing.limit() == 1
"""
SKIPPED_WHOLE = """
import pytest

import thing

if thing.LIMIT != 1:
    pytest.skip("skipped", allow_module_level=True)

def test_nothing():
    pass
"""
VANISHES = """
import thing

if thing.LIMIT == 1:
    def test_limit():
        pass
"""
ONCE = """
import os
from pathlib import Path

def test_once():
    import thing

    if thing.limit() != 1:
        seen = Path(__file__).with_name("seen")
        if seen.exists():
            os._exit(1)
        seen.write_text("")
        raise ValueError
"""
WEAK = "def test_limit():\n    import thing\n\n    assert thing.limit()\n"


#: Without a fault there is nothing that passed.
NOTHING_HERE = "import pytest\n\npytest.skip('nothing', allow_module_level=True)\n"
SKIPPED_TEST = """
import pytest

def test_elsewhere():
    pytest.skip("not here")
"""
FLAKY = """
from pathlib import Path

def test_once():
    seen = Path(__file__).with_name("seen")
    if not seen.exists():
        seen.write_text("")
        raise ValueError
"""
ABORTS_AT_EXIT = """
import atexit
import os

def test_passes():
    atexit.register(os.abort)
"""
FAILS_AND_DIES = """
import atexit
import os

def test_limit():
    import thing

    if thing.limit() != 1:
        atexit.register(os.abort)
    assert thing.limit() == 1
"""
PROGRAM_FAILS = MODULE.replace(
    "return LIMIT", "import pytest\n\n    pytest.fail(str(LIMIT))"
)
UNITTEST = """
import unittest

def test_limit():
    import thing

    unittest.TestCase().assertEqual(thing.limit(), 1)
"""
#: The program names the case: with the fault it is one that never passed.
RENAMED = """
import pytest

import thing

@pytest.mark.parametrize("limit", [1], ids=[f"n{thing.LIMIT}"])
def test_limit(limit):
    assert thing.limit() == limit
"""
RAISES_THEN_PASSES = """
from pathlib import Path

def test_once():
    import thing

    seen = Path(__file__).with_name("seen")
    if thing.limit() != 1 and not seen.exists():
        seen.write_text("")
        raise ValueError
"""
SILENT = """
def test_limit():
    import thing

    if thing.limit() != 1:
        raise AssertionError
"""


#: A report of one test that failed an assertion, and a baseline where it passed.
FAILED = {"phase": "call", "test": "t", "kind": "assertion", "said": "", "at": "a:1"}
PROVED = faults.Baseline("", passed=frozenset({"t"}))


def _made_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suite: tuple[str, ...]
) -> Path:
    source, units = tmp_path / "src", tmp_path / "tests" / "units"
    (source / "dotmac_core").mkdir(parents=True)
    units.mkdir(parents=True)
    (source / "dotmac_core" / "__init__.py").write_text("", "utf-8")
    (source / "thing.py").write_text(MODULE, "utf-8")
    for number, text in enumerate(suite):
        (units / f"test_{number}.py").write_text(text, "utf-8")
    monkeypatch.setattr(faults, "ROOT", tmp_path)
    monkeypatch.setattr(faults, "SOURCE", source)
    # A made-up suite has no file by the names of the tree's parts: one part.
    monkeypatch.setattr(faults, "PARTS", (("",),), raising=False)
    return source / "thing.py"


def _tried(path: Path, fault: str) -> faults.Seen:
    base = faults.baseline()
    assert base.why == ""
    return faults.outcome(path, fault, base)


def _said(seen: object) -> object:
    return getattr(seen, "outcome", seen)


@pytest.mark.parametrize(
    ("suite", "fault", "expected"),
    [
        ((FAILS,), WRONG, "noticed"),
        ((NOT_RAISED,), WRONG, "noticed"),
        ((STOPS, FAILS), WRONG, "noticed"),
        ((RAISES, FAILS), WRONG, "noticed"),
        ((FAILS,), MODULE, "not noticed"),
        ((STOPS,), MODULE, "not noticed"),
        ((STOPS,), WRONG, "did not load"),
        ((STOPS, PASSES), WRONG, "did not load"),
        ((RAISES,), WRONG, "raised"),
        ((SETUP,), WRONG, "broke around a test"),
        ((TEARDOWN,), WRONG, "broke around a test"),
        ((STOPPED,), WRONG, "cut short"),
        ((GONE,), WRONG, "no report"),
        ((FAILS,), PROGRAM_ASSERTS, "raised"),
        ((XFAILS,), WRONG, "unverified"),
        ((SKIPS,), WRONG, "unverified"),
        ((MARKED,), WRONG, "unverified"),
        ((SKIPPED_WHOLE,), WRONG, "unverified"),
        ((XFAILS, FAILS), WRONG, "noticed"),
        ((VANISHES,), WRONG, "no tests"),
        ((FAILS, RAISES), WRONG, "noticed"),
        ((ONCE,), WRONG, "no report"),
        ((WEAK,), WRONG, "not noticed"),
    ],
    ids=[
        "a wrong result",
        "nothing raised where it must",
        "another file fails a test",
        "an exception before an assertion",
        "no fault",
        "no fault, and it loads",
        "only loading stops",
        "loading stops and the rest passes",
        "an exception and no assertion",
        "setup fails",
        "teardown fails",
        "interrupted",
        "no report",
        "the program raises an assertion error",
        "xfail in a test",
        "skip in a test",
        "marked xfail only with the fault",
        "skip of a whole file",
        "a skip and another test's assertion",
        "the only test vanishes",
        "an assertion before an exception",
        "an earlier report is left",
        "a test that asks too little",
    ],
)
def test_only_a_failed_assertion_of_a_test_counts(
    suite: tuple[str, ...],
    fault: str,
    expected: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _made_up(tmp_path, monkeypatch, suite)
    assert _said(_tried(path, fault)) == expected


def test_nothing_collected_is_no_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, ())
    assert faults.outcome(path, WRONG, faults.Baseline("")).outcome == "no tests"


def test_what_is_noticed_names_its_test_and_assertion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (PASSES, FAILS))
    seen = _tried(path, WRONG)
    assert (seen.test, seen.phase, seen.said, seen.at) == (
        "tests/units/test_1.py::test_limit",
        "call",
        "assert 2 == 1",
        "units/test_1.py:4",
    )


def test_a_run_that_takes_too_long_is_no_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (SLOW,))
    base = faults.baseline()
    monkeypatch.setattr(faults, "RUNS", ((("-qx",), 5),))
    assert _said(faults.outcome(path, WRONG, base)) == "ran too long"


@pytest.mark.parametrize(
    ("took", "quick"),
    [
        (0.0, 30),
        (7.5, 30),
        # The slow runner of run 52968306013: 30 seconds weren't enough there.
        (20.0, 80),
        (20.1, 81),
        (30.0, 120),
        (90.0, 120),
    ],
)
def test_a_run_may_take_what_the_same_tests_took_without_a_fault(
    took: float, quick: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    given: list[int] = []
    raised = [
        row | {"kind": "exception"} if "kind" in row else row
        for row in _report("t", ended=1)
    ]

    def run(*asked: object, **_: object) -> tuple[list[dict[str, object]], int]:
        given.append(asked[-1])
        return raised, 1

    monkeypatch.setattr(faults, "_run", run)
    base = faults.Baseline("", frozenset({"t"}), took)
    assert faults.outcome(Path("thing.py"), WRONG, base).outcome == "raised"
    # The second run, of all tests, has the time that it had.
    assert given == [quick, 120]


def test_the_baseline_says_how_long_it_took(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = iter([100.0, 117.5])
    monkeypatch.setattr(faults, "monotonic", lambda: next(clock))
    monkeypatch.setattr(faults, "_run", lambda *_, **__: (_report("t"), 0))
    base = faults.baseline()
    assert (base.why, base.seconds) == ("", 17.5)
    # Two runs that passed the same tests say the same, however long they took.
    assert base == faults.Baseline("", frozenset({"t"}))


@pytest.mark.parametrize(
    "suite",
    [
        (),
        (STOPS.replace("== 1", "== 2"),),
        (FAILS.replace("== 1", "== 2"),),
        (NOTHING_HERE,),
        (SKIPPED_TEST,),
        (FLAKY,),
        (ABORTS_AT_EXIT,),
    ],
    ids=[
        "no tests",
        "a file that doesn't load",
        "a test that fails",
        "a file skipped as a whole",
        "no test passes",
        "raises once, and would pass a second time",
        "the process dies after its report",
    ],
)
def test_without_a_passing_baseline_nothing_is_tried(
    suite: tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up(tmp_path, monkeypatch, suite)
    assert faults.main() == 1
    assert capsys.readouterr().out.startswith("no passing baseline: ")


#: Skipped without the fault, by what the program answers.
ONLY_WITH_THE_FAULT = """
import pytest

def test_limit():
    import thing

    if thing.limit() == 1:
        pytest.skip("not here")
    assert thing.limit() == 1
"""
#: The program orders the parameters: with the fault the case that was skipped
#: stands under the name of the one that passed.
REORDERED = """
import pytest

import thing

GIVEN = ["a", "b"] if thing.LIMIT == 1 else ["b", "a"]

@pytest.mark.parametrize("given", GIVEN, ids=["n0", "n1"])
def test_given(given):
    if given == "a" and thing.LIMIT == 1:
        pytest.skip("not here")
    assert given == "b" and thing.LIMIT == 1
"""
XFAILS_ALWAYS = """
import pytest

def test_expected():
    pytest.xfail("expected")
"""
SKIPS_IN_TEARDOWN = """
import pytest

@pytest.fixture
def after():
    yield
    pytest.skip("after the call")

def test_skips_after(after):
    pass
"""


@pytest.mark.parametrize(
    ("suite", "named"),
    [
        (REORDERED, "test_0.py::test_given[n0]"),
        (ONLY_WITH_THE_FAULT, "test_0.py::test_limit"),
        (SKIPPED_TEST, "test_0.py::test_elsewhere"),
        (XFAILS_ALWAYS, "test_0.py::test_expected"),
        (MARKED_FAILS, "test_0.py::test_marked"),
        (SKIPS_IN_TEARDOWN, "test_0.py::test_skips_after"),
        (SKIPS_IN_TEARDOWN.replace("skip(", "xfail("), "test_0.py::test_skips_after"),
        (NOTHING_HERE, "test_0.py"),
    ],
    ids=[
        "the program orders the parameters",
        "a skip that the program decides",
        "a skip",
        "an xfail",
        "a marked xfail",
        "a skip in teardown",
        "an xfail in teardown",
        "a skipped file",
    ],
)
def test_every_collected_test_passes_without_a_fault(
    suite: str, named: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _made_up(tmp_path, monkeypatch, (suite, PASSES))
    why = faults.baseline().why
    assert why.endswith(f"tests/units/{named}"), why


# A doubled name and a missing test were refused before this rule too: those two
# cases hold the message only. A stopped run with a test short was accepted.
@pytest.mark.parametrize(
    ("ran", "stopped", "why"),
    [
        (("t", "u"), False, ""),
        (("t", "t"), False, "t"),
        (("t",), False, "the run didn't go through"),
        (("t",), True, "the run didn't go through"),
    ],
    ids=["each once", "one name twice", "one never started", "stopped, one short"],
)
def test_the_baseline_wants_each_collected_test_once(
    ran: tuple[str, ...], why: str, monkeypatch: pytest.MonkeyPatch, *, stopped: bool
) -> None:
    report = _report(*ran, collected=2, stopped=stopped)
    monkeypatch.setattr(faults, "_run", lambda *_, **__: (report, 0))
    assert faults.baseline().why.endswith(why)
    assert bool(faults.baseline().why) is bool(why)


@pytest.mark.parametrize(
    ("suite", "fault", "expected"),
    [
        ((FAILS_AND_DIES,), WRONG, "cut short"),
        ((FAILS,), PROGRAM_FAILS, "raised"),
        ((UNITTEST,), WRONG, "raised"),
        ((RENAMED, PASSES), WRONG, "unverified"),
        ((RAISES_THEN_PASSES,), WRONG, "raised"),
    ],
    ids=[
        "an assertion, then the process dies",
        "the program calls pytest.fail",
        "an assertion of unittest",
        "a test that did not pass without the fault",
        "a second run does not hide a failure",
    ],
)
def test_only_a_whole_run_and_an_assertion_of_the_tests_count(
    suite: tuple[str, ...],
    fault: str,
    expected: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _made_up(tmp_path, monkeypatch, suite)
    assert _said(_tried(path, fault)) == expected


@pytest.mark.parametrize(
    ("ended", "returned", "collected", "expected"),
    [
        (1, 1, 1, "noticed"),
        (1, -6, 1, "cut short"),
        (1, 0, 1, "cut short"),
        (1, 1, 0, "no tests"),
        (5, 5, 1, "no tests"),
        (2, 2, 1, "cut short"),
    ],
)
def test_an_assertion_counts_only_in_a_whole_run(
    ended: int, returned: int, collected: int, expected: str
) -> None:
    end = {"phase": "end", "ended": ended, "collected": collected, "stopped": False}
    ran = [{"phase": "started", "test": "t"}, FAILED, {"phase": "done", "test": "t"}]
    assert faults.judged([*ran, end], returned, PROVED).outcome == expected


@pytest.mark.parametrize(
    ("unfinished", "collected", "stopped", "expected"),
    [
        (False, 2, False, "cut short"),
        (False, 2, True, "noticed"),
        (True, 2, True, "cut short"),
        (True, 1, False, "cut short"),
    ],
    ids=[
        "a test never ran",
        "pytest stopped at the first failure",
        "stopped, but a test never ended",
        "a test never ended",
    ],
)
def test_a_run_is_whole_only_if_every_test_ended(
    *, unfinished: bool, collected: int, stopped: bool, expected: str
) -> None:
    ran = [{"phase": "started", "test": "t"}, FAILED]
    if not unfinished:
        ran.append({"phase": "done", "test": "t"})
    end = {"phase": "end", "ended": 1, "collected": collected, "stopped": stopped}
    assert faults.judged([*ran, end], 1, PROVED).outcome == expected


#: ``pytest.exit`` in a teardown: in the run without a fault, or only with it.
EXITS = """
import pytest

@pytest.fixture({scope})
def stop():
    yield
    import thing

    if {when}:
        pytest.exit("enough", returncode={code})

def test_one(stop):
    import thing

    assert thing.limit() in {asked}

def test_two():
    pass
"""
SCOPES = ["", 'scope="session"']


@pytest.mark.parametrize("scope", SCOPES, ids=["own", "session"])
@pytest.mark.parametrize("code", [0, 1])
def test_an_exit_in_a_teardown_is_no_baseline(
    code: int,
    scope: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    suite = EXITS.format(scope=scope, when="True", code=code, asked="(1,)")
    _made_up(tmp_path, monkeypatch, (suite,))
    assert faults.main() == 1
    assert capsys.readouterr().out.startswith("no passing baseline: ")


@pytest.mark.parametrize("scope", SCOPES, ids=["own", "session"])
# The exit code, and the answers that the first test takes: with the fault it
# fails on the first, and passes on the second.
@pytest.mark.parametrize(
    "case",
    [(0, "(1,)"), (1, "(1,)"), (0, "(1, 2)"), (1, "(1, 2)")],
    ids=["0-failed", "1-failed", "0-passed", "1-passed"],
)
@pytest.mark.parametrize("options", [("-qx",), ("-q",)], ids=["-x", "all"])
def test_an_exit_in_a_teardown_earns_nothing(
    options: tuple[str, ...],
    case: tuple[int, str],
    scope: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    code, asked = case
    when = "thing.limit() != 1"
    suite = EXITS.format(scope=scope, when=when, code=code, asked=asked)
    path = _made_up(tmp_path, monkeypatch, (suite,))
    base = faults.baseline()
    assert base.why == ""
    monkeypatch.setattr(faults, "RUNS", ((options, 30),))
    seen = faults.outcome(path, WRONG, base)
    assert seen.outcome in ("cut short", "no report")


def test_an_assertion_without_text_names_its_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (SILENT,))
    seen = _tried(path, WRONG)
    assert (seen.outcome, seen.at) == ("noticed", "units/test_0.py:6")


#: A test that gives the helper one call, with its argument ready.
ONE_CALL = """
from fixed import gives

def argument():
    import thing

    if thing.limit() != 1:
        raise RuntimeError("unrelated")
    return ()

def test_one_call():
    assert gives(len, argument()) == 0
"""
ITS_OWN_CALL = """
from fixed import gives

def test_one_call():
    import thing

    assert gives(thing.limit) == 1
"""
PROGRAM_RAISES = MODULE.replace("return LIMIT", "raise RuntimeError(LIMIT)")


@pytest.mark.parametrize(
    ("suite", "fault", "expected"),
    [
        (ONE_CALL, MODULE, "not noticed"),
        (ONE_CALL, WRONG, "raised"),
        (ITS_OWN_CALL, PROGRAM_RAISES, "noticed"),
    ],
    ids=["no fault", "a failure beside the call", "a failure of the call"],
)
def test_only_the_one_call_is_judged_by_the_helper(
    suite: str,
    fault: str,
    expected: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = (faults.ROOT / "tests" / "units" / "fixed.py").read_text("utf-8")
    path = _made_up(tmp_path, monkeypatch, (suite,))
    (tmp_path / "tests" / "units" / "fixed.py").write_text(helper, "utf-8")
    assert _said(_tried(path, fault)) == expected


def test_a_first_use_case_hands_its_helper_one_ready_call() -> None:
    # A lambda or a function of the test would be judged with all it works out.
    source = faults.ROOT / "tests" / "units" / "test_first_use.py"
    tree = ast.parse(source.read_text("utf-8"))
    functions = [one for one in ast.walk(tree) if isinstance(one, ast.FunctionDef)]
    only_declare = (ast.ClassDef, ast.Return, ast.Delete)
    declarations = {
        one.name
        for one in functions
        if one.name.startswith("declare_")
        and all(isinstance(line, only_declare) for line in one.body)
    }
    own = {one.name for one in functions} - declarations
    handed = [
        one.args[0]
        for one in ast.walk(tree)
        if isinstance(one, ast.Call)
        and isinstance(one.func, ast.Name)
        and one.func.id in ("said", "gives")
    ]
    assert handed
    assert [
        one.lineno
        for one in handed
        if isinstance(one, ast.Lambda) or (isinstance(one, ast.Name) and one.id in own)
    ] == []


#: Tests of a made-up module: two files import it, one of them under its name.
FAILS_LIMIT = """
def test_first():
    import thing

    assert thing.limit() == 1

def test_second():
    pass
"""
OTHERS = """
def test_first():
    pass

def test_second():
    pass
"""
#: In the usual order; only the last two are the module's own.
FILES = {
    "test_a.py": OTHERS,
    "test_b.py": FAILS_LIMIT,
    "test_c_thing.py": FAILS_LIMIT,
    "test_d_thing.py": OTHERS,
}


def _with_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, files: dict[str, str]
) -> Path:
    path = _made_up(tmp_path, monkeypatch, ())
    for name, text in files.items():
        (tmp_path / "tests" / "units" / name).write_text(text, "utf-8")
    return path


def _started(path: Path, options: tuple[str, ...]) -> list[str]:
    ran = faults._run(path, path.read_text("utf-8"), options, 30)  # noqa: SLF001
    assert ran is not None
    return [
        str(one["test"]).removeprefix("tests/units/")
        for one in ran[0]
        if one["phase"] == "started"
    ]


def _usual(files: dict[str, str]) -> list[str]:
    return [f"{name}::test_{n}" for name in files for n in ("first", "second")]


def test_the_quick_run_starts_with_the_files_of_the_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _with_files(tmp_path, monkeypatch, FILES)
    quick, full = _started(path, ("-qx",)), _started(path, ("-q",))
    own = ["test_c_thing.py", "test_b.py"]
    rest = ["test_a.py", "test_d_thing.py"]
    assert quick == _usual(dict.fromkeys(own + rest, ""))
    # The same tests, each once, under the same names; the full run as before.
    assert full == _usual(FILES)
    assert sorted(quick) == sorted(full)


def test_a_module_without_files_of_its_own_runs_in_the_usual_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = dict.fromkeys(("test_a.py", "test_b_thing.py"), OTHERS)
    path = _with_files(tmp_path, monkeypatch, files)
    assert faults.own_tests(path) == []
    assert _started(path, ("-qx",)) == _usual(files)


@pytest.mark.parametrize(
    ("line", "own"),
    [
        ("import dotmac_core.thing", True),
        ("from dotmac_core import thing", True),
        ("from dotmac_core import other, thing as renamed", True),
        ("from dotmac_core.thing import LIMIT", True),
        ("def test_late():\n    from dotmac_core.thing import LIMIT", True),
        ("import dotmac_core", False),
        ("from dotmac_core.thing_more import LIMIT", False),
        ("from . import thing", False),
        ("import (", False),
    ],
)
def test_a_file_of_a_module_is_one_that_imports_it(
    line: str,
    own: bool,  # noqa: FBT001
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _with_files(tmp_path, monkeypatch, {"test_a.py": line})
    path = faults.SOURCE / "dotmac_core" / "thing.py"
    assert faults.own_tests(path) == (["tests/units/test_a.py"] if own else [])


@pytest.mark.parametrize(
    "fault", [MODULE + "UNUSED = 1\n", ast.unparse(ast.parse(MODULE))]
)
def test_what_none_notices_has_passed_every_test(
    fault: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fault that no test notices, and a control."""
    path = _with_files(tmp_path, monkeypatch, FILES)
    base = faults.baseline()
    assert (base.why, len(base.passed)) == ("", 8)
    ran = faults._run(path, fault, ("-qx",), 30)  # noqa: SLF001
    assert ran is not None
    assert faults._passed(ran[0]) == base.passed  # noqa: SLF001
    assert faults.outcome(path, fault, base).outcome == "not noticed"


def test_a_file_that_does_not_load_still_leads_to_the_second_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = (
        "def test_never():\n    pass\n\n\nimport thing\n\nassert thing.limit() == 1\n"
    )
    path = _with_files(tmp_path, monkeypatch, {**FILES, "test_e_thing.py": broken})
    base = faults.baseline()
    asked: list[tuple[str, ...]] = []
    real = faults._run  # noqa: SLF001

    def run(
        where: Path,
        faulty: str,
        options: tuple[str, ...],
        seconds: int,
        **more: faults.Baseline,
    ) -> object:
        asked.append(options)
        return real(where, faulty, options, seconds, **more)

    monkeypatch.setattr(faults, "_run", run)
    seen = faults.outcome(path, WRONG, base)
    assert (seen.outcome, seen.test) == (
        "noticed",
        "tests/units/test_b.py::test_first",
    )
    assert asked == [options for options, _ in faults.RUNS]


def test_each_run_has_a_temporary_folder_of_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Runs side by side that shared pytest's folder broke each other (D-115)."""
    path = _made_up(tmp_path, monkeypatch, (PASSES,))
    given: list[tuple[Path, Path]] = []

    def run(
        command: tuple[str, ...], *, env: dict[str, str], **_: object
    ) -> subprocess.CompletedProcess[bytes]:
        folder = command[command.index("--basetemp") + 1]
        given.append((Path(folder), Path(env["FAULT_REPORT"]).parent))
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(faults.subprocess, "run", run)
    for options, _ in faults.RUNS:
        faults._run(path, WRONG, options, 30)  # noqa: SLF001
    assert [folder.parent for folder, _ in given] == [own for _, own in given]
    assert len({folder for folder, _ in given}) == len(faults.RUNS)


#: As when pytest can't clean its folder at the end: no end is written.
BREAKS_AT_THE_END = """
def pytest_sessionfinish():
    raise OSError(f"gone: {__file__}")
"""
KILLED = """
import os

def test_killed():
    os.kill(os.getpid(), 9)
"""


def test_a_run_without_a_report_says_how_it_ended(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (PASSES,))
    units = tmp_path / "tests" / "units"
    (units / "conftest.py").write_text(BREAKS_AT_THE_END, "utf-8")
    seen = faults.outcome(path, faults.written_back(path), faults.Baseline(""))
    assert (seen.outcome, seen.test) == (
        "no report",
        "tests/units/test_0.py::test_nothing",
    )
    assert seen.said.startswith("exit 1: ")
    assert "OSError: gone: <repo>/tests/units/conftest.py" in seen.said
    assert str(tmp_path) not in seen.said
    assert faults._verdict([(path, seen)], []) == 1  # noqa: SLF001


def test_a_run_that_is_killed_names_its_signal_and_test(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (KILLED,))
    seen = faults.outcome(path, WRONG, faults.Baseline(""))
    assert (seen.outcome, seen.test, seen.said) == (
        "no report",
        "tests/units/test_0.py::test_killed",
        "signal 9",
    )


def test_what_a_run_said_holds_no_path_of_the_machine() -> None:
    made = Path("/var/folders/ab/run")
    said = "\n".join(
        [
            "an early line",
            *(f"line {n}" for n in range(20)),
            f'File "{made}/src/dotmac_core/same.py", line 3',
            f'File "{faults.ROOT}/tools/faults.py", line 4',
            f'File "{sys.prefix}/lib/thing.py", line 5',
            f"{Path.home()}/a file",
            "FileNotFoundError: '/somewhere/else/pytest-of-someone/pytest-current'",
        ]
    )
    tail = faults._tail(said, made)  # noqa: SLF001
    assert tail.splitlines()[-5:] == [
        'File "<run>/src/dotmac_core/same.py", line 3',
        'File "<repo>/tools/faults.py", line 4',
        'File "<python>/lib/thing.py", line 5',
        "<home>/a file",
        "FileNotFoundError: '<path>'",
    ]
    assert "an early line" not in tail
    assert len(faults._tail("y" * 5000, made)) == faults.TAIL  # noqa: SLF001


@pytest.mark.parametrize(
    ("ended", "returned", "expected", "how"),
    [
        (None, 1, "no report", "exit 1: why"),
        (None, -6, "no report", "signal 6: why"),
        (1, -6, "cut short", "signal 6: why"),
        (0, 0, "cut short", "exit 0: why"),
    ],
)
def test_a_run_without_evidence_is_never_noticed_nor_clean(
    ended: int | None, returned: int, expected: str, how: str
) -> None:
    ran: list[dict[str, object]] = [
        {"phase": "started", "test": "t"},
        FAILED,
        {"phase": "stderr", "said": "why"},
    ]
    if ended is not None:
        ran.append({"phase": "end", "ended": ended, "collected": 2, "stopped": False})
    seen = faults.judged(ran, returned, PROVED)
    assert (seen.outcome, seen.test, seen.said) == (expected, "t", how)
    assert seen.outcome not in (faults.NOTICED, faults.UNNOTICED)


@pytest.mark.parametrize(
    ("second", "outcome", "said"),
    [
        ("assertion", "noticed", " | first run: no report, t, exit 1"),
        # A control that had no report keeps it: a second run doesn't clear it.
        ("passed", "no report", "exit 1"),
    ],
)
def test_a_second_run_does_not_hide_a_first_without_a_report(
    second: str, outcome: str, said: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    end = {"phase": "end", "ended": 0, "collected": 1, "stopped": False}
    ran = [{"phase": "started", "test": "t"}, {"phase": "done", "test": "t"}]
    failed = second == "assertion"
    step = FAILED if failed else {"phase": "call", "test": "t", "kind": "passed"}
    runs = iter(
        [
            (ran[:1], 1),
            ([*ran, step, {**end, "ended": int(failed)}], int(failed)),
        ]
    )
    monkeypatch.setattr(faults, "_run", lambda *_, **__: next(runs))
    seen = faults.outcome(Path("thing.py"), WRONG, PROVED)
    assert (seen.outcome, seen.said) == (outcome, said)


#: Every way to fail that doesn't count, then one that does, then one more test.
IN_SETUP = """
import pytest

@pytest.fixture
def one():
    import thing

    assert thing.limit() == 1

def test_setup(one):
    pass
"""
IN_TEARDOWN = """
import pytest

@pytest.fixture
def one():
    yield
    import thing

    assert thing.limit() == 1

def test_teardown(one):
    pass
"""
AT_LOADING = "import thing\n\nassert thing.limit() == 1\n"
EXPECTED_TO_FAIL = """
import pytest

def test_expected():
    import thing

    if thing.limit() != 1:
        pytest.xfail("known")
"""
#: The baseline below doesn't name it: its assertion proves nothing.
UNPROVED = "def test_unproved():\n    import thing\n\n    assert thing.limit() == 1\n"
ANOTHER_ERROR = """
def test_error():
    import thing

    if thing.limit() != 1:
        raise ValueError
"""
UNCOUNTED = {
    "test_a.py": IN_SETUP,
    "test_b.py": IN_TEARDOWN,
    "test_c.py": AT_LOADING,
    "test_d.py": EXPECTED_TO_FAIL,
    "test_e.py": UNPROVED,
    "test_f.py": ANOTHER_ERROR,
}
#: What the baseline passed: everything but the unproved one.
COUNTED = frozenset(
    f"tests/units/{name}"
    for name in (
        "test_a.py::test_setup",
        "test_b.py::test_teardown",
        "test_d.py::test_expected",
        "test_f.py::test_error",
        "test_g.py::test_limit",
        "test_h.py::test_nothing",
    )
)


def _full(
    path: Path, faulty: str, counts: frozenset[str] = frozenset()
) -> tuple[list[str], faults.Seen]:
    options = faults.RUNS[-1][0]
    of = faults.Baseline("", counts)
    ran = faults._run(path, faulty, options, 30, of=of)  # noqa: SLF001
    assert ran is not None
    started = [
        str(one["test"]).removeprefix("tests/units/").partition(".py")[0]
        for one in ran[0]
        if one["phase"] == "started"
    ]
    return started, faults.judged(*ran, faults.Baseline("", COUNTED))


def test_only_a_counted_assertion_stops_a_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {**UNCOUNTED, "test_g.py": FAILS, "test_h.py": PASSES}
    path = _with_files(tmp_path, monkeypatch, files)
    every, said = _full(path, WRONG)
    assert every == [f"test_{letter}" for letter in "abdefgh"]
    stopped, same = _full(path, WRONG, COUNTED)
    assert stopped == every[:-1]
    assert (same.outcome, same.test) == ("noticed", "tests/units/test_g.py::test_limit")
    assert same == said
    # A control, and a run without a counted failure, go to their end.
    assert _full(path, ast.unparse(ast.parse(MODULE)), COUNTED)[0] == [*every]


def test_a_failure_that_does_not_count_never_stops_a_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _with_files(tmp_path, monkeypatch, {**UNCOUNTED, "test_h.py": PASSES})
    started, seen = _full(path, WRONG, COUNTED)
    assert started == [f"test_{letter}" for letter in "abdefh"]
    assert seen.outcome == "raised"


def test_a_run_writes_no_tracebacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (PASSES,))
    given: list[tuple[str, ...]] = []

    def run(command: tuple[str, ...], **_: object) -> object:
        given.append(command)
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(faults.subprocess, "run", run)
    for options, _ in faults.RUNS:
        faults._run(path, WRONG, options, 30)  # noqa: SLF001
    assert ["--tb=no" in command for command in given] == [True, True]


def test_a_result_says_the_seconds_and_the_limit_of_each_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = iter([100.0, 100.44, 200.0, 202.0, 300.0, 420.04])
    monkeypatch.setattr(faults, "monotonic", lambda: next(clock))
    end = {"phase": "end", "ended": 1, "collected": 1, "stopped": False}
    ran = [{"phase": "started", "test": "t"}, FAILED, {"phase": "done", "test": "t"}]
    runs = iter([(ran[:1], 1), ([*ran, end], 1), None])
    monkeypatch.setattr(faults, "_run", lambda *_, **__: next(runs))
    seen = faults.outcome(Path("thing.py"), WRONG, PROVED)
    assert seen.outcome == "noticed"
    assert seen.runs == (faults.Took(0.4, 30), faults.Took(2.0, 120))
    late = faults.outcome(Path("thing.py"), WRONG, PROVED)
    assert (late.outcome, late.runs) == ("ran too long", (faults.Took(120.0, 30),))


#: Ends the process, if it comes to run with the fault.
DIES = """
import os

def test_dies():
    import thing

    if thing.limit() != 1:
        os._exit(1)
"""


def test_the_runs_of_a_fault_are_told_which_tests_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The quick run ends at a file that doesn't load; the second, at test_b."""
    files = {"test_a.py": AT_LOADING, "test_b.py": FAILS, "test_c.py": DIES}
    path = _with_files(tmp_path, monkeypatch, files)
    names = ("test_b.py::test_limit", "test_c.py::test_dies")
    base = faults.Baseline("", frozenset(f"tests/units/{name}" for name in names))
    seen = faults.outcome(path, WRONG, base)
    assert (seen.outcome, seen.test, len(seen.runs)) == (
        "noticed",
        "tests/units/test_b.py::test_limit",
        2,
    )


#: Two tests of which one's whole name is the start of the other's.
SHORT = "def test_limit():\n    import thing\n\n    assert thing.limit() == 1\n"
LONG = SHORT.replace("test_limit", "test_limit_more")
NAMED = "tests/units/test_a.py::test_limit"


@pytest.mark.parametrize(
    ("tests", "counted", "ran"),
    [
        ((SHORT, LONG), f"{NAMED}_more", 2),
        ((LONG, SHORT), NAMED, 2),
        ((SHORT, LONG), f"more/{NAMED}", 3),
        ((SHORT, LONG), "tests/units/test_b.py::test_limit", 3),
        ((SHORT, LONG), "test_limit", 3),
        ((SHORT, LONG), "tests/units/test_a.py", 3),
    ],
    ids=[
        "a part of the counted name",
        "the counted name is a part of it",
        "the end of the counted name",
        "the same function of another file",
        "the function alone",
        "the file alone",
    ],
)
def test_only_the_whole_name_of_a_test_counts(
    tests: tuple[str, str],
    counted: str,
    ran: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    files = {"test_a.py": "\n\n".join((*tests, PASSES))}
    path = _with_files(tmp_path, monkeypatch, files)
    assert len(_full(path, WRONG, frozenset({counted}))[0]) == ran


#: With the fault, the program's own assertion fails, not one of the tests.
CHECKED = "LIMIT = 1\n\n\ndef check():\n    assert LIMIT == 1\n"
CALLS_THE_CHECK = "def test_check():\n    import thing\n\n    thing.check()\n"
ASSERTS_LIMIT = "def test_limit():\n    import thing\n\n    assert thing.LIMIT == 1\n"


def test_an_assertion_of_the_program_never_stops_a_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"test_a.py": CALLS_THE_CHECK, "test_b.py": ASSERTS_LIMIT}
    path = _with_files(tmp_path, monkeypatch, files)
    path.write_text(CHECKED, "utf-8")
    counted = frozenset(
        {"tests/units/test_a.py::test_check", "tests/units/test_b.py::test_limit"}
    )
    fault = CHECKED.replace("LIMIT = 1", "LIMIT = 2")
    assert _full(path, fault, counted)[0] == ["test_a", "test_b"]


def test_a_missing_refusal_stops_a_run_like_any_assertion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    refuses = """
import pytest

def test_refused():
    import thing

    with pytest.raises(ZeroDivisionError):
        1 / (thing.limit() - 1)
"""
    path = _with_files(tmp_path, monkeypatch, {"test_a.py": refuses, "test_b.py": DIES})
    counted = frozenset({"tests/units/test_a.py::test_refused"})
    assert _full(path, WRONG, counted)[0] == ["test_a"]


_END: dict[str, object] = {"phase": "end", "collected": 1, "stopped": False}
_ONE: list[dict[str, object]] = [
    {"phase": "started", "test": "t"},
    {"phase": "done", "test": "t"},
]
#: What a run gave, by name; nothing is a run that took too long.
GAVE: dict[str, tuple[list[dict[str, object]], int] | None] = {
    "noticed": ([*_ONE, FAILED, {**_END, "ended": 1}], 1),
    "not noticed": (
        [*_ONE, {"phase": "call", "test": "t", "kind": "passed"}, {**_END, "ended": 0}],
        0,
    ),
    "raised": ([*_ONE, {**FAILED, "kind": "exception"}, {**_END, "ended": 1}], 1),
    "no report": (_ONE[:1], 1),
    "too long": None,
}


@pytest.mark.parametrize(
    ("given", "outcome"),
    [
        (("too long",), "ran too long"),
        (("raised", "too long"), "ran too long"),
        (("noticed",), "noticed"),
        (("raised", "noticed"), "noticed"),
        (("no report", "noticed"), "noticed"),
        (("not noticed",), "not noticed"),
        (("raised", "not noticed"), "raised"),
        (("raised", "raised"), "raised"),
        (("raised", "no report"), "no report"),
    ],
)
@pytest.mark.parametrize(
    ("baseline", "limits"), [(0.0, (30, 120)), (12.6, (51, 120)), (40.0, (120, 120))]
)
def test_every_result_says_the_seconds_and_the_limit_of_each_of_its_runs(
    given: tuple[str, ...],
    outcome: str,
    baseline: float,
    limits: tuple[int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = iter([10.0, 11.5, 20.0, 22.5])
    monkeypatch.setattr(faults, "monotonic", lambda: next(clock))
    runs = iter(given)
    allowed: list[object] = []

    def run(*asked: object, **_: object) -> object:
        allowed.append(asked[-1])
        return GAVE[next(runs)]

    monkeypatch.setattr(faults, "_run", run)
    base = faults.Baseline("", PROVED.passed, baseline)
    seen = faults.outcome(Path("thing.py"), WRONG, base)
    assert seen.outcome == outcome
    made = len(given)
    assert allowed == list(limits[:made])
    assert seen.runs == tuple(map(faults.Took, (1.5, 2.5), limits[:made]))


#: A made-up module with several faults, and a test that notices each.
SEVERAL = "LIMIT = 1\nOTHER = 2\n\n\ndef limit():\n    return LIMIT\n"
NOTICES = """
def test_values():
    import thing

    assert (thing.limit(), thing.OTHER) == (1, 2)
"""


def test_each_row_of_a_record_holds_its_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (NOTICES,))
    path.write_text(SEVERAL, "utf-8")
    record = tmp_path / "record"
    assert faults.run([str(record)]) == 0
    load: Callable[[str], dict[str, list[dict[str, float]]]] = json.loads
    runs = [load(line)["runs"] for line in record.read_text("utf-8").splitlines()]
    assert all(runs)
    assert {one["limit"] for row in runs for one in row} <= {30, 120}
    assert all(one["seconds"] > 0 for row in runs for one in row)


def _shard(path: Path, part: int, of: int) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    return faults.run([str(path), "--shard", f"{part}/{of}"])


def _rows(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


#: What GitHub tells the jobs of one run.
RUN = {"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "7", "GITHUB_RUN_ATTEMPT": "1"}


def _in_a_run(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in RUN.items():
        monkeypatch.setenv(key, value)


def _checked(folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Write the list of the checks that passed, as the static job does."""
    _recorded(monkeypatch)
    path = gate.where(folder, "checks")
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not check.main(["--without-faults", "--passed", str(path)])


def _made_up_shards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, of: int = 2
) -> Path:
    path = _made_up(tmp_path, monkeypatch, (NOTICES,))
    path.write_text(SEVERAL, "utf-8")
    _in_a_run(monkeypatch)
    folder = tmp_path / "tried"
    for part in range(1, of + 1):
        assert _shard(gate.where(folder, part), part, of) == 0
    _checked(folder, monkeypatch)
    return folder


def test_the_shards_together_try_every_fault_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch, of=3)
    total = len(faults.every())
    rows = [_rows(gate.where(folder, k)) for k in (1, 2, 3)]
    at = [[row["index"] for row in one if "control" not in row] for one in rows]
    assert at == [list(range(k, total, 3)) for k in range(3)]
    held = [[row["index"] for row in one if "control" in row] for one in rows]
    assert held == [[0], [1], []]
    assert gate.list_problems(folder, 3) == []


def test_a_shard_whose_control_fails_says_so_and_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = _made_up(tmp_path, monkeypatch, (READS_A_COMMENT,))
    path.write_text("# why\n" + MODULE, "utf-8")
    _in_a_run(monkeypatch)
    folder = tmp_path / "tried"
    assert _shard(gate.where(folder, 1), 1, 2) == 0
    assert _shard(gate.where(folder, 2), 2, 2) == 1
    assert "no evidence: the control of thing.py: noticed" in capsys.readouterr().out
    _checked(folder, monkeypatch)
    said = gate.list_problems(folder, 2)
    _refused_for(said, "the control of thing.py: noticed")


def test_without_the_option_the_record_is_as_before(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (NOTICES,))
    path.write_text(SEVERAL, "utf-8")
    record = tmp_path / "record"
    assert faults.run([str(record)]) == 0
    held, rows = _rows(record)[:2], _rows(record)[2:]
    assert len(rows) == len(faults.every())
    seen = ("outcome", "test", "phase", "said", "at", "runs")
    assert [set(row) for row in held] == [{"file", "control", *seen}] * 2
    assert set(rows[0]) == {"file", "fault", *seen}


def test_a_shard_with_nothing_to_try_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (NOTICES,))
    path.write_text(SEVERAL, "utf-8")
    assert _shard(tmp_path / "none", 99, 99) == 1


@pytest.mark.parametrize(
    "argv",
    [
        ["out", "--shard", "0/4"],
        ["out", "--shard", "5/4"],
        ["out", "--shard", "1/0"],
        ["out", "--shard", "-1/4"],
        ["out", "--shard", "a/4"],
        ["out", "--shard", "1"],
        ["out", "--shard", "1/4/2"],
        ["out", "--shard"],
        ["out", "--shard=1/4"],
        ["--shard", "1/4"],
        ["out", "more", "--shard", "1/4"],
    ],
)
def test_a_wrong_shard_is_refused_before_anything_runs(
    argv: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*_: object) -> int:
        msg = "tried something"
        raise AssertionError(msg)

    monkeypatch.setattr(faults, "main", forbidden)
    assert faults.run(argv) == 2


def _drop_shard(folder: Path) -> None:
    shutil.rmtree(gate.where(folder, 2).parent)


def _run_twice(folder: Path) -> None:
    gate.where(folder, 2).write_bytes(gate.where(folder, 1).read_bytes())


def _swapped(folder: Path) -> None:
    one, two = gate.where(folder, 1), gate.where(folder, 2)
    first, second = one.read_bytes(), two.read_bytes()
    one.write_bytes(second)
    two.write_bytes(first)


def _on_a_row(
    folder: Path, edit: Callable[[str], str], *, control: bool = False
) -> None:
    """Put ``edit`` of it in the place of shard 1's first row of that kind."""
    path = gate.where(folder, 1)
    lines = path.read_text("utf-8").splitlines(keepends=True)
    at = next(
        at
        for at, line in enumerate(lines)
        if ("control" in json.loads(line)) is control
    )
    lines[at] = edit(lines[at])
    path.write_text("".join(lines), "utf-8")


def _said_as(row: dict[str, object]) -> str:
    return f"{json.dumps(row)}\n"


def _add_a_row_again(folder: Path) -> None:
    _on_a_row(folder, lambda line: line + line)


def _empty_shard(folder: Path) -> None:
    gate.where(folder, 2).write_text("", "utf-8")


def _one_row_short(folder: Path) -> None:
    _on_a_row(folder, lambda _: "")


def _change(
    key: str, value: object, *, control: bool = False
) -> Callable[[Path], None]:
    def edit(line: str) -> str:
        return _said_as(json.loads(line) | {key: value})

    return lambda folder: _on_a_row(folder, edit, control=control)


def _without(key: str, *, control: bool = False) -> Callable[[Path], None]:
    def edit(line: str) -> str:
        row = json.loads(line)
        del row[key]
        return _said_as(row)

    return lambda folder: _on_a_row(folder, edit, control=control)


def _turned_into(key: str, value: object, *, control: bool) -> Callable[[Path], None]:
    """Pass a row of one kind off as the other."""

    def edit(line: str) -> str:
        row = json.loads(line)
        del row["control" if control else "fault"]
        return _said_as(row | {key: value})

    return lambda folder: _on_a_row(folder, edit, control=control)


def _control_missing(folder: Path) -> None:
    _on_a_row(folder, lambda _: "", control=True)


def _control_twice(folder: Path) -> None:
    _on_a_row(folder, lambda line: line + line, control=True)


def _again(line: str, key: str, value: str) -> str:
    """Say ``key`` a second time, first: the value that is taken stays right."""
    return line.replace("{", f'{{"{key}": {value}, ', 1)


def _twice(key: str, value: str, *, control: bool = False) -> Callable[[Path], None]:
    def edit(line: str) -> str:
        return _again(line, key, value)

    return lambda folder: _on_a_row(folder, edit, control=control)


def _one_shard_more(folder: Path) -> None:
    path = gate.where(folder, 3)
    path.parent.mkdir()
    path.write_bytes(gate.where(folder, 1).read_bytes())


def _a_file_more(folder: Path) -> None:
    (gate.where(folder, 1).parent / "other").write_text("", "utf-8")


def _merged_into_one_folder(folder: Path) -> None:
    for path in [*folder.glob("*/*")]:
        path.rename(folder / path.name)
        path.parent.rmdir()


def _not_json(folder: Path) -> None:
    gate.where(folder, 1).write_text("{", "utf-8")


def _not_a_row(folder: Path) -> None:
    gate.where(folder, 1).write_text("[]\n", "utf-8")


def _nothing_at_all(folder: Path) -> None:
    shutil.rmtree(folder)


#: The whole workflow, line for line, without blank lines and lines of comment.
#: Whatever isn't written here is refused: a key, a step, a spelling, a condition.
ALLOWED = """\
name: check
on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch: # measures a branch that has no pull request
permissions:
  contents: read
concurrency:
  group: check-${{ github.ref == 'refs/heads/main' && github.run_id || github.ref }}
  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}
jobs:
  static:
    name: static (${{ matrix.python }})
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    strategy:
      fail-fast: false
      matrix:
        python: ["3.12", "3.13"]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7.0.0
        with:
          python-version: ${{ matrix.python }}
      - run: pip install uv==0.12.23
      - run: uv sync --locked --python ${{ matrix.python }}
      - run: uv run --no-sync python tools/check.py --without-faults --passed tried-${{ matrix.python }}-checks.json
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: tried-${{ matrix.python }}-checks
          path: tried-${{ matrix.python }}-checks.json
          if-no-files-found: error
          overwrite: true
  faults:
    name: faults (${{ matrix.python }}, ${{ matrix.shard }})
    runs-on: ubuntu-24.04
    timeout-minutes: 25
    strategy:
      fail-fast: false
      matrix:
        python: ["3.12", "3.13"]
        shard: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7.0.0
        with:
          python-version: ${{ matrix.python }}
      - run: pip install uv==0.12.23
      - run: uv sync --locked --python ${{ matrix.python }}
      - run: uv run --no-sync python tools/faults.py tried-${{ matrix.python }}-${{ matrix.shard }}.jsonl --shard ${{ matrix.shard }}/10
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: tried-${{ matrix.python }}-${{ matrix.shard }}
          path: tried-${{ matrix.python }}-${{ matrix.shard }}.jsonl
          if-no-files-found: error
          overwrite: true
  check:
    name: check (${{ matrix.python }})
    needs: [static, faults]
    if: always()
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    strategy:
      fail-fast: false
      matrix:
        python: ["3.12", "3.13"]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7.0.0
        with:
          python-version: ${{ matrix.python }}
      - run: pip install uv==0.12.23
      - run: uv sync --locked --python ${{ matrix.python }}
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: tried-${{ matrix.python }}-*
          path: ${{ runner.temp }}/tried # one folder for each artifact
      - name: Every job and check passed, and every fault was tried once
        env:
          NEEDS: ${{ toJSON(needs) }}
        run: uv run --no-sync python tools/gate.py 10 "$RUNNER_TEMP/tried"
""".splitlines()  # noqa: E501
WORKFLOWS = ROOT / ".github" / "workflows"
WORKFLOW = (WORKFLOWS / "check.yml").read_text("utf-8")


def _as_allowed(text: str) -> bool:
    # Only printable ASCII: no other line break or blank that YAML could read.
    plain = all(one == "\n" or " " <= one <= "~" for one in text)
    said = [one for one in text.split("\n") if one and one.lstrip(" ")[:1] != "#"]
    return plain and said == ALLOWED


def test_the_workflow_is_the_one_that_is_allowed() -> None:
    assert [one.name for one in WORKFLOWS.iterdir()] == ["check.yml"]
    assert _as_allowed(WORKFLOW)
    assert _as_allowed(WORKFLOW + "\n  # a comment is free\n")


RUN_GATE = "        run: uv run --no-sync python tools/gate.py"
JUDGING = "      - name: Every job and check passed, and every fault was tried once\n"
BOTH = 'python: ["3.12", "3.13"]\n'


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (JUDGING, JUDGING + "        if: ${{ false }}\n"),
        (JUDGING, JUDGING + '        "if": ${{ false }}\n'),
        (JUDGING, JUDGING + "        'if': false\n"),
        (JUDGING, JUDGING + "        ? if\n        : false\n"),
        (JUDGING, JUDGING + "        <<: *off\n"),
        (JUDGING, JUDGING + "        continue-on-error: true\n"),
        (JUDGING, "      - {run: true, if: false}\n" + JUDGING),
        (JUDGING, "      - run: true\n" + JUDGING),
        (RUN_GATE, "        run: true #"),
        ('"$RUNNER_TEMP/tried"', '"$RUNNER_TEMP/tried" || true'),
        ('"$RUNNER_TEMP/tried"', '"$RUNNER_TEMP/tried"\n          || true'),
        ("        env:\n", "        env:\n          GITHUB_SHA: x\n"),
        ("jobs:\n", "defaults: &off {}\njobs:\n"),
        ("jobs:\n", "jobs: &all\n"),
        ("name: check\n", "name: check\n---\n"),
        ("    if: always()\n", '    "if": always()\n'),
        ("    if: always()\n", "    if: ${{ always() }}\n"),
        (BOTH, BOTH + "        exclude: [{python: '3.13'}]\n"),
        (BOTH, 'python: ["3.12"]\n'),
        ("9, 10]", "9]"),
        ("9, 10]", "9, 9]"),
        ("matrix.shard }}/10", "matrix.shard }}/9"),
        ("tools/gate.py 10", "tools/gate.py 9"),
        ("needs: [static, faults]", "needs: [faults]"),
        ("timeout-minutes: 25", "timeout-minutes: 90"),
        ("    branches: [main]\n", '    branches: [main, "work/**"]\n'),
        ("@3d3c42e5aac5ba805825da76410c181273ba90b1", "@v7"),
        ("--without-faults --passed", "lint --passed"),
        ("# one folder for each artifact", "\n          merge-multiple: true"),
        ("    name: check (", "    # off\u2028    if: false\n    name: check ("),
        ("    name: check (", "    # off\r    if: false\n    name: check ("),
    ],
)
def test_any_other_workflow_is_refused(old: str, new: str) -> None:
    assert old in WORKFLOW
    assert not _as_allowed(WORKFLOW.replace(old, new, 1))


def _controls(rows: int, different: int | None = None) -> str:
    """Give the count of a gate that didn't see each of the two controls once."""
    return (
        f"controls {rows}, {rows if different is None else different} different, of 2"
    )


def _refused_for(problems: list[str], *reasons: str) -> None:
    """Refused, for these reasons and no other."""
    assert all(any(one in said for one in reasons) for said in problems), problems
    assert all(any(one in said for said in problems) for one in reasons), problems


ONE, TWO = gate.name(1), gate.name(2)
MISSING = "FileNotFoundError"


def _tried_only(rows: int, different: int | None = None) -> str:
    """Give the count of a gate that didn't see each of the four faults once."""
    return f"tried {rows}, {rows if different is None else different} different, of 4"


NOT_OURS, NOT_HERE = "of another run or Python", "not of this list"
NOT_A_CONTROL = "not a control of this list"


@pytest.mark.parametrize(
    ("spoil", "reasons"),
    [
        (
            _drop_shard,
            (
                "no list: " + TWO,
                f"unreadable: {TWO} {MISSING}",
                _tried_only(2),
                _controls(1),
            ),
        ),
        (_run_twice, ("not of this part", _tried_only(4, 2), _controls(2, 1))),
        (_swapped, ("not of this part",)),
        (_add_a_row_again, (_tried_only(5, 4),)),
        (_empty_shard, (f"empty: {TWO}", _tried_only(2), _controls(1))),
        (_one_row_short, (_tried_only(3),)),
        (_change("outcome", "not noticed"), (f"{ONE}: not noticed",)),
        (_change("code", "another"), (NOT_HERE,)),
        (_change("fault", "another"), (NOT_HERE,)),
        (_change("of", 1), (NOT_HERE,)),
        (_change("of", 4.0), ("not a whole number", _tried_only(3))),
        (_change("index", 10_000), (NOT_HERE, _tried_only(4))),
        (_change("index", value=False), ("not a whole number", _tried_only(3))),
        (_change("part", value=True), ("not a whole number", _tried_only(3))),
        (_change("part", 2), ("not of this part",)),
        (_change("parts", 3), ("not of this part",)),
        (_change("python", "3.99"), (NOT_OURS,)),
        (_change("revision", "b" * 40), (NOT_OURS,)),
        (_change("run", "8"), (NOT_OURS,)),
        (_change("attempt", "2"), (NOT_OURS,)),
        (_change("attempt", "0"), (NOT_OURS,)),
        (_change("attempt", "one"), (NOT_OURS,)),
        (_change("attempt", 1), (NOT_OURS,)),
        (_change("extra", 1), ("other keys", _tried_only(3))),
        (_without("python"), ("other keys", _tried_only(3))),
        (_without("revision"), ("other keys", _tried_only(3))),
        (_without("run"), ("other keys", _tried_only(3))),
        (_without("attempt"), ("other keys", _tried_only(3))),
        (_without("part"), ("other keys", _tried_only(3))),
        (_without("test"), ("other keys", _tried_only(3))),
        (_twice("run", '"8"'), ("twice: run", _tried_only(2), _controls(1))),
        (
            _twice("outcome", '"not noticed"'),
            ("twice: outcome", _tried_only(2), _controls(1)),
        ),
        (_one_shard_more, ("not expected",)),
        (_a_file_more, ("not expected: other",)),
        (
            _merged_into_one_folder,
            ("no list", "not expected", MISSING, _tried_only(0), _controls(0)),
        ),
        (
            _not_json,
            (f"unreadable: {ONE} JSONDecodeError", _tried_only(2), _controls(1)),
        ),
        (_not_a_row, ("other keys", _tried_only(2), _controls(1))),
        (_nothing_at_all, ("no list", MISSING, _tried_only(0), _controls(0))),
        # The controls of the modules, counted apart from the faults.
        (_control_missing, (_controls(1),)),
        (_control_twice, (_controls(3, 2),)),
        (_change("outcome", "noticed", control=True), ("the control of",)),
        (_change("outcome", "raised", control=True), ("the control of",)),
        (_change("part", 2, control=True), ("not of this part",)),
        (_change("file", "gone.py", control=True), (NOT_A_CONTROL,)),
        (_change("code", "another", control=True), (NOT_A_CONTROL,)),
        (_change("control", value=False, control=True), (NOT_A_CONTROL,)),
        (_change("control", value=1, control=True), (NOT_A_CONTROL,)),
        (_change("index", 2, control=True), (NOT_A_CONTROL, _controls(2))),
        (_change("python", "3.99", control=True), (NOT_OURS,)),
        (_change("fault", "x", control=True), ("other keys", _controls(1))),
        (_without("revision", control=True), ("other keys", _controls(1))),
        (
            _twice("control", "false", control=True),
            ("twice: control", _tried_only(2), _controls(1)),
        ),
        (
            _turned_into("fault", "control", control=True),
            (NOT_HERE, f"{ONE}: not noticed", _tried_only(5, 4), _controls(1)),
        ),
        (
            _turned_into("control", value=True, control=False),
            (NOT_A_CONTROL, "the control of", _controls(3, 2), _tried_only(3)),
        ),
    ],
)
def test_the_gate_refuses_an_incomplete_list(
    spoil: Callable[[Path], None],
    reasons: tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    assert gate.list_problems(folder, 2) == []
    spoil(folder)
    _refused_for(gate.list_problems(folder, 2), *reasons)


def _no_list_of_checks(folder: Path) -> None:
    shutil.rmtree(gate.where(folder, "checks").parent)


def _say(key: str, value: object) -> Callable[[Path], None]:
    def done(folder: Path) -> None:
        path = gate.where(folder, "checks")
        said = json.loads(path.read_text("utf-8")) | {key: value}
        path.write_text(json.dumps(said), "utf-8")

    return done


def _said_nothing(folder: Path) -> None:
    gate.where(folder, "checks").write_text("[]", "utf-8")


RAN = sorted(set(check.CHECKS) - {"faults"})


def _checks_twice(key: str, value: str) -> Callable[[Path], None]:
    def done(folder: Path) -> None:
        path = gate.where(folder, "checks")
        path.write_text(_again(path.read_text("utf-8"), key, value), "utf-8")

    return done


@pytest.mark.parametrize(
    ("spoil", "reasons"),
    [
        (_no_list_of_checks, ("no list", f"checks: unreadable {MISSING}")),
        (_say("passed", RAN[1:]), ("checks: passed",)),
        (_say("passed", [*RAN, "faults"]), ("checks: passed",)),
        (_say("passed", [*RAN, RAN[0]]), ("checks: passed",)),
        (_say("passed", []), ("checks: passed",)),
        (_say("passed", None), ("checks: passed",)),
        (_say("python", "3.99"), (f"checks: {NOT_OURS}",)),
        (_say("revision", "b" * 40), (f"checks: {NOT_OURS}",)),
        (_say("run", "8"), (f"checks: {NOT_OURS}",)),
        (_say("attempt", "2"), (f"checks: {NOT_OURS}",)),
        (_say("attempt", ""), (f"checks: {NOT_OURS}",)),
        (_say("part", 1), ("checks: other keys",)),
        (_checks_twice("run", '"8"'), ("twice: run",)),
        (_checks_twice("passed", "[]"), ("twice: passed",)),
        (_said_nothing, ("checks: other keys",)),
    ],
)
def test_the_gate_refuses_without_every_check_of_its_version(
    spoil: Callable[[Path], None],
    reasons: tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    assert gate.list_problems(folder, 2) == []
    spoil(folder)
    _refused_for(gate.list_problems(folder, 2), *reasons)


def test_a_list_of_an_earlier_attempt_is_accepted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "3")
    assert gate.list_problems(folder, 2) == []


@pytest.mark.parametrize("key", RUN)
def test_a_gate_that_cannot_tell_its_own_run_refuses(
    key: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    assert gate.list_problems(folder, 2) == []
    monkeypatch.delenv(key)
    _refused_for(gate.list_problems(folder, 2), "can't tell which run")


JOBS = {"static": {"result": "success"}, "faults": {"result": "success"}}


def test_the_gate_passes_only_when_every_job_passed() -> None:
    assert gate.job_problems(JOBS) == []


@pytest.mark.parametrize("job", JOBS)
@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped", "", None])
def test_the_gate_refuses_a_job_that_did_not_pass(job: str, result: str | None) -> None:
    said = gate.job_problems({**JOBS, job: {"result": result}})
    assert said == [f"job {job}: {result or 'missing'}"]


@pytest.mark.parametrize("job", JOBS)
def test_the_gate_refuses_a_missing_job(job: str) -> None:
    said = gate.job_problems({n: one for n, one in JOBS.items() if n != job})
    assert said == [f"job {job}: missing"]


def test_a_list_of_another_version_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    assert gate.list_problems(folder, 2) == []
    other = gate.name(1).replace(gate.VERSION, "3.99")
    gate.where(folder, 1).parent.rename(folder / other)
    reasons = ("no list: " + ONE, "not expected", MISSING, _tried_only(2), _controls(1))
    _refused_for(gate.list_problems(folder, 2), *reasons)


def test_a_stopped_shard_shows_how_far_it_came_and_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (NOTICES,))
    path.write_text(SEVERAL, "utf-8")
    folder = tmp_path / "tried"
    last = faults.every()[-1][2]
    real = faults.outcome

    def stops(where: Path, faulty: str, base: faults.Baseline) -> object:
        if faulty == last:
            raise OSError
        return real(where, faulty, base)

    _in_a_run(monkeypatch)
    monkeypatch.setattr(faults, "outcome", stops)
    paths = [gate.where(folder, 1), gate.where(folder, 2)]
    argvs = [[str(one), "--shard", f"{part}/2"] for part, one in enumerate(paths, 1)]
    for listed, argv in zip(paths, argvs, strict=True):
        listed.parent.mkdir(parents=True)
        with contextlib.suppress(OSError):
            faults.run(argv)
    _checked(folder, monkeypatch)
    kept = [row for one in paths for row in _rows(one)]
    assert len(kept) == len(faults.controls()) + len(faults.every()) - 1
    total = len(faults.every())
    said = gate.list_problems(folder, 2)
    assert said == [f"tried {total - 1}, {total - 1} different, of {total}"]
    # With the missing row there, the same surroundings pass.
    monkeypatch.setattr(faults, "outcome", real)
    stopped = argvs[(total - 1) % 2]
    assert faults.run(stopped) == 0
    assert gate.list_problems(folder, 2) == []


@pytest.mark.parametrize(
    ("argv", "left_out"), [([], set()), (["--without-faults"], {"faults"})]
)
def test_the_check_leaves_out_only_the_faults_when_asked(
    argv: list[str], left_out: set[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[str] = []

    def passed(name: str) -> tuple[str, bool, str]:
        ran.append(name)
        return name, True, ""

    monkeypatch.setattr(check, "run", passed)
    assert not check.main(argv)
    assert sorted(ran) == sorted(set(check.CHECKS) - left_out)


def _recorded(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    ran: list[str] = []

    def passed(name: str) -> tuple[str, bool, str]:
        ran.append(name)
        return name, True, ""

    monkeypatch.setattr(check, "run", passed)
    return ran


@pytest.mark.parametrize(
    "names", [["mypy"], ["lint", "format"], ["faults"], ["tests", "tests"]]
)
def test_named_checks_run_alone_and_are_not_the_gate(
    names: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    ran = _recorded(monkeypatch)
    assert not check.main(names)
    assert sorted(ran) == sorted(set(names))
    assert "not the gate" in capsys.readouterr().out


def test_a_named_check_that_fails_still_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(check, "run", lambda name: (name, False, "broken"))
    assert check.main(["lint"]) == 1


def test_a_run_without_names_does_not_say_it_is_partial(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _recorded(monkeypatch)
    assert not check.main([])
    assert "not the gate" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "argv",
    [
        ["--without-fault"],
        ["-h"],
        ["nope"],
        ["mypy", "nope"],
        ["--without-faults", "mypy"],
        [""],
    ],
)
def test_the_check_refuses_an_unknown_name_and_runs_nothing(
    argv: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    ran = _recorded(monkeypatch)
    assert check.main(argv) == 2
    assert ran == []
    said = capsys.readouterr().out
    assert all(name in said for name in check.CHECKS)


@pytest.mark.parametrize("argv", [["--without-faults"], ["lint"]])
def test_a_run_that_leaves_checks_out_says_so(
    argv: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _recorded(monkeypatch)
    assert not check.main(argv)
    assert "not the gate" in capsys.readouterr().out


def test_only_the_checks_that_passed_are_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _in_a_run(monkeypatch)
    monkeypatch.setattr(check, "run", lambda name: (name, name != "lint", "said"))
    listed = tmp_path / "passed"
    assert check.main(["--without-faults", "--passed", str(listed)]) == 1
    said = json.loads(listed.read_text("utf-8"))
    assert said == {
        "python": gate.VERSION,
        "revision": "a" * 40,
        "run": "7",
        "attempt": "1",
        "passed": [name for name in check.CHECKS if name not in ("lint", "faults")],
    }


@pytest.mark.parametrize(
    "argv",
    [
        ["--passed", "out"],
        ["lint", "--passed", "out"],
        ["--without-faults", "--passed"],
        ["--without-faults", "--passed", "--without-faults"],
        ["--without-faults", "--passed", "out", "lint"],
    ],
)
def test_a_list_of_checks_comes_only_from_the_whole_static_run(
    argv: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ran = _recorded(monkeypatch)
    assert check.main(argv) == 2
    assert ran == []


def test_the_two_runs_of_mypy_have_a_cache_each() -> None:
    (checked,) = check.CHECKS["mypy"]
    caches = [
        command[command.index("--cache-dir") + 1]
        for command in (checked, check.REFUSE_MYPY)
    ]
    assert caches[0] != caches[1]


@pytest.mark.parametrize(
    ("cores", "parts", "expected"), [(4, 1, 2), (12, 1, 6), (1, 1, 2), (4, 10, 4)]
)
def test_only_a_shard_takes_every_core(
    cores: int, parts: int, expected: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(faults.os, "cpu_count", lambda: cores)
    assert faults.workers(parts) == expected


PROGRAM_RETURNS = MODULE.replace("return LIMIT", "return RuntimeError(LIMIT)")
SAYS = """
from fixed import said

def test_one_call():
    import thing

    def refuses():
        if thing.limit() == 1:
            raise RuntimeError(1)
        return thing.limit()

    assert said(refuses).endswith("1")
"""


#: Frozen without the fault; with it the value is taken, and nothing is raised.
OPEN_WITH_THE_FAULT = """
from dataclasses import dataclass

from fixed import assert_fixed

def test_one_call():
    import thing

    @dataclass(frozen=thing.LIMIT == 1, slots=True)
    class Answer:
        extra: int = 0

    assert_fixed(Answer())
"""


@pytest.mark.parametrize(
    ("suite", "fault", "at"),
    [
        (ITS_OWN_CALL, PROGRAM_RAISES, "units/test_0.py:7"),
        (ITS_OWN_CALL, PROGRAM_RETURNS, "units/test_0.py:7"),
        (SAYS, PROGRAM_RETURNS, "units/test_0.py:12"),
        (OPEN_WITH_THE_FAULT, WRONG, "units/test_0.py:13"),
    ],
    ids=["gives, it raises", "gives, it returns", "said, it returns", "fixed, open"],
)
def test_a_helper_names_the_line_that_called_it(
    suite: str,
    fault: str,
    at: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = (faults.ROOT / "tests" / "units" / "fixed.py").read_text("utf-8")
    path = _made_up(tmp_path, monkeypatch, (suite,))
    (tmp_path / "tests" / "units" / "fixed.py").write_text(helper, "utf-8")
    seen = _tried(path, fault)
    assert (seen.outcome, seen.at) == ("noticed", at)


def _raises(error: BaseException) -> None:
    raise error


def _returns(value: object) -> object:
    return value


def test_gives_answers_only_what_was_returned_and_no_exception() -> None:
    assert fixed.gives(_returns, 1) == 1
    with pytest.raises(AssertionError, match=r"^KeyError: 'gone'"):
        fixed.gives(_raises, KeyError("gone"))
    with pytest.raises(AssertionError, match="returned, not raised"):
        fixed.gives(_returns, KeyError("gone"))


def test_said_tells_what_was_raised_from_what_was_returned() -> None:
    assert fixed.said(_returns, 1) == "made"
    assert fixed.said(_raises, KeyError("gone")) == "KeyError: 'gone'"
    returned = fixed.said(_returns, KeyError("gone"))
    assert returned == "an exception was returned, not raised"


#: A test that reads a comment: the same code written back has none.
READS_A_COMMENT = """
from pathlib import Path

def test_reads():
    import thing

    assert "# why" in Path(thing.__file__).read_text()
    assert thing.limit() == 1
"""


@pytest.mark.parametrize(
    ("suite", "expected"),
    [
        (FAILS, (0, "faults: 2 of 2 noticed by a test")),
        (READS_A_COMMENT, (1, "no evidence: the control of thing.py: noticed")),
    ],
    ids=["the control is clean", "the control fails"],
)
def test_each_module_is_written_back_without_a_fault(
    suite: str,
    expected: tuple[int, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    failed, said = expected
    path = _made_up(tmp_path, monkeypatch, (suite,))
    path.write_text("# why\n" + MODULE, "utf-8")
    record = tmp_path / "record"
    assert faults.main(str(record)) == failed
    printed = capsys.readouterr().out
    assert said in printed
    assert ("noticed by a test" in printed) is (not failed)
    rows = [json.loads(line) for line in record.read_text("utf-8").splitlines()]
    controls = {row["file"]: row["outcome"] for row in rows if "control" in row}
    assert set(controls) == {"__init__.py", "thing.py"}
    assert controls["thing.py"] == ("noticed" if failed else "not noticed")


ONLY_PASSES = """
def test_passes():
    import thing

    assert thing.limit() == 1
"""


@pytest.mark.parametrize(
    "shortened",
    [
        lambda _all: [],
        lambda every: every[1:],
        lambda every: [*every, every[0]],
    ],
    ids=["no control", "one module less", "one twice"],
)
def test_every_module_has_exactly_one_control(
    shortened: Callable[[list[tuple[Path, str, str]]], list[tuple[Path, str, str]]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up(tmp_path, monkeypatch, (ONLY_PASSES,))
    made = shortened(faults.controls())
    monkeypatch.setattr(faults, "controls", lambda: made)
    assert faults.main() == 1
    assert "not one control for every module" in capsys.readouterr().out


def _split(monkeypatch: pytest.MonkeyPatch, *starts: str) -> None:
    parts = tuple((start,) for start in starts)
    monkeypatch.setattr(faults, "PARTS", parts, raising=False)


def _made_up_parts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **suite: str
) -> Path:
    """Make test files by name, each the only file of its part, in this order."""
    files = {f"{name}.py": text for name, text in suite.items()}
    path = _with_files(tmp_path, monkeypatch, files)
    _split(monkeypatch, *suite)
    return path


def _main_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str, dict[str, dict[str, object]]]:
    """Run the tool; give its answer, what it printed and the rows of ``thing``."""
    record = tmp_path / "record"
    answer = faults.main(str(record))
    rows = _rows(record) if record.exists() else []
    kept = {
        str(row.get("fault", "control")): row
        for row in rows
        if row["file"] == "thing.py"
    }
    return answer, capsys.readouterr().out, kept


def _every_test_file() -> list[str]:
    units = faults.ROOT / "tests" / "units"
    found = {*units.rglob("test_*.py"), *units.rglob("*_test.py")}
    return sorted(one.relative_to(faults.ROOT).as_posix() for one in found)


def test_every_test_file_of_the_tree_is_in_exactly_one_part() -> None:
    parts = faults.files()
    assert len(parts) == 5
    assert all(parts)
    assert sorted(one for part in parts for one in part) == _every_test_file()


def test_a_file_of_the_other_pytest_name_is_in_a_part(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _with_files(tmp_path, monkeypatch, {"test_a.py": PASSES, "b_test.py": PASSES})
    _split(monkeypatch, "test_", "")
    assert faults.files() == [["tests/units/test_a.py"], ["tests/units/b_test.py"]]


def test_a_file_is_of_the_part_with_its_longest_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The order of the parts is that of their runs, not of who takes a file."""
    names = ("test_a.py", "test_a_b.py", "test_c.py")
    _with_files(tmp_path, monkeypatch, dict.fromkeys(names, PASSES))
    _split(monkeypatch, "", "test_a", "test_a_b")
    held = [[f"tests/units/{one}"] for one in ("test_c.py", "test_a.py", "test_a_b.py")]
    assert faults.files() == held


def test_a_file_in_no_part_is_no_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _with_files(tmp_path, monkeypatch, {"test_a.py": FAILS, "test_b.py": PASSES})
    _split(monkeypatch, "test_a")
    assert faults.main() == 1
    said = capsys.readouterr().out
    assert said == "no evidence: tests/units/test_b.py is in 0 parts\n"


def test_a_file_in_two_parts_is_no_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _with_files(tmp_path, monkeypatch, {"test_a.py": FAILS, "test_b.py": PASSES})
    a, b = "tests/units/test_a.py", "tests/units/test_b.py"
    monkeypatch.setattr(faults, "files", lambda: [[a, b], [b]], raising=False)
    assert faults.main() == 1
    assert capsys.readouterr().out == f"no evidence: {b} is in 2 parts\n"


def test_an_empty_part_is_no_baseline_and_never_the_whole_suite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _with_files(tmp_path, monkeypatch, {"test_a.py": FAILS, "test_b.py": PASSES})
    _split(monkeypatch, "test_a", "test_z", "")
    assert faults.main() == 1
    said = capsys.readouterr().out
    assert said == "no passing baseline: no test file (part 2 of 3)\n"


def test_a_fault_that_only_the_last_part_notices_is_noticed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up_parts(
        tmp_path, monkeypatch, test_a=OWN_PASSES, test_b=OWN_PASSES, test_c=FAILS
    )
    answer, _, rows = _main_rows(tmp_path, capsys)
    control = rows.pop("control")
    assert answer == 0
    assert {row["outcome"] for row in rows.values()} == {"noticed"}
    assert {row["test"] for row in rows.values()} == {
        "tests/units/test_c.py::test_limit"
    }
    # A control is clean only when all parts let it pass.
    assert (control["outcome"], len(cast("list[object]", control["runs"]))) == (
        "not noticed",
        3,
    )


def test_a_control_that_fails_in_one_part_only_spoils_the_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = _made_up_parts(
        tmp_path, monkeypatch, test_a=OWN_PASSES, test_b=READS_A_COMMENT
    )
    path.write_text("# why\n" + MODULE, "utf-8")
    answer, said, rows = _main_rows(tmp_path, capsys)
    control = rows["control"]
    assert answer == 1
    assert "no evidence: the control of thing.py: noticed" in said
    assert control["test"] == "tests/units/test_b.py::test_reads"
    assert len(cast("list[object]", control["runs"])) == 2


@pytest.mark.parametrize(
    ("first", "runs"),
    [(OWN_PASSES, 2), (RAISES, 3)],
    ids=["after one that passed", "after one that raised"],
)
def test_a_part_that_runs_too_long_is_never_noticed(
    first: str, runs: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up_parts(
        tmp_path, monkeypatch, test_a=first, test_b=SLOW, test_c=FAILS
    )
    bases = faults.baselines()
    monkeypatch.setattr(faults, "RUNS", ((("-qx",), 5), (("-q",), 5)))
    monkeypatch.setattr(faults, "SLOWER", 0)
    seen = faults.outcome(path, WRONG, *bases)
    # The third part would notice it; in neither case does a run come to it.
    assert (seen.outcome, len(seen.runs)) == ("ran too long", runs)


#: Of the module; with the fault its process ends, the first time or every time.
DIES_ONCE = """
import os
from pathlib import Path

def test_once():
    import thing

    if thing.limit() != 1:
        seen = Path(__file__).with_name("seen_{0}")
        first = not seen.exists()
        seen.write_text("")
        if first:
            os._exit(1)
        assert {1}
"""
#: Ends the run, or the process, while the file is loaded: no load failure.
AT_LOAD = (
    "import thing\n\nif thing.LIMIT != 1:\n    {0}\n\n\ndef test_none():\n    pass\n"
)
BROKE_AROUND = SETUP.replace("def test_one(one):", "def test_around(one):")


def _of_parts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *suite: str
) -> faults.Seen:
    names = ("test_a", "test_b", "test_c")[: len(suite)]
    files = dict(zip(names, suite, strict=True))
    path = _made_up_parts(tmp_path, monkeypatch, **files)
    bases = faults.baselines()
    assert [one.why for one in bases] == [""] * len(suite)
    return faults.outcome(path, WRONG, *bases)


def _failed_in(part: str) -> str:
    return f"tests/units/{part}.py::test_limit"


# What one part breaks or hangs, no assertion of another part makes up for.
@pytest.mark.parametrize(
    ("suite", "expected", "runs"),
    [
        ((GONE, FAILS), "no report", 2),
        ((STOPPED, FAILS), "cut short", 2),
        ((VANISHES, FAILS), "no tests", 2),
        ((STOPS, GONE, FAILS), "no report", 3),
        ((DIES_ONCE.format("a", "True"), FAILS), "no report", 2),
        ((AT_LOAD.format("raise KeyboardInterrupt"), FAILS), "cut short", 2),
        ((AT_LOAD.format("raise SystemExit(3)"), FAILS), "cut short", 2),
        ((AT_LOAD.format("__import__('os')._exit(1)"), FAILS), "no report", 2),
    ],
    ids=[
        "its process dies",
        "it is interrupted",
        "its tests are gone",
        "it dies in the second run",
        "it dies once, then passes",
        "it is interrupted while loading",
        "it exits while loading",
        "it dies while loading",
    ],
)
def test_a_part_that_is_lost_is_never_overruled(
    suite: tuple[str, ...],
    expected: str,
    runs: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = _of_parts(tmp_path, monkeypatch, *suite)
    assert (seen.outcome, len(seen.runs)) == (expected, runs)


def test_a_part_that_dies_once_and_then_asserts_is_noticed_and_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Today's rule for one and the same fault: the second run of that part."""
    suite = (DIES_ONCE.format("a", "False"), PASSES)
    seen = _of_parts(tmp_path, monkeypatch, *suite)
    assert (seen.outcome, seen.test, len(seen.runs)) == (
        "noticed",
        "tests/units/test_a.py::test_once",
        2,
    )
    assert "| first run: no report, tests/units/test_a.py::test_once" in seen.said


# A part that didn't load, or that raised, doesn't keep an assertion from counting:
# today's rule, where one run of all tests goes on after a file that didn't load.
@pytest.mark.parametrize(
    "broken",
    [STOPS, RAISES, BROKE_AROUND],
    ids=["does not load", "raises", "breaks around a test"],
)
def test_a_part_that_fails_otherwise_does_not_stop_another_from_noticing(
    broken: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _of_parts(tmp_path, monkeypatch, broken, FAILS)
    # The quick run ends at the first part; both are then run again.
    assert (seen.outcome, seen.test, len(seen.runs)) == (
        "noticed",
        _failed_in("test_b"),
        3,
    )


# A run ends at the first assertion: what comes after it isn't run, as today.
@pytest.mark.parametrize("later", [GONE, SLOW], ids=["would die", "would hang"])
def test_a_part_after_the_one_that_notices_is_not_run(
    later: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _of_parts(tmp_path, monkeypatch, FAILS, later)
    assert (seen.outcome, len(seen.runs)) == ("noticed", 1)


@pytest.mark.parametrize(
    ("suite", "expected", "runs"),
    [
        ((RAISES, OWN_PASSES), "raised", 3),
        ((OWN_PASSES, RAISES), "raised", 4),
        ((STOPS, RAISES), "raised", 3),
        ((RAISES, STOPS), "raised", 3),
        ((STOPS, OWN_PASSES), "did not load", 3),
        ((GONE, RAISES), "no report", 2),
        ((RAISES, GONE), "no report", 3),
    ],
    ids=[
        "raised, then passed",
        "passed, then raised",
        "not loaded, then raised",
        "raised, then not loaded",
        "not loaded, then passed",
        "died, then raised",
        "raised, then died",
    ],
)
def test_not_noticed_only_when_every_part_lets_it_pass(
    suite: tuple[str, str],
    expected: str,
    runs: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _made_up_parts(tmp_path, monkeypatch, test_a=suite[0], test_b=suite[1])
    seen = faults.outcome(path, WRONG, *faults.baselines())
    assert (seen.outcome, len(seen.runs)) == (expected, runs)


def test_the_modules_own_part_goes_first_then_the_others_in_their_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _made_up_parts(
        tmp_path,
        monkeypatch,
        test_a=PASSES,
        test_b="import dotmac_core.thing\n",
        test_c=PASSES,
        test_d_thing="import dotmac_core.thing\n",
    )
    target = faults.SOURCE / "dotmac_core" / "thing.py"
    asked: list[tuple[str, int]] = []

    def run(*given: object, **more: object) -> tuple[list[dict[str, object]], int]:
        (name,) = cast("faults.Baseline", more["of"]).tests
        asked.append((name.removeprefix("tests/units/"), cast("int", given[-1])))
        return _report("t"), 0

    monkeypatch.setattr(faults, "_run", run)
    bases = [
        faults.Baseline("", frozenset({"t"}), seconds, tests=(f"tests/units/{name}",))
        for name, seconds in (
            ("test_a.py", 20.0),
            ("test_b.py", 1.0),
            ("test_c.py", 10.0),
            ("test_d_thing.py", 25.0),
        )
    ]
    assert faults.outcome(target, WRONG, *bases).outcome == "not noticed"
    # The others as they are given, which is the order of the parts, whatever
    # their baselines took here; each run's limit is four times its own.
    assert asked == [
        ("test_d_thing.py", 100),
        ("test_a.py", 80),
        ("test_b.py", 30),
        ("test_c.py", 40),
    ]


#: Of the module; with the fault its tests are gone the first time, not the second.
GONE_ONCE = """
from pathlib import Path

import thing

seen = Path(__file__).with_name("seen")
if thing.LIMIT == 1 or seen.exists():

    def test_limit():
        assert thing.LIMIT == 1
else:
    seen.write_text("")
"""


def test_a_part_whose_tests_are_gone_once_and_then_assert_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _of_parts(tmp_path, monkeypatch, GONE_ONCE, PASSES)
    assert (seen.outcome, len(seen.runs)) == ("noticed", 2)
    assert "| first run: no tests" in seen.said


def test_a_part_without_a_passing_baseline_stops_the_run_and_is_named(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up_parts(tmp_path, monkeypatch, test_a=PASSES, test_b=STOPS_NOW)
    assert faults.main() == 1
    said = capsys.readouterr().out
    assert said.startswith("no passing baseline: ")
    assert said.endswith("(part 2 of 2)\n")


def test_a_list_without_a_fault_proves_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = _made_up(tmp_path, monkeypatch, (PASSES,))
    path.write_text("def limit():\n    pass\n", "utf-8")
    assert faults.main() == 1
    assert "no evidence: no fault to try" in capsys.readouterr().out


def _report(*ran: str, **end: object) -> list[dict[str, object]]:
    """Make a report: each name passed its call; ``name?`` then wasn't verified."""
    report: list[dict[str, object]] = []
    for one in ran:
        test = one.removesuffix("?")
        report += [
            {"phase": "started", "test": test},
            {"phase": "call", "test": test, "kind": "passed", "said": ""},
            {"phase": "done", "test": test},
        ]
        if one != test:
            after = {"phase": "teardown", "kind": "unverified", "said": ""}
            report.append(after | {"test": test})
    said = {"phase": "end", "ended": 0, "stopped": False, "collected": len(ran)}
    return [*report, said | end]


@pytest.mark.parametrize(
    ("report", "whole"),
    [
        (_report("t", "u"), True),
        (_report("t", "u", "b?"), False),
        (_report("u"), False),
        (_report("u", "b?"), False),
        (_report("u", "c"), False),
        (_report("t", "u", "c"), False),
        (_report("t", "u", ended=1, stopped=True), False),
    ],
    ids=[
        "the same",
        "one more, not verified",
        "a test is gone",
        "gone, and another skips in teardown",
        "replaced by another",
        "one more",
        "stopped without a failure",
    ],
)
def test_not_noticed_is_asked_of_the_tests_that_passed_by_name(
    report: list[dict[str, object]], *, whole: bool
) -> None:
    base = faults.Baseline("", passed=frozenset({"t", "u"}))
    seen = faults.judged(report, int(str(report[-1]["ended"])), base)
    assert (seen.outcome == faults.UNNOTICED) is whole


#: Passes only in a run with the seed of the tool.
SEEDED = """
import os

def test_seed():
    assert os.environ.get("PYTHONHASHSEED") == "0"
"""


def test_every_run_of_the_tool_has_one_hash_seed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The tool as it starts under a parent that has a seed of its own.
    tool = faults.__file__
    monkeypatch.setenv("PYTHONHASHSEED", "7")
    monkeypatch.setattr(faults, "CLEAN", runpy.run_path(tool)["CLEAN"])
    path = _made_up(tmp_path, monkeypatch, (SEEDED,))
    base = faults.baseline()
    assert base.why == ""
    # A run with a fault has the seed too: with another, the test would fail.
    assert faults.outcome(path, WRONG, base).outcome == faults.UNNOTICED


def test_the_unit_tests_have_the_same_names_in_every_run() -> None:
    command = [*faults.PYTEST[:5], "-q", "--collect-only", "tests/units"]
    with ThreadPoolExecutor() as pool:
        ran = pool.map(
            lambda seed: _ran(command, {**faults.CLEAN, "PYTHONHASHSEED": seed}),
            "1234",
        )
        names = [
            [line for line in one.stdout.splitlines() if "::" in line] for one in ran
        ]
    assert names[0]
    assert not [line for line in names[0] if " at 0x" in line]
    assert names[1:] == names[:1] * 3


HIDES_ITSELF = """
def test_limit():
    __tracebackhide__ = True
    import thing

    assert thing.limit() == 1
"""
HIDES_ITS_FILE = """
__tracebackhide__ = True

def test_limit():
    import thing

    assert thing.limit() == 1
"""


@pytest.mark.parametrize(
    ("suite", "at"),
    [(HIDES_ITSELF, "units/test_0.py:6"), (HIDES_ITS_FILE, "units/test_0.py:7")],
    ids=["a test", "a whole file"],
)
def test_a_test_that_hides_its_frame_keeps_its_line(
    suite: str, at: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (suite,))
    seen = _tried(path, WRONG)
    assert (seen.outcome, seen.at) == ("noticed", at)


@pytest.mark.parametrize("part", [1, 2])
@pytest.mark.parametrize(
    "shortened",
    [
        lambda _all: [],
        lambda every: every[1:],
        lambda every: every[:1],
        lambda every: [*every, every[0]],
        lambda every: every[::-1],
    ],
    ids=["no control", "the first less", "the last less", "one twice", "another order"],
)
def test_a_shard_asks_that_the_controls_are_complete(
    shortened: Callable[[list[tuple[Path, str, str]]], list[tuple[Path, str, str]]],
    part: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up(tmp_path, monkeypatch, (ONLY_PASSES,))
    made = shortened(faults.controls())
    monkeypatch.setattr(faults, "controls", lambda: made)
    listed = tmp_path / "tried"
    assert _shard(listed, part, 2) == 1
    assert "not one control for every module" in capsys.readouterr().out


def test_a_shard_without_a_fault_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = _made_up(tmp_path, monkeypatch, (PASSES,))
    path.write_text("def limit():\n    pass\n", "utf-8")
    assert _shard(tmp_path / "tried", 1, 2) == 1
    assert "nothing to try" in capsys.readouterr().out


def _run_as(record: Path, part: int) -> int:
    """Run the whole list, or shard ``part`` of two."""
    return _shard(record, part, 2) if part else faults.run([str(record)])


@pytest.mark.parametrize("part", [0, 2], ids=["the whole run", "a shard"])
def test_a_control_under_the_name_of_a_fault_is_still_a_control(
    part: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = _made_up(tmp_path, monkeypatch, (ONLY_PASSES,))
    made = [
        (one, "line 2: 1 -> 2", WRONG if one == path else text)
        for one, _, text in faults.controls()
    ]
    monkeypatch.setattr(faults, "controls", lambda: made)
    record = tmp_path / "record"
    assert _run_as(record, part) == 1
    printed = capsys.readouterr().out
    assert "no evidence: the control of thing.py: noticed" in printed
    assert "noticed by a test" not in printed
    held = {row["file"]: row["outcome"] for row in _rows(record) if "control" in row}
    assert held["thing.py"] == "noticed"


@pytest.mark.parametrize("part", [0, 1], ids=["the whole run", "a shard"])
def test_a_fault_described_as_a_control_is_still_a_fault(
    part: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up(tmp_path, monkeypatch, (ONLY_PASSES,))

    def described(text: str) -> Iterator[tuple[str, str]]:
        if text:
            yield "control", text
            yield "another", WRONG

    monkeypatch.setattr(faults, "faults", described)
    record = tmp_path / "record"
    assert _run_as(record, part) == 1
    printed = capsys.readouterr().out
    assert "not noticed: thing.py control" in printed
    assert f"faults: {0 if part else 1} of {1 if part else 2} noticed" in printed
    assert [row["outcome"] for row in _rows(record) if row.get("fault") == "control"]


def _as_listed(folder: Path, made: list[tuple[Path, str, str]]) -> None:
    """Rewrite the control rows of two shards to agree with the list ``made``."""
    row = next(one for one in _rows(gate.where(folder, 1)) if "control" in one)
    for part in (1, 2):
        path = gate.where(folder, part)
        rows = [one for one in _rows(path) if "control" not in one]
        for at in range(part - 1, len(made), 2):
            file, _, text = made[at]
            place = {"index": at, "of": len(made), "part": part, "parts": 2}
            rows.append(row | place | {"file": file.name, "code": faults.code(text)})
        path.write_text("".join(f"{json.dumps(one)}\n" for one in rows), "utf-8")


@pytest.mark.parametrize(
    ("wrong", "reason"),
    [
        (lambda every: every[:1], "controls 1, 1 different, of 2"),
        (lambda every: [*every, every[1]], "controls 3, 3 different, of 2"),
        (
            lambda every: [every[0], (Path("other.py"), "control", "")],
            "not a control of this list: other.py",
        ),
    ],
    ids=["shortened", "one twice", "foreign"],
)
def test_the_gate_reckons_the_modules_itself(
    wrong: Callable[[list[tuple[Path, str, str]]], list[tuple[Path, str, str]]],
    reason: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    made = wrong(faults.controls())
    _as_listed(folder, made)
    monkeypatch.setattr(faults, "controls", lambda: made)
    said = gate.list_problems(folder, 2)
    assert any(reason in one for one in said), said


def _refusing(error: type[Exception] | None) -> object:
    """Make an answer that raises ``error`` when it is set, or takes the value."""

    @dataclass(slots=True)
    class Answer:
        def __setattr__(self, name: str, value: object) -> None:
            if error:
                raise error

    return Answer()


@pytest.mark.parametrize(
    "error",
    [
        type("TypeError", (Exception,), {}),
        type("FrozenInstanceError", (Exception,), {}),
        ValueError,
        None,
    ],
    ids=["another TypeError", "another FrozenInstanceError", "another", "nothing"],
)
def test_a_fixed_answer_refuses_by_the_class_itself(
    error: type[Exception] | None,
) -> None:
    with pytest.raises(AssertionError):
        fixed.assert_fixed(_refusing(error))


@pytest.mark.parametrize("error", [TypeError, FrozenInstanceError])
def test_a_fixed_answer_is_accepted(error: type[Exception]) -> None:
    fixed.assert_fixed(_refusing(error))


TYPED_TOOL = "def double(value: int) -> int:\n    return value * 2\n"
BARE_TOOL = "def double(value):\n    return value * 2\n"
ANY_TOOL = """import json


def read(text: str) -> object:
    return json.loads(text)
"""


@pytest.mark.parametrize(
    ("file", "text", "passed"),
    [
        ("made.py", TYPED_TOOL, True),
        ("made.py", BARE_TOOL, False),
        ("below/made.py", BARE_TOOL, False),
        ("readiness.py", BARE_TOOL, False),
        ("made.py", ANY_TOOL, False),
    ],
    ids=["typed", "no types", "in a folder", "imported as a package", "an Any"],
)
def test_a_tool_without_types_fails_its_check(
    file: str,
    text: str,
    passed: bool,  # noqa: FBT001
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tools = tmp_path / "tools"
    (tools / "below").mkdir(parents=True)
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    for name in ("assurance.py", "impact.py", "readiness.py", "other.py"):
        (tools / name).write_text(TYPED_TOOL, "utf-8")
    (tools / file).write_text(text, "utf-8")
    monkeypatch.setattr(check, "ROOT", tmp_path)
    _, held, said = check.run("tool-types")
    assert held is passed, said
    assert passed or Path(file).name in said


TWICE = "the same faulty text twice"


def _the_same_twice(text: str) -> Iterator[tuple[str, str]]:
    if text:
        yield "one", WRONG
        yield "another", WRONG


@pytest.mark.parametrize("part", [0, 1, 2], ids=["the whole run", "shard 1", "shard 2"])
def test_a_run_refuses_the_same_faulty_text_twice(
    part: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _made_up(tmp_path, monkeypatch, (ONLY_PASSES,))
    monkeypatch.setattr(faults, "faults", _the_same_twice)
    assert _run_as(tmp_path / "record", part) == 1
    assert f"no evidence: {TWICE}: thing.py another" in capsys.readouterr().out


def test_two_files_may_hold_the_same_faulty_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (ONLY_PASSES,))
    path.with_name("other.py").write_text(MODULE, "utf-8")
    full = faults.every()
    assert len({faulty for _, _, faulty in full}) < len(full)
    assert faults.repeated(full) == []


def test_the_gate_refuses_one_fault_put_in_the_place_of_another(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _made_up_shards(tmp_path, monkeypatch)
    full = faults.every()
    full[1] = (full[0][0], full[0][1], full[0][2])
    first = next(one for one in _rows(gate.where(folder, 1)) if "fault" in one)
    path = gate.where(folder, 2)
    rows = [
        row | {"fault": first["fault"], "code": first["code"]}
        if row.get("index") == 1 and "fault" in row
        else row
        for row in _rows(path)
    ]
    path.write_text("".join(f"{json.dumps(row)}\n" for row in rows), "utf-8")
    monkeypatch.setattr(faults, "every", lambda: full)
    said = gate.list_problems(folder, 2)
    _refused_for(said, TWICE)


#: A small module with one place for each kind of fault.
FIXTURE = """from dataclasses import dataclass


@dataclass
class FixturePair:
    left: str
    right: str


def pick(pair: FixturePair, number: int) -> str:
    if not number > 1: raise ValueError("low")
    for _ in (True,):
        print(type(pair) is FixturePair)
        print(pair.left != pair.right)
        print(number < 2 <= number)
        print(number >= 3)
        print(pair is None)
        print(pair is not None)
        print(number in (4,))
        print(number not in (5,))
        print(type(pair) is not FixturePair)
        print(pair.left == pair.right)
        break
    return pair.left if number == 2 else pair.right
"""

IF = 'if not number > 1: raise ValueError("low")'
KIND = "type(pair) is FixturePair"
NOT_KIND = "type(pair) is not FixturePair"
EITHER = "pair.left if number == 2 else pair.right"


def _printed(line: int, was: str) -> tuple[str, int, str, str, str]:
    """Give the fault that leaves out a line which only prints."""
    return "call left out", line, f"print({was})", "pass", f"print({was}) left out"


#: Every fault of ``FIXTURE``, written out by hand: its kind, the line, what
#: stands there, what stands there instead, and how the list calls it. The
#: generator is checked by this and not by itself.
BY_HAND = (
    ("if left out", 11, IF, "pass", "if not number > 1: left out"),
    ("not removed", 11, "not number", "number", "not number > 1 -> number > 1"),
    ("> to >=", 11, "> 1", ">= 1", "number > 1 -> number >= 1"),
    ("int up", 11, "> 1", "> 2", "1 -> 2"),
    ("int down", 11, "> 1", "> 0", "1 -> 0"),
    (
        "raise left out",
        11,
        'raise ValueError("low")',
        "pass",
        "raise ValueError('low') left out",
    ),
    ("str changed", 11, '"low"', '"low?"', "'low' -> 'low?'"),
    ("bool flipped", 12, "True", "False", "True -> False"),
    _printed(13, KIND),
    ("is to is not", 13, " is ", " is not ", f"{KIND} -> {NOT_KIND}"),
    (
        "type is to isinstance",
        13,
        KIND,
        "isinstance(pair, FixturePair)",
        f"{KIND} -> isinstance(pair, FixturePair)",
    ),
    _printed(14, "pair.left != pair.right"),
    ("!= to ==", 14, "!=", "==", "pair.left != pair.right -> pair.left == pair.right"),
    (
        "!= to is not",
        14,
        "!=",
        "is not",
        "pair.left != pair.right -> pair.left is not pair.right",
    ),
    ("other attribute", 14, "pair.left", "pair.right", "pair.left -> pair.right"),
    ("other attribute", 14, "pair.right", "pair.left", "pair.right -> pair.left"),
    _printed(15, "number < 2 <= number"),
    ("< to <=", 15, "< 2", "<= 2", "number < 2 <= number -> number <= 2 <= number"),
    ("<= to <", 15, "<=", "<", "number < 2 <= number -> number < 2 < number"),
    ("int up", 15, "< 2", "< 3", "2 -> 3"),
    ("int down", 15, "< 2", "< 1", "2 -> 1"),
    _printed(16, "number >= 3"),
    (">= to >", 16, ">=", ">", "number >= 3 -> number > 3"),
    ("int up", 16, "3", "4", "3 -> 4"),
    ("int down", 16, "3", "2", "3 -> 2"),
    _printed(17, "pair is None"),
    ("is to is not", 17, " is ", " is not ", "pair is None -> pair is not None"),
    _printed(18, "pair is not None"),
    ("is not to is", 18, "is not", "is", "pair is not None -> pair is None"),
    _printed(19, "number in (4,)"),
    ("in to not in", 19, " in ", " not in ", "number in (4,) -> number not in (4,)"),
    ("int up", 19, "4", "5", "4 -> 5"),
    ("int down", 19, "4", "3", "4 -> 3"),
    _printed(20, "number not in (5,)"),
    ("not in to in", 20, "not in", "in", "number not in (5,) -> number in (5,)"),
    ("int up", 20, "5", "6", "5 -> 6"),
    ("int down", 20, "5", "4", "5 -> 4"),
    _printed(21, NOT_KIND),
    ("is not to is", 21, "is not", "is", f"{NOT_KIND} -> {KIND}"),
    (
        "type is not to not isinstance",
        21,
        NOT_KIND,
        "not isinstance(pair, FixturePair)",
        f"{NOT_KIND} -> not isinstance(pair, FixturePair)",
    ),
    _printed(22, "pair.left == pair.right"),
    ("== to !=", 22, "==", "!=", "pair.left == pair.right -> pair.left != pair.right"),
    ("== to is", 22, "==", "is", "pair.left == pair.right -> pair.left is pair.right"),
    ("other attribute", 22, "pair.left", "pair.right", "pair.left -> pair.right"),
    ("other attribute", 22, "pair.right", "pair.left", "pair.right -> pair.left"),
    ("break left out", 23, "break", "pass", "break left out"),
    ("body of a choice", 24, EITHER, "pair.left", f"{EITHER} -> pair.left"),
    ("other of a choice", 24, EITHER, "pair.right", f"{EITHER} -> pair.right"),
    ("== to !=", 24, "==", "!=", "number == 2 -> number != 2"),
    ("int up", 24, "== 2", "== 3", "2 -> 3"),
    ("int down", 24, "== 2", "== 1", "2 -> 1"),
    ("other attribute", 24, "pair.left", "pair.right", "pair.left -> pair.right"),
    ("other attribute", 24, "pair.right", "pair.left", "pair.right -> pair.left"),
)

#: The kinds of fault there are.
KINDS = {
    *("< to <=", "<= to <", "> to >=", ">= to >", "== to !=", "!= to =="),
    *("is to is not", "is not to is", "in to not in", "not in to in"),
    *("== to is", "!= to is not", "other attribute"),
    *("type is to isinstance", "type is not to not isinstance"),
    *("not removed", "bool flipped", "int up", "int down", "str changed"),
    *("body of a choice", "other of a choice"),
    *("call left out", "if left out", "raise left out", "break left out"),
}


def test_the_faults_of_a_small_module_are_these() -> None:
    wanted = []
    for _, line, was, instead, said in BY_HAND:
        lines = FIXTURE.splitlines()
        assert was in lines[line - 1]
        lines[line - 1] = lines[line - 1].replace(was, instead, 1)
        changed = ast.unparse(ast.parse("\n".join(lines)))
        wanted.append((f"line {line}: {said}", changed))
    assert sorted(faults.faults(FIXTURE)) == sorted(wanted)
    assert {kind for kind, *_ in BY_HAND} == KINDS


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("from math import MissingClassXYZ", "MissingClassXYZ"),
        ("from dataclasses import MissingClassXYZ", "MissingClassXYZ"),
    ],
)
def test_a_class_the_library_does_not_have_stops_the_list(text: str, name: str) -> None:
    with pytest.raises(AttributeError):
        faults._takes_a_subclass(name, ast.parse(text))  # noqa: SLF001


IGNORED = "def double(value: int) -> int:\n    return value * 2  "
#: Every refusal of a comment shows the one spelling that is allowed.
SPELLING = "`# type: ignore[code]  # the reason`"


@pytest.mark.parametrize(
    ("file", "text", "refused"),
    [
        ("tools/made.pyi", "def double(value: int) -> int: ...\n", "a stub"),
        ("tools/below/made.pyi", "", "a stub"),
        ("src/dotmac_core/made.pyi", "", "a stub"),
        ("tests/units/made.pyi", "", "a stub"),
        ("tools/made.py", IGNORED + "# type: ignore\n", SPELLING),
        ("tools/made.py", IGNORED + "# type: ignore  # because\n", SPELLING),
        ("tools/made.py", IGNORED + "# type: ignore[misc]\n", SPELLING),
        ("tools/made.py", IGNORED + "# type: ignore[misc]  #\n", SPELLING),
        ("tools/made.py", IGNORED + "#type:ignore[misc]\n", SPELLING),
        ("tools/made.py", "# why\n\n" + IGNORED + "# type: ignore[misc]\n", SPELLING),
        (
            "tools/made.py",
            "x = 1  # why\ny = x  # type: ignore[misc]\n",
            SPELLING,
        ),
        (
            "tools/made.py",
            "x = 1  # type: ignore[misc]  # why\ny = x  # type: ignore[misc]\n",
            SPELLING,
        ),
        ("src/dotmac_core/made.py", IGNORED + "# type: ignore[misc]\n", SPELLING),
        ("tools/made.py", IGNORED + "# pyright: ignore[reportAny]\n", SPELLING),
        ("tools/made.py", "# mypy: ignore-errors\n", SPELLING),
        ("tools/made.py", "# pyright: basic\n", SPELLING),
        ("tools/made.py", IGNORED + "# type: ignore[misc]  # the library\n", ""),
        (
            "tools/made.py",
            "def one() -> None:\n    # the library\n    x = 1  # type: ignore[misc]\n",
            "",
        ),
        ("tools/made.py", "# ``it`` says\nx = 1  # type: ignore[misc]\n", ""),
        ("tools/made.py", 'SAID = "# type: ignore"\n', ""),
        ("tests/units/made.py", IGNORED + "# type: ignore\n", ""),
        ("tests/refused/made.py", IGNORED + "# type: ignore\n", ""),
        ("tools/made.py", "x = 1  # subtype: ignored by callers\n", ""),
        ("tools/made.py", "x = 1  # subtype: ignore it\n", ""),
        ("tools/made.py", "x = 1  # the type: ignored here\n", ""),
        ("tools/made.py", "x = 1  # type: ignore_it\n", SPELLING),
        (
            "tools/made.py",
            "# why\nx = 1  # type: ignore[misc, assignment, attr-defined]\n",
            "",
        ),
        ("tests/typing_schema.py", IGNORED + "# type: ignore\n", SPELLING),
        ("tests/typing_actor.py", IGNORED + "# type: ignore[misc]\n", SPELLING),
        ("tests/typing_schema.py", IGNORED + "# type: ignore[misc]  # why\n", ""),
        ("tools/made.py", "# why\nx = 1  # type: ignore[misc, assignment]\n", ""),
        (
            "tools/made.py",
            "x: int = ''  # type: ignore[assignment]  # pyright: ignore[reportAny]\n",
            SPELLING,
        ),
        (
            "tools/made.py",
            "x = 1  # type: ignore[misc]  # as mypy: wants\n",
            SPELLING,
        ),
        (
            "tools/made.py",
            "# pyright: ignore is meant\nx = 1  # type: ignore[misc]\n",
            SPELLING,
        ),
        ("tools/made.py", "# why\nx = 1  # type: ignore [misc]\n", SPELLING),
        ("tools/made.py", "x = 1  # type: ignore[misc] # one space\n", SPELLING),
        ("tools/made.py", "x = 1  # why  # type: ignore[misc]  # why\n", SPELLING),
        ("tools/made.py", "x = 1  # type: ignore[misc]  # 12\n", SPELLING),
        ("tools/made.py", "# why\n# type: ignore[misc]\nx = 1\n", SPELLING),
        ("tools/made.py", 'S = """\n# why"""  # type: ignore[misc]\n', SPELLING),
        ("tools/made.py", "x = 1  # an earlier type: ignore stood here\n", SPELLING),
        ("tools/made.py", "x = 1  # TYPE : IGNORE\n", SPELLING),
        ("tools/made.py", '"""Words.\n\n# mypy: ignore-errors\n"""\n', SPELLING),
        ("tools/made.py", 'S = """\n  #pyright: basic\n"""\n', SPELLING),
    ],
)
def test_the_source_holds_no_stub_and_no_bare_ignore(  # noqa: PLR0913, PLR0917
    file: str,
    text: str,
    refused: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    for folder in ("tools", "src", "tests"):
        (tmp_path / folder).mkdir()
    path = tmp_path / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")
    monkeypatch.chdir(tmp_path)
    assert sources.main() == bool(refused)
    said = capsys.readouterr().out
    assert not refused or (refused in said and file in said)


def test_the_check_of_the_tools_reads_the_source_first() -> None:
    first, *_ = check.CHECKS["tool-types"]
    assert Path(first[-1]).name == "sources.py"


def test_the_source_check_takes_the_typed_files_from_the_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "tests" / "another.py"
    path.parent.mkdir()
    path.write_text("x = 1  # type: ignore\n", "utf-8")
    monkeypatch.chdir(tmp_path)
    assert not sources.main()
    monkeypatch.setattr(check, "TYPED", ("tests/another.py",))
    assert sources.main()


def test_the_message_of_the_source_check_says_how_codes_are_written() -> None:
    assert "codes separated by `, `" in sources.SAID
