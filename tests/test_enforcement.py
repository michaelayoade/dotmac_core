"""The checks themselves: each wrong example must be refused, for its reason."""

import ast
import contextlib
import json
import re
import runpy
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import architecture  # noqa: E402
import check  # noqa: E402
import declarations  # noqa: E402
import faults  # noqa: E402
import gate  # noqa: E402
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
    return faults.outcome(path, fault, faults.baseline())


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
        ((), WRONG, "no tests"),
        ((STOPPED,), WRONG, "cut short"),
        ((GONE,), WRONG, "no report"),
        ((FAILS,), PROGRAM_ASSERTS, "raised"),
        ((XFAILS,), WRONG, "unverified"),
        ((SKIPS,), WRONG, "unverified"),
        ((MARKED,), WRONG, "unverified"),
        # Expected to fail with and without the fault: known, and no credit.
        ((MARKED_FAILS,), WRONG, "not noticed"),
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
        "nothing is collected",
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
        ((ONLY_WITH_THE_FAULT,), WRONG, "unverified"),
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
    failed = {
        "phase": "call",
        "test": "t",
        "kind": "assertion",
        "said": "",
        "at": "a:1",
    }
    end = {"phase": "end", "ended": ended, "collected": collected}
    base = faults.Baseline("", frozenset(), frozenset({"t"}))
    assert faults.judged([failed, end], returned, base).outcome == expected


def test_an_assertion_without_text_names_its_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (SILENT,))
    seen = _tried(path, WRONG)
    assert (seen.outcome, seen.at) == ("noticed", "units/test_0.py:6")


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
        and one.func.id in ("tried", "said", "gives")
    ]
    assert handed
    assert [
        one.lineno
        for one in handed
        if isinstance(one, ast.Lambda) or (isinstance(one, ast.Name) and one.id in own)
    ] == []


#: A made-up module with several faults, and a test that notices each.
SEVERAL = "LIMIT = 1\nOTHER = 2\n\n\ndef limit():\n    return LIMIT\n"
NOTICES = """
def test_values():
    import thing

    assert (thing.limit(), thing.OTHER) == (1, 2)
"""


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
    at = [[row["index"] for row in _rows(gate.where(folder, k))] for k in (1, 2, 3)]
    assert at == [list(range(k, total, 3)) for k in range(3)]
    assert gate.list_problems(folder, 3) == []


