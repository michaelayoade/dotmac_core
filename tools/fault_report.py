"""A pytest plugin for ``faults.py``: write down what happened, test by test.

One line of JSON for each file that didn't load or was skipped, each test that
passed, each step of a test that raised or wasn't run as usual, and one at the
end, with the exit code that the process must then have. Each test that started
and each that finished has a line too.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, Final

import _pytest
import pytest

if TYPE_CHECKING:
    from collections.abc import Generator

#: The environment names the file to write, the folder of the tests, the test
#: files to run first, and a file of the tests whose failed assertion counts.
REPORT: Final = "FAULT_REPORT"
TESTS: Final = "FAULT_TESTS"
FIRST: Final = "FAULT_FIRST"
COUNTS: Final = "FAULT_COUNTS"


def _write(**said: object) -> None:
    with Path(os.environ[REPORT]).open("a", encoding="utf-8") as report:
        report.write(json.dumps(said) + "\n")


def _counts(test: str) -> bool:
    named = os.environ.get(COUNTS, "")
    return bool(named) and test in Path(named).read_text("utf-8").split("\n")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Put the tests of the named files first, in that order; drop and add none.

    A stable sort by file, so each file's tests and fixtures stay together.
    Arguments can't do this: pytest merges a file into the folder that holds it.
    """
    named = os.environ.get(FIRST, "").split(os.pathsep)
    place = {name: at for at, name in enumerate(named)}

    def at(item: pytest.Item) -> int:
        return place.get(item.nodeid.partition("::")[0], len(place))

    items.sort(key=at)


def pytest_collectreport(report: pytest.CollectReport) -> None:
    """Keep each file that didn't load, or was skipped as a whole."""
    if not report.passed:
        kind = "error" if report.failed else "unverified"
        _write(phase="collect", test=report.nodeid, kind=kind, said="")


def _asserted_at(raised: pytest.ExceptionInfo[BaseException]) -> str:
    """Give the line of the tests that raised it, or nothing if none did.

    The frames of pytest are left out: what it raises for a test ends in that
    test, and what it raises for the program ends in the program. So are the
    frames of the tests that hide themselves, as a helper does: the line is then
    the one that called it. Only while a frame of the tests remains: a test that
    hides itself keeps its line.
    """
    pytests = Path(_pytest.__file__).parent
    tests = Path(os.environ[TESTS])
    every = [
        one
        for one in raised.traceback
        if not Path(str(one.path)).is_relative_to(pytests)
    ]
    shown = [
        one
        for one in every
        if not (Path(str(one.path)).is_relative_to(tests) and one.ishidden(raised))
    ]
    left = any(Path(str(one.path)).is_relative_to(tests) for one in shown)
    own = shown if left else every
    if not own or not Path(str(own[-1].path)).is_relative_to(tests):
        return ""
    return f"{Path(str(own[-1].path)).relative_to(tests)}:{own[-1].lineno + 1}"


# The signature of the hook marker brings in an implicit Any; none is written here.
@pytest.hookimpl(wrapper=True, tryfirst=True)  # type: ignore[misc]
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[object]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Keep each step that raised: a failed assertion apart from anything else."""
    # Outermost, so that skipping and expected failures are already judged.
    report = yield
    # A skip or an expected failure says nothing.
    if report.skipped or hasattr(report, "wasxfail"):
        _write(phase=report.when, test=item.nodeid, kind="unverified", said="")
    # Nothing raised and it failed: a pass that a strict ``xfail`` forbids.
    elif report.failed and call.excinfo is None:
        _write(phase=report.when, test=item.nodeid, kind="xpass", said="XPASS")
    elif call.excinfo is not None:
        # ``pytest.fail`` is also what a ``pytest.raises`` says that saw nothing raised.
        asserts = (AssertionError, pytest.fail.Exception)
        at = ""
        if call.excinfo.errisinstance(asserts):
            at = _asserted_at(call.excinfo)
        lines = [line for line in str(call.excinfo.value).splitlines() if line]
        _write(
            phase=report.when,
            test=item.nodeid,
            kind="assertion" if at else "exception",
            said=lines[0] if at and lines else call.excinfo.typename,
            at=at,
        )
        # Nothing that comes after can outweigh it, so the run ends here, as
        # with ``-x``: pytest tears everything down with this test.
        if at and report.when == "call" and _counts(item.nodeid):
            item.session.shouldfail = "an assertion that counts failed"
    elif report.when == "call":
        _write(phase="call", test=item.nodeid, kind="passed", said="")
    return report


def pytest_runtest_logstart(nodeid: str) -> None:
    """Say that a test began."""
    _write(phase="started", test=nodeid)


def pytest_runtest_logfinish(nodeid: str) -> None:
    """Not reached by a test that ``pytest.exit`` or an interrupt ended."""
    _write(phase="done", test=nodeid)


# The signature of the hook marker brings in an implicit Any; none is written here.
@pytest.hookimpl(wrapper=True, tryfirst=True)  # type: ignore[misc]
def pytest_sessionfinish(
    session: pytest.Session, exitstatus: int
) -> Generator[None, None, None]:
    """Say how the run ended; without this line it didn't.

    Written after the teardowns that are left for the end, and not at all if one
    of them ends the process.
    """
    yield
    _write(
        phase="end",
        ended=int(exitstatus),
        collected=session.testscollected,
        stopped=bool(session.shouldfail),
    )
