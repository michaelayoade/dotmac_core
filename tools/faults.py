"""Put one fault at a time into the code: each must make an assertion fail.

A fault that no test notices is reported. It means that a test is missing, or
that the code does something nobody asked for.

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
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest
from origin import origin

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

ROOT: Final = Path(__file__).resolve().parent.parent
SOURCE: Final = ROOT / "src"
#: Without options from outside, which could change what a run does.
CLEAN: Final = {
    **{name: value for name, value in os.environ.items() if name != "PYTEST_ADDOPTS"},
    "PYTHONDONTWRITEBYTECODE": "1",
    # Where ``fault_report`` is, the plugin that writes down what happened.
    "PYTHONPATH": str(ROOT / "tools"),
}
PYTEST: Final = (
    *(sys.executable, "-m", "pytest"),
    *("-p", "no:cacheprovider", "-p", "fault_report"),
)
#: First the quick run, which ends at the first failure. If that was a file that
#: didn't load, all that do load are run too; each with the seconds it may take.
RUNS: Final = ((("-qx",), 30), (("-q", "--continue-on-collection-errors"), 120))
#: The one outcome that counts: an assertion failed while a test ran.
NOTICED: Final = "noticed"
#: A test raised something else while it ran, and no assertion failed.
RAISED: Final = "raised"
#: A skip or an expected failure that the tests don't have without a fault.
UNVERIFIED: Final = "unverified"
UNNOTICED: Final = "not noticed"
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


#: The written types of names: of a class its fields, of a function its arguments.
type Names = dict[str, str]


def _written(annotation: ast.expr) -> str:
    return ast.unparse(annotation).removeprefix("Declared[").removesuffix("]")


@cache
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
    found = getattr(builtins, name, object)
    for node in tree.body:
        if (
            isinstance(node, ast.ImportFrom)
            and node.module in sys.stdlib_module_names
            and name in [one.name for one in node.names]
        ):
            found = getattr(importlib.import_module(node.module), name)
    try:
        type("Beside", (found,), {})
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
            line = getattr(node, "lineno", 0)
            yield f"line {line}: {was} {to}", ast.unparse(changed)


@dataclass(frozen=True, slots=True)
class Seen:
    """What a run showed, and the test that showed it."""

    outcome: str
    test: str = ""
    phase: str = ""
    said: str = ""
    #: The file and line of the assertion that failed, under ``tests``.
    at: str = ""


@dataclass(frozen=True, slots=True)
class Baseline:
    """The run without a fault; ``why`` it can't be built on, or nothing."""

    why: str
    #: The tests that are skipped or expected to fail without a fault.
    known: frozenset[str] = frozenset()
    #: The tests that passed: only their assertions count.
    passed: frozenset[str] = frozenset()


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


def _whole(end: dict[str, object]) -> bool:
    """Say whether tests were collected and the run says how they ended."""
    finished = (pytest.ExitCode.OK, pytest.ExitCode.TESTS_FAILED)
    return bool(end["collected"]) and end["ended"] in finished


def judged(report: list[dict[str, object]], returned: int, base: Baseline) -> Seen:
    """Read a run from its report and the exit code of its process."""
    end = next((one for one in report if one["phase"] == "end"), None)
    why = _unfinished(end, returned)
    if why or end is None:
        return Seen(why)
    said = [
        {**one, "kind": "unproved"}
        if one.get("kind") == "assertion" and one["test"] not in base.passed
        else one
        for one in report
    ]
    new = [one for one in said if str(one.get("test")) not in base.known]
    for phase, kind, name in SHOWN:
        for one in new if kind == "unverified" else said:
            # A skip is only what its own row says.
            fits = kind == one.get("kind") if kind else one.get("kind") != "unverified"
            if phase in ("", one["phase"]) and fits:
                if name == NOTICED and not _whole(end):
                    return Seen("no tests")
                test, at = str(one["test"]), str(one.get("at", ""))
                return Seen(name, test, str(one["phase"]), str(one["said"]), at)
    return Seen(UNNOTICED if _whole(end) else "no tests")


