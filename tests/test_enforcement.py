"""The checks themselves: each wrong example must be refused, for its reason."""

import ast
import copy
import functools
import json
import re
import runpy
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from dotmac_core.schema import Record

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "units"))
import architecture  # noqa: E402
import check  # noqa: E402
import declarations  # noqa: E402
import faults  # noqa: E402
import fixed  # noqa: E402
import guarded  # noqa: E402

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
        [*command, *map(str, REFUSED)],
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
    named = {
        one[0]
        for tool in ("mypy", "pyright", "declarations")
        for one in _expected(tool)
    }
    assert named | set(ARCHITECTURE) == {path.name for path in REFUSED}


def test_mypy_refuses_exactly_these() -> None:
    said = map(
        json.loads, _run(*check.MYPY, "--no-incremental", "-O", "json").splitlines()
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
ONLY_WITH_THE_FAULT = """
import pytest

def test_limit():
    import thing

    if thing.limit() == 1:
        pytest.skip("not here")
    assert thing.limit() == 1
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
PROVED = faults.Baseline("", frozenset(), frozenset({"t"}))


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
        # Expected to fail with and without the fault: known, and no credit.
        ((MARKED_FAILS, PASSES), WRONG, "not noticed"),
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
        "marked xfail and the assertion fails",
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


def test_a_skip_of_the_baseline_is_not_the_faults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (SKIPPED_TEST, PASSES))
    base = faults.baseline()
    assert (base.why, base.known) == (
        "",
        frozenset({"tests/units/test_0.py::test_elsewhere"}),
    )
    assert faults.outcome(path, WRONG, base).outcome == "not noticed"


@pytest.mark.parametrize(
    ("suite", "fault", "expected"),
    [
        ((FAILS_AND_DIES,), WRONG, "cut short"),
        ((FAILS,), PROGRAM_FAILS, "raised"),
        ((UNITTEST,), WRONG, "raised"),
        ((ONLY_WITH_THE_FAULT, PASSES), WRONG, "unverified"),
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


#: What the helper needs beside a test.
HELPER_FILES = ("fixed.py", "ready.py")
#: A test that gives the helper one call, with its argument ready.
ONE_CALL = """
from fixed import tried

def argument():
    import thing

    if thing.limit() != 1:
        raise RuntimeError("unrelated")
    return ()

def test_one_call():
    assert tried(len, argument()) == 0
"""
ITS_OWN_CALL = """
from fixed import tried

def test_one_call():
    import thing

    assert tried(thing.limit) == 1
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
    units = faults.ROOT / "tests" / "units"
    texts = {name: (units / name).read_text("utf-8") for name in HELPER_FILES}
    path = _made_up(tmp_path, monkeypatch, (suite,))
    for name, text in texts.items():
        (tmp_path / "tests" / "units" / name).write_text(text, "utf-8")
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
        and one.func.id in ("tried", "said", "gives")
    ]
    assert handed
    assert [
        one.lineno
        for one in handed
        if isinstance(one, ast.Lambda) or (isinstance(one, ast.Name) and one.id in own)
    ] == []


# ``int("no")`` fails in C, which leaves no frame: the last is the caller's.
def _two_steps(*_: object) -> int:
    made = int("no")
    return abs(made)


def _one_step(*_: object) -> int:
    return int("no")


def _leads_on() -> int:
    return _two_steps()


def _leads_twice() -> int:
    return _leads_on()


def _goes_round(text: str) -> int:
    return _goes_round(str(int(text)))


def _circles() -> int:
    return _circles()


def _closed_over(helper: Callable[[], int]) -> Callable[[], int]:
    return lambda: helper(*())


class _Method:
    def run(self) -> int:
        made = int("no")
        return abs(made)

    def __call__(self) -> int:
        made = int("no")
        return abs(made)


class _Constructed:
    def __init__(self) -> None:
        made = int("no")
        self.made = abs(made)


@dataclass
class _AfterConstruction:
    def __post_init__(self) -> None:
        made = int("no")
        abs(made)


@dataclass
class _AfterOneStep:
    def __post_init__(self) -> None:
        int("no")


@functools.singledispatch
def _dispatched(_: object) -> int:
    made = int("no")
    return abs(made)


@functools.singledispatch
def _dispatched_once(_: object) -> int:
    return int("no")


class _Copied:
    def __copy__(self) -> int:
        made = int("no")
        return abs(made)


class _CopiedOnce:
    def __copy__(self) -> int:
        return int("no")


def _in_a_class_body() -> None:
    class Body:
        made = abs(int("no"))


_METHOD = _Method()


