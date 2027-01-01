"""Put one fault at a time into the code: each must make an assertion fail.

A fault that no test notices is reported. It means that a test is missing, or
that the code does something nobody asked for.

Each module is also written back without a fault, by the same road and in the
same pool: a test that reads a comment or a line number would notice every fault
(D-088). Unless each such control is not noticed, the run is no evidence.

The unit tests go in parts, each a run of its own after a run without a fault of
its own (D-113, DEC-059). A fault is not noticed, and a control clean, only when
every part lets it pass.

Three faults are mistakes that reviewers found by hand:

- ``==`` becomes ``is`` and ``!=`` becomes ``is not``, between two values: not
  beside something written out, ``type(...)``, ``len(...)`` or an enum value;
- an attribute becomes another of its class that is written with the same type;
  the class is that of the name before the point as its function writes it, or
  else the only one of the package with such an attribute;
- ``type(x) is C`` becomes ``isinstance(x, C)``, unless Python lets no class be
  built on ``C``: an enum of the package, or a class of Python or its library
  that refuses it, as the module's own imports find it.
"""

from __future__ import annotations

import ast
import builtins
import copy
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from functools import cache, partial
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Final, cast, override

import pytest
from origin import origin

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator

ROOT: Final = Path(__file__).resolve().parent.parent
SOURCE: Final = ROOT / "src"
#: Without options from outside, which could change what a run does.
CLEAN: Final = {
    **{name: value for name, value in os.environ.items() if name != "PYTEST_ADDOPTS"},
    "PYTHONDONTWRITEBYTECODE": "1",
    # One order of sets in every run of the tool, so that a test has one name in
    # all of them. The ordinary test run keeps a random one.
    "PYTHONHASHSEED": "0",
    # Where ``fault_report`` is, the plugin that writes down what happened.
    "PYTHONPATH": str(ROOT / "tools"),
}
PYTEST: Final = (
    *(sys.executable, "-m", "pytest"),
    *("-p", "no:cacheprovider", "-p", "fault_report"),
    # Nobody reads a traceback, and writing a thousand takes longer than the tests.
    "--tb=no",
)
#: First the quick run, which ends at the first failure. If that was a file that
#: didn't load, all that do load are run too; each with the least seconds that it
#: may take, however short the baseline was.
RUNS: Final = ((("-qx",), 30), (("-q", "--continue-on-collection-errors"), 120))
#: How many times as long as the baseline a run may take. The baseline has the machine
#: to itself; a run shares it with one for each core, and two of a runner's cores are
#: one in truth. That is twice as long, and twice again for a machine that varies.
SLOWER: Final = 4
#: The most seconds for any run: a few that never end must not use up a shard's time.
#: So a baseline of over 30 seconds has less than ``SLOWER`` to spare.
MOST: Final = 120
#: The parts, in the order in which they run after the module's own: from light to
#: heavy by the median of their runs without a fault on GitHub (run 53194258906,
#: 20 shards): 14.9, 15.5, 18.2, 20.9 and 23 seconds. The order is fixed here, so
#: that a fault has the same one on every machine. A test file is of the part with
#: the longest start of its name; the part with "" takes what no other has.
PARTS: Final = (
    ("test_context",),
    ("",),
    ("test_actor_interleaved",),
    ("test_interleaved", "test_world"),
    ("test_actor",),
)
#: All unit tests: what a run without parts is of.
EVERY: Final = ("tests/units",)
#: The one outcome that counts: an assertion failed while a test ran.
NOTICED: Final = "noticed"
#: A test raised something else while it ran, and no assertion failed.
RAISED: Final = "raised"
#: A skip or an expected failure that the tests don't have without a fault.
UNVERIFIED: Final = "unverified"
UNNOTICED: Final = "not noticed"
#: A run that didn't go through: its row says how it ended.
BROKEN: Final = ("no report", "cut short")
#: A part that ends so is lost: no assertion of another part makes up for it.
LOST: Final = (*BROKEN, "no tests")
#: How much of the end of stderr such a row keeps, in lines and in characters.
LINES: Final = 8
TAIL: Final = 600
#: An absolute path that no placeholder or word stands before.
PATH: Final = re.compile(r"""(?<![\w.>~-])/[^\s'":,()\[\]]+""")
OTHER: Final[dict[type[ast.cmpop], type[ast.cmpop]]] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
}