def test_without_the_option_the_record_is_as_before(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _made_up(tmp_path, monkeypatch, (NOTICES,))
    path.write_text(SEVERAL, "utf-8")
    record = tmp_path / "record"
    assert faults.run([str(record)]) == 0
    rows = _rows(record)
    assert len(rows) == len(faults.every())
    assert set(rows[0]) == {
        *("file", "fault", "outcome", "test", "phase", "said", "at")
    }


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


def _add_a_row_again(folder: Path) -> None:
    path = gate.where(folder, 1)
    text = path.read_text("utf-8")
    path.write_text(text + text.splitlines(keepends=True)[0], "utf-8")


def _empty_shard(folder: Path) -> None:
    gate.where(folder, 2).write_text("", "utf-8")


def _one_row_short(folder: Path) -> None:
    path = gate.where(folder, 2)
    path.write_text(
        "".join(path.read_text("utf-8").splitlines(keepends=True)[1:]), "utf-8"
    )


def _change(key: str, value: object) -> Callable[[Path], None]:
    def done(folder: Path) -> None:
        path = gate.where(folder, 1)
        rows = _rows(path)
        rows[0][key] = value
        path.write_text("".join(f"{json.dumps(row)}\n" for row in rows), "utf-8")

    return done


def _without(key: str) -> Callable[[Path], None]:
    def done(folder: Path) -> None:
        path = gate.where(folder, 1)
        rows = _rows(path)
        del rows[0][key]
        path.write_text("".join(f"{json.dumps(row)}\n" for row in rows), "utf-8")

    return done


def _again(path: Path, key: str, value: str) -> None:
    """Say ``key`` a second time, first: the value that is taken stays right."""
    text = path.read_text("utf-8")
    path.write_text(text.replace("{", f'{{"{key}": {value}, ', 1), "utf-8")


def _twice(key: str, value: str) -> Callable[[Path], None]:
    return lambda folder: _again(gate.where(folder, 1), key, value)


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
    timeout-minutes: 20
    strategy:
      fail-fast: false
      matrix:
        python: ["3.12", "3.13"]
        shard: [1, 2, 3, 4, 5, 6, 7, 8, 9]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7.0.0
        with:
          python-version: ${{ matrix.python }}
      - run: pip install uv==0.12.23
      - run: uv sync --locked --python ${{ matrix.python }}
      - run: uv run --no-sync python tools/faults.py tried-${{ matrix.python }}-${{ matrix.shard }}.jsonl --shard ${{ matrix.shard }}/9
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
        run: uv run --no-sync python tools/gate.py 9 "$RUNNER_TEMP/tried"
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
        ("8, 9]", "8]"),
        ("needs: [static, faults]", "needs: [faults]"),
        ("timeout-minutes: 20", "timeout-minutes: 90"),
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


def _refused_for(problems: list[str], *reasons: str) -> None:
    """Refused, for these reasons and no other."""
    assert all(any(one in said for one in reasons) for said in problems), problems
    assert all(any(one in said for said in problems) for one in reasons), problems


ONE, TWO = gate.name(1), gate.name(2)
GONE = "FileNotFoundError"


def _tried_only(rows: int, different: int | None = None) -> str:
    """Give the count of a gate that didn't see each of the four faults once."""
    return f"tried {rows}, {rows if different is None else different} different, of 4"


NOT_OURS, NOT_HERE = "of another run or Python", "not of this list"


@pytest.mark.parametrize(
    ("spoil", "reasons"),
    [
        (_drop_shard, ("no list: " + TWO, f"unreadable: {TWO} {GONE}", _tried_only(2))),
        (_run_twice, ("not of this part", _tried_only(4, 2))),
        (_swapped, ("not of this part",)),
        (_add_a_row_again, (_tried_only(5, 4),)),
        (_empty_shard, (f"empty: {TWO}", _tried_only(2))),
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
        (_twice("run", '"8"'), ("twice: run", _tried_only(2))),
        (_twice("outcome", '"not noticed"'), ("twice: outcome", _tried_only(2))),
        (_one_shard_more, ("not expected",)),
        (_a_file_more, ("not expected: other",)),
        (_merged_into_one_folder, ("no list", "not expected", GONE, _tried_only(0))),
        (_not_json, (f"unreadable: {ONE} JSONDecodeError", _tried_only(2))),
        (_not_a_row, ("other keys", _tried_only(2))),
        (_nothing_at_all, ("no list", GONE, _tried_only(0))),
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
    return lambda folder: _again(gate.where(folder, "checks"), key, value)


@pytest.mark.parametrize(
    ("spoil", "reasons"),
    [
        (_no_list_of_checks, ("no list", f"checks: unreadable {GONE}")),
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
    reasons = ("no list: " + ONE, "not expected", GONE, _tried_only(2))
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
    assert len(kept) == len(faults.every()) - 1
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
    ("cores", "parts", "expected"), [(4, 1, 2), (12, 1, 6), (1, 1, 2), (4, 9, 4)]
)
def test_only_a_shard_takes_every_core(
    cores: int, parts: int, expected: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(faults.os, "cpu_count", lambda: cores)
    assert faults.workers(parts) == expected


def test_the_unit_tests_catch_one_ready_call_only() -> None:
    units = faults.ROOT / "tests" / "units"
    files = {path.name: path.read_text("utf-8") for path in units.rglob("*.py")}
    assert files
    assert guarded.problems(files) == []


CATCHING_HELPER = """
def caught(call):
    with pytest.raises(TypeError):
        call()

def through(word, make):
    caught(make)
"""


@pytest.mark.parametrize(
    "text",
    [
        "with pytest.raises(E):\n    f(g())\n",
        "with pytest.raises(E):\n    f().g()\n",
        "with pytest.raises(E):\n    a = make()\n    f(a)\n",
        "with pytest.raises(E):\n    f(x + 1)\n",
        "with contextlib.suppress(E):\n    f(g())\n",
        "try:\n    f(g())\nexcept E:\n    pass\n",
        "pytest.raises(E, f, g())\n",
        "from pytest import raises\n",
        "def test(request):\n    request.getfixturevalue('one')\n",
        "with pytest.raises(E):\n    class A(g()):\n        pass\n",
        CATCHING_HELPER + "def test():\n    def make():\n        a = g()\n"
        "        class A:\n            x: int = a\n    caught(make)\n",
        CATCHING_HELPER + "caught(lambda: f(g()))\n",
        CATCHING_HELPER + "def make():\n    a = g()\n    return f(a)\n"
        "TABLE = [make()]\ncaught(make)\n",
        CATCHING_HELPER + "through('a', lambda: f(g()))\n",
        CATCHING_HELPER
        + "def test():\n    def make():\n        a = g()\n        f(a)\n"
        "    caught(make)\n",
        CATCHING_HELPER + "def test():\n    for make in (lambda: f(g()),):\n"
        "        caught(make)\n",
        CATCHING_HELPER + "@pytest.mark.parametrize('make', [lambda: f(g())])\n"
        "def test(make):\n    caught(make)\n",
        CATCHING_HELPER + "def table():\n    return [lambda: f(g())]\n"
        "@pytest.mark.parametrize('make', table())\n"
        "def test(make):\n    caught(make)\n",
        (
            "def test():\n    for make in (lambda: f(g()),):\n"
            "        with pytest.raises(E):\n            make()\n"
        ),
    ],
)
def test_more_than_the_one_call_is_refused(text: str) -> None:
    assert guarded.problems({"test_made_up.py": text})


@pytest.mark.parametrize(
    "text",
    [
        "with pytest.raises(E):\n    f(a, b.c, (d, -1), {**e, 'k': g}, lambda: h())\n",
        "with pytest.raises(E):\n    a.b = 1\n",
        "with pytest.raises(E):\n    del a[b]\n",
        "with pytest.raises(E):\n    class A(B):\n        x: C[D] = field(e)\n",
        CATCHING_HELPER + "def test():\n    def make():\n        for _ in (1, 2):\n"
        "            class A:\n                x: int = field(e)\n"
        "    caught(make)\n",
        CATCHING_HELPER + "caught(lambda: f(a))\n",
        CATCHING_HELPER + "caught(pickle.dumps)\n",
        "def test():\n    value = g()\n    with pytest.raises(E):\n        f(value)\n",
        # A table that no guard runs may make what it likes.
        (
            "@pytest.mark.parametrize('make', [lambda: f(g())])\n"
            "def test(make):\n    make()\n"
        ),
    ],
)
def test_one_ready_call_is_accepted(text: str) -> None:
    assert guarded.problems({"test_made_up.py": text}) == []
