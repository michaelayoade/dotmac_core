"""A pytest plugin for ``faults.py``: write down what happened, test by test.

One line of JSON for each file that didn't load or was skipped, each step of a
test that raised or wasn't run as usual, and one at the end. So nothing is read
from the exit code of a process.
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

#: The environment names the file to write, and the folder of the tests.
REPORT: Final = "FAULT_REPORT"
TESTS: Final = "FAULT_TESTS"


def _write(**said: object) -> None:
    with Path(os.environ[REPORT]).open("a", encoding="utf-8") as report:
        report.write(json.dumps(said) + "\n")


def pytest_collectreport(report: pytest.CollectReport) -> None:
    """Keep each file that didn't load, or was skipped as a whole."""
    if not report.passed:
        kind = "error" if report.failed else "unverified"
        _write(phase="collect", test=report.nodeid, kind=kind, said="")


def _from_the_tests(raised: pytest.ExceptionInfo[BaseException]) -> bool:
    """Say whether the tests or pytest raised it, not the program or what it calls."""
    source = Path(str(raised.traceback[-1].path))
    folders = (Path(os.environ[TESTS]), Path(_pytest.__file__).parent)
    return any(source.is_relative_to(folder) for folder in folders)


@pytest.hookimpl(wrapper=True, tryfirst=True)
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
        failed = call.excinfo.errisinstance(asserts) and _from_the_tests(call.excinfo)
        lines = str(call.excinfo.value).splitlines()
        _write(
            phase=report.when,
            test=item.nodeid,
            kind="assertion" if failed else "exception",
            said=lines[0] if failed and lines else call.excinfo.typename,
        )
    return report


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Say how the run ended; without this line it didn't."""
    _write(phase="end", ended=int(exitstatus), collected=session.testscollected)