#: ``getattr`` gives Any; these say it gives an object. With a default, and
#: without one, where a name that isn't there stops the run.
_attribute: Final[Callable[[object, str, object], object]] = getattr
_named: Final[Callable[[object, str], object]] = getattr

#: The written types of names: of a class its fields, of a function its arguments.
type Names = dict[str, str]


def _written(annotation: ast.expr) -> str:
    return ast.unparse(annotation).removeprefix("Declared[").removesuffix("]")


# The signature of ``cache`` brings in an implicit Any; none is written here.
@cache  # type: ignore[misc]
def _package() -> tuple[str, ...]:
    return tuple(path.read_text(encoding="utf-8") for path in SOURCE.rglob("*.py"))


def _classes(texts: Iterable[str]) -> tuple[dict[str, Names], set[str]]:
    """Give the fields of each class as written, and which classes are enums."""
    fields: dict[str, Names] = {}
    enums: set[str] = set()
    for node in (one for text in texts for one in ast.walk(ast.parse(text))):
        if isinstance(node, ast.ClassDef):
            fields[node.name] = {
                one.target.id: _written(one.annotation)
                for one in node.body
                if isinstance(one, ast.AnnAssign) and isinstance(one.target, ast.Name)
            }
            if any(ast.unparse(base).endswith("Enum") for base in node.bases):
                enums.add(node.name)
    return fields, enums