def _run(
    path: Path, faulty: str, options: tuple[str, ...], seconds: int
) -> tuple[list[dict[str, object]], int] | None:
    """Run the unit tests once, against a copy that holds ``faulty`` at ``path``.

    Give its report and exit code, or ``None`` if it ran too long.
    """
    with tempfile.TemporaryDirectory() as made:
        copied = Path(made) / "src"
        shutil.copytree(SOURCE, copied, ignore=shutil.ignore_patterns("__pycache__"))
        (copied / path.relative_to(SOURCE)).write_text(faulty, encoding="utf-8")
        report = Path(made) / "report"
        try:
            ran = subprocess.run(
                (*PYTEST, *options, "-o", f"pythonpath={copied}", "tests/units"),
                cwd=ROOT,
                env={
                    **CLEAN,
                    "FAULT_REPORT": str(report),
                    "FAULT_TESTS": str(ROOT / "tests"),
                },
                capture_output=True,
                timeout=seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return None
        said = report.read_text("utf-8") if report.exists() else ""
        return [json.loads(line) for line in said.splitlines()], ran.returncode


def baseline() -> Baseline:
    """Run all the unit tests once without a fault: once, whatever it shows."""
    clean = SOURCE / "dotmac_core" / "__init__.py"
    ran = _run(clean, clean.read_text(encoding="utf-8"), *RUNS[-1])
    if ran is None:
        return Baseline("ran too long")
    report, returned = ran
    end = next((one for one in report if one["phase"] == "end"), None)
    why = _unfinished(end, returned)
    if why or end is None:
        return Baseline(why)
    of = {
        kind: frozenset(str(one["test"]) for one in report if one.get("kind") == kind)
        for kind in ("passed", "unverified")
    }
    failed = next(
        (
            one
            for one in report
            if one.get("kind") in ("assertion", "exception", "xpass", "error")
        ),
        None,
    )
    if failed is not None:
        why = f"a failure in {failed['test']}"
    elif not (_whole(end) and of["passed"] and returned == pytest.ExitCode.OK):
        why = "no test passed, or the run didn't end well"
    return Baseline(why, of["unverified"], of["passed"])


def outcome(path: Path, faulty: str, base: Baseline) -> Seen:
    """Run the unit tests against a copy that holds one fault.

    Only an assertion counts as noticed: of a test that passed without the
    fault, while it ran, in a run that went through. Not a stop while loading, in
    setup or teardown, another exception or one from the program itself, a skip
    or an expected failure, a timeout or a run without a report.
    """
    seen, earlier = Seen("no report"), None
    for options, seconds in RUNS:
        ran = _run(path, faulty, options, seconds)
        if ran is None:
            return Seen("ran too long")
        seen = judged(*ran, base)
        if seen.outcome == NOTICED:
            return seen
        if seen.outcome == UNNOTICED:
            # A run that passes doesn't take back what an earlier one showed.
            return earlier or seen
        earlier = seen
    return seen


def every() -> list[tuple[Path, str, str]]:
    """Give the full list: each module, description and faulty text, in order."""
    return [
        (path, said, faulty)
        for path in sorted(SOURCE.rglob("*.py"))
        for said, faulty in faults(path.read_text(encoding="utf-8"))
    ]


def code(faulty: str) -> str:
    """Name a faulty module, so that two lists can be compared."""
    return hashlib.sha256(faulty.encode()).hexdigest()


def workers(parts: int) -> int:
    """Say how many faults to try at once; a shard has its runner to itself."""
    cores = os.cpu_count() or 4
    return cores if parts > 1 else max(2, cores // 2)


def _line(
    full: list[tuple[Path, str, str]], at: int, what: Seen, shard: tuple[int, int]
) -> str:
    """Give one row of the record; a shard's row says which of the full list."""
    path, said, faulty = full[at]
    row = {"file": path.name, "fault": said, **asdict(what)}
    part, parts = shard
    if parts > 1:
        row |= {"index": at, "of": len(full), "code": code(faulty)}
        row |= {"part": part, "parts": parts} | origin()
    return f"{json.dumps(row)}\n"


def main(record: str = "", part: int = 1, parts: int = 1) -> int:
    """Try every fault in every module; write each result to ``record``, if given.

    With ``parts`` over one, try only the faults of shard ``part``, and say in
    each row which of the full list it was.
    """
    base = baseline()
    if base.why:
        print(f"no passing baseline: {base.why}")
        return 1
    full = every()
    places = range(part - 1, len(full), parts)
    tried = [full[at] for at in places]
    # A shard writes each row as it has it: stopped, it shows how far it came.
    listed = Path(record) if record and parts > 1 else None
    lock = threading.Lock()
    if listed:
        listed.write_text("", "utf-8")

    def attempt(at: int) -> Seen:
        what = outcome(full[at][0], full[at][2], base)
        if listed:
            with lock, listed.open("a", encoding="utf-8") as kept:
                kept.write(_line(full, at, what, (part, parts)))
        return what

    with ThreadPoolExecutor(max_workers=workers(parts)) as pool:
        seen = list(pool.map(attempt, places))
    rows = list(zip(tried, seen, strict=True))
    for (path, said, _), what in rows:
        if what.outcome != NOTICED:
            print(f"{what.outcome}: {path.name} {said} {what.test} {what.at}")
    if record:
        lines = (
            _line(full, at, what, (part, parts))
            for at, what in zip(places, seen, strict=True)
        )
        Path(record).write_text("".join(lines), "utf-8")
    counts = Counter(what.outcome for what in seen)
    others = ", ".join(f"{n} {one}" for one, n in counts.items() if one != NOTICED)
    print(f"faults: {counts[NOTICED]} of {len(seen)} noticed by a test; {others}")
    return counts[NOTICED] != len(seen)


def run(argv: list[str]) -> int:
    """Read ``[record]`` or ``record --shard k/n``; refuse any other shard."""
    if not any(one.startswith("--shard") for one in argv):
        return main(*argv[:1])
    match argv:
        case [record, "--shard", shard] if not record.startswith("-"):
            found = re.fullmatch(r"([0-9]+)/([0-9]+)", shard)
            if found and 1 <= int(found[1]) <= int(found[2]):
                part, parts = int(found[1]), int(found[2])
                if part > len(every()):
                    print("faults: nothing to try")
                    return 1
                return main(record, part, parts)
    print("usage: faults.py [record] | faults.py record --shard k/n, 1 <= k <= n")
    return 2


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