@pytest.mark.parametrize(
    ("call", "given"),
    [
        # Arguments made under the catch: the third and fourth review.
        (lambda: str(int("no")), ()),
        (_two_steps, ()),
        (functools.partial(_two_steps), ()),
        (functools.cache(_two_steps), ()),
        (_METHOD.run, ()),
        (_METHOD, ()),
        (_Constructed, ()),
        (functools.wraps(_two_steps)(lambda: str(int("no"))), ()),
        (lambda: _two_steps(*()), ()),
        (_closed_over(_two_steps), ()),
        (lambda: _METHOD.run(*()), ()),
        (lambda held=_METHOD: held.run(*()), ()),
        (_leads_twice, ()),
        (_goes_round, ("no",)),
        (lambda make: make(*()), (_two_steps,)),
        (lambda _value: _leads_on(*()), (1,)),
        # Reached through Python's library or generated code.
        (_AfterConstruction, ()),
        (_dispatched, (1,)),
        (copy.copy, (_Copied(),)),
        # A function of the tests that C runs.
        (sorted, (map(_two_steps, [1]),)),
        (lambda: sorted([1], key=_two_steps), ()),
        (_in_a_class_body, ()),
    ],
    ids=[
        "a lambda",
        "a function",
        "a partial",
        "a cache",
        "a method",
        "an object that is called",
        "a class",
        "a wrapper",
        "by a global",
        "by a closure",
        "by an attribute",
        "by a default",
        "two levels deep",
        "a circle",
        "an argument",
        "beside an argument",
        "a dataclass",
        "singledispatch",
        "copy",
        "a lazy map",
        "a key",
        "a class body",
    ],
)
def test_the_helper_refuses_what_is_not_one_ready_call(
    call: Callable[..., object], given: tuple[object, ...]
) -> None:
    # No assertion of the helper: the run stops with an error.
    with pytest.raises(TypeError, match="not one ready call") as refused:
        fixed.tried(call, *given)
    assert refused.value.__cause__ is not None


@pytest.mark.parametrize(
    ("call", "given"),
    [
        (lambda: int("no"), ()),
        (_one_step, ()),
        (functools.partial(_one_step), ()),
        (lambda: _one_step(*()), ()),
        (_closed_over(_one_step), ()),
        (lambda make: make(*()), (_one_step,)),
        (_AfterOneStep, ()),
        (_dispatched_once, (1,)),
        (copy.copy, (_CopiedOnce(),)),
        (sorted, (map(_one_step, [1]),)),
        (_circles, ()),
        # The program is reached: what it raises is its answer.
        (Record, ()),
        (int, ("no",)),
    ],
    ids=[
        "a lambda",
        "a function",
        "a partial",
        "by a global",
        "by a closure",
        "an argument",
        "a dataclass",
        "singledispatch",
        "copy",
        "a lazy map",
        "a step that calls itself",
        "the program",
        "Python's own",
    ],
)
def test_the_helper_gives_what_one_ready_call_raised(
    call: Callable[..., object], given: tuple[object, ...]
) -> None:
    assert isinstance(fixed.tried(call, *given), Exception)


def test_the_unit_tests_catch_one_ready_call_only() -> None:
    units = faults.ROOT / "tests" / "units"
    files = {path.name: path.read_text("utf-8") for path in units.rglob("*.py")}
    assert files
    assert guarded.problems(files) == []


IMPORTS = "import pytest\nfrom dotmac_core.declared import field\n"


@pytest.mark.parametrize(
    "text",
    [
        # Other ways to catch: only the helper and ``pytest.raises`` in ``with``.
        "try:\n    f()\nexcept E:\n    pass\n",
        "with contextlib.suppress(E):\n    f()\n",
        "from contextlib import suppress\n",
        "from pytest import raises\n",
        "catch = pytest.raises\n",
        "pytest.raises(E, len, ())\n",
        "class A:\n    def __exit__(self, *_):\n        return True\n",
        "def t():\n    try:\n        f()\n    finally:\n        return\n",
        "def test(request):\n    request.getfixturevalue('one')\n",
        # Under ``pytest.raises``: one step, and a name from outside the tests.
        "with pytest.raises(E):\n    len(g())\n",
        "with pytest.raises(E):\n    a = make()\n    len(a)\n",
        "def test(make):\n    with pytest.raises(E):\n        make()\n",
        "def test(value):\n    with pytest.raises(E):\n        value.read()\n",
        "from test_other import make\nwith pytest.raises(E):\n    make()\n",
        (
            "from dotmac_core import a\ndef test(a):\n"
            "    with pytest.raises(E):\n        a()\n"
        ),
        # In a class body under a guard.
        "with pytest.raises(E):\n    class A:\n        x: int = field(Nullable(P))\n",
        "with pytest.raises(E):\n    class A:\n        x: int = declare(Link(g))\n",
        (
            "def two():\n    a = g()\n    b = h(a)\n    return b\n"
            "with pytest.raises(E):\n    class A:\n        x: int = two()\n"
        ),
        "with pytest.raises(E):\n    class A:\n        x = o.make()\n",
    ],
)
def test_more_than_the_one_call_is_refused(text: str) -> None:
    assert guarded.problems({"test_made_up.py": IMPORTS + text})


@pytest.mark.parametrize(
    "text",
    [
        "with pytest.raises(E):\n    len(a, b.c, (d, -1), {**e, 'k': g})\n",
        "from dotmac_core import a\nwith pytest.raises(E):\n    a.made(b)\n",
        "with pytest.raises(E):\n    a.b = 1\n",
        "with pytest.raises(E):\n    del a[b]\n",
        "with pytest.raises(E):\n    class A(B):\n        x: C[D] = field(e)\n",
        (
            "def one():\n    return field(a)\n"
            "with pytest.raises(E):\n    class A:\n        x: int = one()\n"
        ),
        ("with pytest.raises(E):\n    class A:\n        locals().update(x=field(a))\n"),
        "value = tried(make)\n",
    ],
)
def test_one_ready_call_is_accepted(text: str) -> None:
    assert guarded.problems({"test_made_up.py": IMPORTS + text}) == []