def _scopes(tree: ast.Module) -> dict[int, Names]:
    """Say for every piece of a function how its arguments are written."""
    found: dict[int, Names] = {}
    owners: dict[int, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            owners |= {id(one): node.name for one in node.body}
        if isinstance(node, ast.FunctionDef):
            names = {"self": owners[id(node)]} if id(node) in owners else {}
            names |= {
                one.arg: _written(one.annotation)
                for one in ast.walk(node.args)
                if isinstance(one, ast.arg) and one.annotation
            }
            found |= {id(inner): names for inner in ast.walk(node)}
    return found


def _takes_a_subclass(name: str, tree: ast.Module) -> bool:
    found = _attribute(builtins, name, object)
    for node in tree.body:
        if (
            isinstance(node, ast.ImportFrom)
            and node.module in sys.stdlib_module_names
            and name in [one.name for one in node.names]
        ):
            found = _named(importlib.import_module(node.module), name)
    try:
        namespace: dict[str, object] = {}
        # What isn't a class is refused by ``type`` itself, as it was.
        type("Beside", (cast("type", found),), namespace)
    except TypeError:
        return False
    return True


class _Reviewed:
    """The faults that need to know what is written about a name."""

    def __init__(self, text: str, tree: ast.Module) -> None:
        self.fields, self.enums = _classes((*_package(), text))
        self.scopes = _scopes(tree)
        self.tree = tree

    def _class_of(self, node: ast.Attribute) -> str:
        names = self.scopes.get(id(node), {})
        owner = node.value.id if isinstance(node.value, ast.Name) else ""
        if names.get(owner, "") in self.fields:
            return names[owner]
        declaring = [name for name, has in self.fields.items() if node.attr in has]
        return declaring[0] if len(declaring) == 1 else ""

    def _is_value(self, node: ast.expr) -> bool:
        """Say whether this can be another object that is equal."""
        match node:
            case ast.Constant() | ast.Call(func=ast.Name(id="type" | "len")):
                return False
            case ast.Attribute(value=ast.Name(id=name)) if name in self.enums:
                return False
            case ast.Attribute(attr=name):
                has = self.fields.get(self._class_of(node), {})
                return has.get(name) not in self.enums
            case ast.Name(id=name):
                return self.scopes.get(id(node), {}).get(name) not in self.enums
            case _:
                return True

    def variants(self, node: ast.AST) -> Iterator[ast.AST]:
        match node:
            case ast.Compare(left=left, ops=[ast.Eq() | ast.NotEq() as op]) if all(
                map(self._is_value, (left, *node.comparators))
            ):
                same = ast.Is() if isinstance(op, ast.Eq) else ast.IsNot()
                yield ast.Compare(left, [same], node.comparators)
            case ast.Compare(
                left=ast.Call(func=ast.Name(id="type"), args=[one]),
                ops=[ast.Is() | ast.IsNot() as op],
                comparators=[ast.Name(id=kind) as of],
            ) if kind not in self.enums and _takes_a_subclass(kind, self.tree):
                test = ast.Call(ast.Name("isinstance"), [one, of], [])
                negated = isinstance(op, ast.IsNot)
                yield ast.UnaryOp(ast.Not(), test) if negated else test
            case ast.Attribute(value=owner, attr=name, ctx=ast.Load()):
                has = self.fields.get(self._class_of(node), {})
                for other, written in has.items():
                    if other != name and written == has.get(name):
                        yield ast.Attribute(owner, other, ast.Load())
            case _:
                pass


def _variants(node: ast.AST) -> Iterator[ast.AST | None]:
    """Say every wrong form of one piece of code; ``None`` leaves it out."""
    match node:
        case ast.Compare(left=left, ops=ops, comparators=right):
            for place, op in enumerate(ops):
                wrong = [*ops[:place], OTHER[type(op)](), *ops[place + 1 :]]
                yield ast.Compare(left, wrong, right)
        case ast.UnaryOp(op=ast.Not(), operand=operand):
            yield operand
        case ast.Constant(value=bool(value)):
            yield ast.Constant(not value)
        case ast.Constant(value=int(value)):
            yield ast.Constant(value + 1)
            yield ast.Constant(value - 1)
        case ast.Constant(value=str(value)):
            yield ast.Constant(value + "?")
        case ast.IfExp(body=body, orelse=orelse):
            yield body
            yield orelse
        case ast.Expr(value=ast.Call()) | ast.If() | ast.Raise() | ast.Break():
            yield None
        case _:
            pass


def _skipped(tree: ast.Module) -> set[int]:
    """Say what isn't behaviour: descriptions and types."""
    skipped: set[int] = set()
    for node in ast.walk(tree):
        left_out: list[ast.AST | None] = []
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            left_out = [node]
        elif isinstance(node, (ast.AnnAssign, ast.arg)):
            left_out = [node.annotation]
        elif isinstance(node, ast.FunctionDef):
            left_out = [node.returns]
        for part in left_out:
            if part is not None:
                skipped |= {id(inner) for inner in ast.walk(part)}
    return skipped


class _Put(ast.NodeTransformer):
    def __init__(self, target: ast.AST, wrong: ast.AST | None) -> None:
        self.target = target
        self.wrong = wrong

    @override
    def visit(self, node: ast.AST) -> ast.AST:
        if node is not self.target:
            return super().generic_visit(node)
        wrong = ast.Pass() if self.wrong is None else self.wrong
        return ast.copy_location(wrong, node)


def faults(text: str) -> Iterator[tuple[str, str]]:
    """Give every faulty version of a module, with a description."""
    tree = ast.parse(text)
    skipped = _skipped(tree)
    reviewed = _Reviewed(text, tree)
    places = list(ast.walk(tree))
    for index, node in enumerate(places):
        if id(node) in skipped:
            continue
        for wrong in (*_variants(node), *reviewed.variants(node)):
            fresh = copy.deepcopy(tree)
            target = list(ast.walk(fresh))[index]
            changed = ast.fix_missing_locations(_Put(target, wrong).visit(fresh))
            to = "left out" if wrong is None else f"-> {ast.unparse(wrong)}"
            was = ast.unparse(node).splitlines()[0]
            line = _attribute(node, "lineno", 0)
            yield f"line {line}: {was} {to}", ast.unparse(changed)


@dataclass(frozen=True, slots=True)
class Took:
    """How long one run took, and how long it might."""

    seconds: float
    limit: int


@dataclass(frozen=True, slots=True)
class Seen:
    """What a run showed, and the test that showed it."""

    outcome: str
    test: str = ""
    phase: str = ""
    #: What failed; of a run that didn't go through, how its process ended.
    said: str = ""
    #: The file and line of the assertion that failed, under ``tests``.
    at: str = ""
    #: Each run that was made for it, in order.
    runs: tuple[Took, ...] = field(default=(), compare=False)


@dataclass(frozen=True, slots=True)
class Baseline:
    """The run without a fault; ``why`` it can't be built on, or nothing."""

    why: str
    #: Every test that was collected: only their assertions count.
    passed: frozenset[str] = frozenset()
    #: How long it took; two that passed the same tests are the same.
    seconds: float = field(default=0.0, compare=False)
    #: The files or folders of the tests that it ran.
    tests: tuple[str, ...] = field(default=EVERY, compare=False)


#: What a run can show, the strongest first: the phase, the kind and its name.
SHOWN: Final = (
    ("call", "assertion", NOTICED),
    ("call", "exception", RAISED),
    ("call", "xpass", UNVERIFIED),
    # An assertion of a test that didn't pass without the fault.
    ("call", "unproved", UNVERIFIED),
    ("setup", "", "broke around a test"),
    ("teardown", "", "broke around a test"),
    ("collect", "", "did not load"),
    ("", "unverified", UNVERIFIED),
)


def _read(line: str) -> dict[str, object]:
    """Read one line of a report: ``fault_report`` writes an object a line."""
    load: Callable[[str], object] = json.loads
    return cast("dict[str, object]", load(line))


def _unfinished(end: dict[str, object] | None, returned: int) -> str:
    """Say why a run is no evidence at all, or nothing if it went through."""
    if end is None:
        return "no report"
    # Interrupted, a fault of pytest itself, or a process that ended otherwise
    # than its report says: what came before isn't evidence.
    went_through = (
        pytest.ExitCode.OK,
        pytest.ExitCode.TESTS_FAILED,
        pytest.ExitCode.NO_TESTS_COLLECTED,
    )
    if returned != end["ended"] or returned not in went_through:
        return "cut short"
    return ""


def _whole(report: list[dict[str, object]], end: dict[str, object]) -> bool:
    """Say whether every collected test ended, or pytest stopped at a failure."""
    of = {
        phase: {one["test"] for one in report if one["phase"] == phase}
        for phase in ("started", "done")
    }
    finished = (pytest.ExitCode.OK, pytest.ExitCode.TESTS_FAILED)
    return (
        bool(end["collected"])
        and end["ended"] in finished
        and of["started"] <= of["done"]
        and (end["stopped"] is True or len(of["done"]) == end["collected"])
    )


def _passed(report: list[dict[str, object]]) -> frozenset[str]:
    """Name the tests that passed: their call did, and no step is unverified."""
    of = {
        kind: frozenset(str(one["test"]) for one in report if one.get("kind") == kind)
        for kind in ("passed", "unverified")
    }
    return of["passed"] - of["unverified"]


def _stopped(outcome: str, report: list[dict[str, object]], returned: int) -> Seen:
    """Say how a run ended that didn't go through, and which test began last."""
    if outcome not in BROKEN:
        return Seen(outcome)
    started = [str(one["test"]) for one in report if one["phase"] == "started"]
    how = f"signal {-returned}" if returned < 0 else f"exit {returned}"
    wrote = next((str(one["said"]) for one in report if one["phase"] == "stderr"), "")
    said = f"{how}: {wrote}" if wrote else how
    return Seen(outcome, started[-1] if started else "", said=said)


def judged(report: list[dict[str, object]], returned: int, base: Baseline) -> Seen:
    """Read a run from its report and the exit code of its process."""
    end = next((one for one in report if one["phase"] == "end"), None)
    why = _unfinished(end, returned)
    if why or end is None:
        return _stopped(why, report, returned)
    said = [
        {**one, "kind": "unproved"}
        if one.get("kind") == "assertion" and one["test"] not in base.passed
        else one
        for one in report
    ]
    for phase, kind, name in SHOWN:
        for one in said:
            # A skip is only what its own row says.
            fits = kind == one.get("kind") if kind else one.get("kind") != "unverified"
            if phase in ("", one["phase"]) and fits:
                if name == NOTICED and not _whole(report, end):
                    return _stopped(_broken(end), report, returned)
                test, at = str(one["test"]), str(one.get("at", ""))
                return Seen(name, test, str(one["phase"]), str(one["said"]), at)
    if not _whole(report, end):
        return _stopped(_broken(end), report, returned)
    # "Not noticed" is said of exactly the tests that passed without the fault.
    every = end["ended"] == pytest.ExitCode.OK and _passed(report) == base.passed
    return Seen(UNNOTICED if every else UNVERIFIED)


def _broken(end: dict[str, object]) -> str:
    collected = end["collected"] and end["ended"] != pytest.ExitCode.NO_TESTS_COLLECTED
    return "cut short" if collected else "no tests"


# The signature of ``cache`` brings in an implicit Any; none is written here.
@cache  # type: ignore[misc]
def _imported(test: Path) -> frozenset[str]:
    """Name what a test file imports; nothing if it can't be read as Python."""
    try:
        tree = ast.parse(test.read_bytes())
    except (SyntaxError, ValueError):
        return frozenset()
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(one.name for one in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.add(node.module)
            found.update(f"{node.module}.{one.name}" for one in node.names)
    return frozenset(found)


def own_tests(path: Path) -> list[str]:
    """Name the test files that import the module at ``path``, its name first.

    For the order of the quick run only: a wrong one costs time, but where a run
    hangs or is killed it can decide between "noticed" and "ran too long" or
    "no report".
    """
    module = ".".join(path.relative_to(SOURCE).with_suffix("").parts)
    name = f"_{path.stem.lstrip('_')}_"
    own = [
        test
        for test in sorted((ROOT / "tests" / "units").rglob("*.py"))
        if module in _imported(test)
    ]
    named = [test for test in own if name in f"_{test.stem}_"]
    rest = [test for test in own if test not in named]
    return [test.relative_to(ROOT).as_posix() for test in (*named, *rest)]


def _test_files() -> list[str]:
    """Name every file of the unit tests that pytest collects from."""
    units = ROOT / "tests" / "units"
    found = {*units.rglob("test_*.py"), *units.rglob("*_test.py")}
    return sorted(one.relative_to(ROOT).as_posix() for one in found)


def files() -> list[list[str]]:
    """Give the test files of each part."""
    found: list[list[str]] = [[] for _ in PARTS]
    for test in _test_files():
        name = test.rpartition("/")[2]
        of = [
            (len(start), at)
            for at, starts in enumerate(PARTS)
            for start in starts
            if name.startswith(start)
        ]
        if of:
            found[max(of)[1]].append(test)
    return found


def misplaced(parts: list[list[str]]) -> str:
    """Name a test file that isn't in exactly one of ``parts``, or nothing."""
    held = Counter(test for part in parts for test in part)
    return next(
        (
            f"{test} is in {held[test]} parts"
            for test in _test_files()
            if held[test] != 1
        ),
        "",
    )


def _tail(text: str, made: Path) -> str:
    """Give the end of what a run wrote, without the paths of the machine.

    The records are public. Cut only after that: a cut path isn't known again.
    """
    roots = (
        (made, "<run>"),
        (ROOT, "<repo>"),
        (Path(sys.prefix), "<python>"),
        (Path(sys.base_prefix), "<python>"),
        (Path.home(), "<home>"),
    )
    named = {
        str(one): word
        for root, word in roots
        for one in (root, root.resolve())
        if len(one.parts) > 1
    }
    for root in sorted(named, key=len, reverse=True):
        text = text.replace(root, named[root])
    lines = PATH.sub("<path>", text).strip().splitlines()
    return "\n".join(lines[-LINES:])[-TAIL:]


def _run(
    path: Path,
    faulty: str,
    options: tuple[str, ...],
    seconds: int,
    *,
    of: Baseline | None = None,
) -> tuple[list[dict[str, object]], int] | None:
    """Run ``tests`` once, against a copy that holds ``faulty`` at ``path``.

    A run that stops at the first failure starts with the module's own files.
    ``of`` is the part to run, all tests if none: any run ends after an assertion
    of a test that passed in its baseline failed in its call.
    Give its report and exit code, or ``None`` if it ran too long.
    """
    of = of or Baseline("")
    with tempfile.TemporaryDirectory() as made:
        copied = Path(made) / "src"
        ignored: Callable[[str, list[str]], set[str]] = shutil.ignore_patterns(
            "__pycache__"
        )
        shutil.copytree(SOURCE, copied, ignore=ignored)
        (copied / path.relative_to(SOURCE)).write_text(faulty, encoding="utf-8")
        report = Path(made) / "report"
        counted = Path(made) / "counts"
        counted.write_text("\n".join(sorted(of.passed)), encoding="utf-8")
        first = own_tests(path) if "-qx" in options else []
        try:
            ran = subprocess.run(
                (
                    *PYTEST,
                    *options,
                    # pytest's own folder of the user is cleaned by every run
                    # that ends: runs side by side would break each other.
                    *("--basetemp", str(Path(made) / "tmp")),
                    *("-o", f"pythonpath={copied}", *of.tests),
                ),
                cwd=ROOT,
                env={
                    **CLEAN,
                    "FAULT_REPORT": str(report),
                    "FAULT_TESTS": str(ROOT / "tests"),
                    "FAULT_FIRST": os.pathsep.join(first),
                    "FAULT_COUNTS": str(counted),
                },
                capture_output=True,
                timeout=seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return None
        said = report.read_text("utf-8") if report.exists() else ""
        rows = [_read(line) for line in said.splitlines()]
        wrote = _tail(ran.stderr.decode(errors="replace"), Path(made))
        return [*rows, {"phase": "stderr", "said": wrote}], ran.returncode


def baselines() -> list[Baseline]:
    """Run each part once without a fault; stop at one that can't be built on."""
    found: list[Baseline] = []
    for part in files():
        found.append(baseline(tuple(part)))
        if found[-1].why:
            break
    return found


def baseline(tests: tuple[str, ...] = EVERY) -> Baseline:
    """Run the tests of ``tests`` once without a fault: once, whatever it shows."""
    # Given none, pytest would run every test that it finds.
    if not tests:
        return Baseline("no test file", tests=tests)
    clean = SOURCE / "dotmac_core" / "__init__.py"
    began = monotonic()
    part = Baseline("", tests=tests)
    ran = _run(clean, clean.read_text(encoding="utf-8"), *RUNS[-1], of=part)
    took = monotonic() - began
    if ran is None:
        return Baseline("ran too long")
    report, returned = ran
    end = next((one for one in report if one["phase"] == "end"), None)
    why = _unfinished(end, returned)
    if why or end is None:
        return Baseline(why)
    # Every collected test passed, once: no skip, xfail or other unverified step.
    spoils = ("assertion", "exception", "xpass", "error", "unverified")
    bad = [str(one["test"]) for one in report if one.get("kind") in spoils]
    passed = _passed(report)
    started = [str(one["test"]) for one in report if one["phase"] == "started"]
    bad += [one for one, n in Counter(started).items() if n > 1 or one not in passed]
    if bad:
        return Baseline(f"not passed, or named twice: {bad[0]}")
    ran_all = started and len(started) == end["collected"]
    if not (ran_all and _whole(report, end) and returned == pytest.ExitCode.OK):
        return Baseline("the run didn't go through")
    return Baseline("", passed, took, tests)


def _in_order(path: Path, parts: tuple[Baseline, ...]) -> list[Baseline]:
    """Put the part with the module's own tests first, then the others as given."""
    # Of one part there is no order to find.
    if len(parts) == 1:
        return list(parts)
    first = next(
        (part for test in own_tests(path) for part in parts if test in part.tests),
        None,
    )
    rest = [part for part in parts if part is not first]
    return rest if first is None else [first, *rest]


def _strength(seen: Seen) -> int:
    """Rank what two parts showed as one run of both would: the lowest counts."""
    return next(
        (
            at
            for at, (phase, _, name) in enumerate(SHOWN)
            if name == seen.outcome and phase in ("", seen.phase)
        ),
        len(SHOWN),
    )


def _unloaded(report: list[dict[str, object]], returned: int) -> bool:
    """Whether the quick run ended at a file that didn't load, before any test.

    pytest then says that it was interrupted, as it does of a real interrupt.
    """
    end = next((one for one in report if one["phase"] == "end"), None)
    return (
        end is not None
        and returned == end["ended"]
        and any(
            one["phase"] == "collect" and one.get("kind") == "error" for one in report
        )
        and not any(one["phase"] == "started" for one in report)
    )


def _noticed(seen: Seen, earlier: Seen | None) -> Seen:
    """Keep beside an assertion that the first run didn't go through, or lost tests."""
    if not earlier or earlier.outcome not in LOST:
        return seen
    first = f"{earlier.outcome}, {earlier.test}, {earlier.said}"
    return replace(seen, said=f"{seen.said} | first run: {first}")


def outcome(path: Path, faulty: str, base: Baseline, *more: Baseline) -> Seen:
    """Run the unit tests against a copy that holds one fault.

    Only an assertion counts as noticed: of a test that passed without the
    fault, while it ran, in a run that went through. Not a stop while loading, in
    setup or teardown, another exception or one from the program itself, a skip
    or an expected failure, a timeout or a run without a report.

    Each baseline is of one part of the tests, run one after another. It is not
    noticed only if every part lets it pass. A part that runs too long ends it,
    and so does a part that is lost: only an assertion of that part itself, in
    the second run, counts then (DEC-059). A part that didn't load or raised
    doesn't keep an assertion of another from counting. No part runs after the
    one that notices it.
    """
    parts = _in_order(path, (base, *more))
    earlier: Seen | None = None
    seen = Seen("no report")
    took: list[Took] = []
    for options, least in RUNS:
        other: list[Seen] = []
        for part in parts:
            seconds = min(MOST, max(least, math.ceil(SLOWER * part.seconds)))
            began = monotonic()
            ran = _run(path, faulty, options, seconds, of=part)
            took.append(Took(round(monotonic() - began, 1), seconds))
            if ran is None:
                return Seen("ran too long", runs=tuple(took))
            seen = judged(*ran, part)
            if seen.outcome == NOTICED:
                return replace(_noticed(seen, earlier), runs=tuple(took))
            if seen.outcome == UNNOTICED:
                continue
            other.append(seen)
            lost = seen.outcome in LOST
            # The quick run ends at the first failure.
            if "-qx" in options:
                if lost and not _unloaded(*ran):
                    parts = [part]
                break
            if lost:
                return replace(seen, runs=tuple(took))
        if not other:
            # A run that passes doesn't take back what an earlier one showed.
            return replace(earlier or seen, runs=tuple(took))
        earlier = min(other, key=_strength)
    return replace(earlier or seen, runs=tuple(took))


def every() -> list[tuple[Path, str, str]]:
    """Give the full list: each module, description and faulty text, in order."""
    return [
        (path, said, faulty)
        for path in sorted(SOURCE.rglob("*.py"))
        for said, faulty in faults(path.read_text(encoding="utf-8"))
    ]


def repeated(full: list[tuple[Path, str, str]]) -> list[str]:
    """Name each fault whose faulty text of that file is in the list already.

    A list that holds one fault in the place of another has the right count and
    still doesn't try them all.
    """
    seen: set[tuple[Path, str]] = set()
    again: list[str] = []
    for path, said, faulty in full:
        if (path, faulty) in seen:
            again.append(f"the same faulty text twice: {path.name} {said}")
        seen.add((path, faulty))
    return again


def modules() -> list[Path]:
    """List the modules of the source tree: what must have a control each."""
    return sorted(SOURCE.rglob("*.py"))


def written_back(path: Path) -> str:
    """Give a module as its control holds it: parsed and written again."""
    return ast.unparse(ast.parse(path.read_text(encoding="utf-8")))


def controls() -> list[tuple[Path, str, str]]:
    """Give each module written back without a fault, as a fault would be."""
    return [(path, "control", written_back(path)) for path in modules()]


def code(faulty: str) -> str:
    """Name a faulty module, so that two lists can be compared."""
    return hashlib.sha256(faulty.encode()).hexdigest()


def workers(parts: int) -> int:
    """Say how many faults to try at once; a shard has its runner to itself."""
    cores = os.cpu_count() or 4
    return cores if parts > 1 else max(2, cores // 2)


def _line(
    control: bool,  # noqa: FBT001
    of: list[tuple[Path, str, str]],
    at: int,
    what: Seen,
    shard: tuple[int, int],
) -> str:
    """Give one row of the record, of a fault or of a module's control.

    Which it is says the list it stands in, ``of``, never its description. A
    shard's row says which it was of that list.
    """
    path, said, faulty = of[at]
    kind: dict[str, object] = {"control": True} if control else {"fault": said}
    seen: dict[str, object] = asdict(what)
    row = {"file": path.name, **kind, **seen}
    part, parts = shard
    if parts > 1:
        row |= {"index": at, "of": len(of), "code": code(faulty)}
        row |= {"part": part, "parts": parts} | origin()
    return f"{json.dumps(row)}\n"


def _measured() -> list[Baseline]:
    """Give each part's run without a fault, or say why there is no evidence."""
    lost = misplaced(files())
    if lost:
        print(f"no evidence: {lost}")
        return []
    found = baselines()
    if found[-1].why:
        at = f"part {len(found)} of {len(PARTS)}"
        print(f"no passing baseline: {found[-1].why} ({at})")
        return []
    for at_part, one in enumerate(found, 1):
        print(f"part {at_part}: {len(one.passed)} tests in {one.seconds:.1f} s")
    return found


def main(record: str = "", part: int = 1, parts: int = 1) -> int:
    """Try every fault in every module; write each result to ``record``, if given.

    With ``parts`` over one, try only the faults and controls of shard ``part``,
    and say in each row which of the full list it was.
    """
    bases = _measured()
    if not bases:
        return 1
    # Listed here, not by ``controls``: a list isn't complete because it says so.
    # In this order too: a shard's part is taken by the place in the list.
    sources = modules()
    unchanged, full = controls(), every()
    if not sources or [path for path, _, _ in unchanged] != sources:
        print("no evidence: not one control for every module")
        return 1
    twice = repeated(full)
    if twice:
        print(f"no evidence: {twice[0]}")
        return 1
    if not range(part - 1, len(full), parts):
        print("no evidence: no fault to try")
        return 1
    shard = (part, parts)
    # A shard writes each row as it has it: stopped, it shows how far it came.
    listed = Path(record) if record and parts > 1 else None
    lock = threading.Lock()
    if listed:
        listed.write_text("", "utf-8")

    def attempt(control: bool, at: int) -> Seen:  # noqa: FBT001
        of = unchanged if control else full
        what = outcome(of[at][0], of[at][2], *bases)
        if listed:
            with lock, listed.open("a", encoding="utf-8") as kept:
                kept.write(_line(control, of, at, what, shard))
        return what

    # Two lists from here to the verdict: the controls and the faults.
    mine = [range(part - 1, len(of), parts) for of in (unchanged, full)]
    with ThreadPoolExecutor(max_workers=workers(parts)) as pool:
        # Both are handed to the pool before either is waited for.
        running = [
            pool.map(partial(attempt, control), places)
            for control, places in zip((True, False), mine, strict=True)
        ]
        held, tried = (list(one) for one in running)
    if record:
        lines = [
            _line(control, of, at, what, shard)
            for control, of, places, seen in (
                (True, unchanged, mine[0], held),
                (False, full, mine[1], tried),
            )
            for at, what in zip(places, seen, strict=True)
        ]
        Path(record).write_text("".join(lines), "utf-8")
    return _verdict(
        [(unchanged[at][0], what) for at, what in zip(mine[0], held, strict=True)],
        [
            (full[at][0], full[at][1], what)
            for at, what in zip(mine[1], tried, strict=True)
        ],
    )


def _verdict(held: list[tuple[Path, Seen]], tried: list[tuple[Path, str, Seen]]) -> int:
    """Say what the run showed; without clean controls it shows nothing."""
    spoiled = [(path, what) for path, what in held if what.outcome != UNNOTICED]
    for path, what in spoiled:
        why = f"{what.outcome} {what.test} {what.at} {what.said}"
        print(f"no evidence: the control of {path.name}: {why}")
    if spoiled:
        return 1
    for path, said, what in tried:
        if what.outcome != NOTICED:
            print(f"{what.outcome}: {path.name} {said} {what.test} {what.at}")
    counts = Counter(what.outcome for _, _, what in tried)
    others = ", ".join(f"{n} {one}" for one, n in counts.items() if one != NOTICED)
    print(f"faults: {counts[NOTICED]} of {len(tried)} noticed by a test; {others}")
    return counts[NOTICED] != len(tried)


def run(argv: list[str]) -> int:
    """Read ``[record]`` or ``record --shard k/n``; refuse any other shard."""
    if not any(one.startswith("--shard") for one in argv):
        return main(argv[0]) if argv else main()
    match argv:
        case [record, "--shard", shard] if not record.startswith("-"):
            found = re.fullmatch(r"([0-9]+)/([0-9]+)", shard)
            if found and 1 <= int(found[1]) <= int(found[2]):
                part, parts = int(found[1]), int(found[2])
                if part > len(every()):
                    print("faults: nothing to try")
                    return 1
                return main(record, part, parts)
        case _:
            pass
    print("usage: faults.py [record] | faults.py record --shard k/n, 1 <= k <= n")
    return 2


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
