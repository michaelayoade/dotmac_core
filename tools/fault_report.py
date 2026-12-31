"""A pytest plugin for ``faults.py``: write down what happened, test by test.

One line of JSON for each file that didn't load, each step of a test that raised,
and one at the end. So nothing is read from the exit code of a process.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Final

import pytest

#: The environment names the file to write.
REPORT: Final = "FAULT_REPORT"


def _write(**said: object) -> None:
    with Path(os.environ[REPORT]).open("a", encoding="utf-8") as report:
        report.write(json.dumps(said) + "\n")


def pytest_collectreport(report: pytest.CollectReport) -> None:
    """Keep each file that didn't load."""
    if report.failed:
        _write(phase="collect", test=report.nodeid, kind="error", said="")


def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[object]) -> None:
    """Keep each step that raised: a failed assertion apart from anything else."""
    if call.excinfo is None or call.excinfo.errisinstance(pytest.skip.Exception):
        return
    # ``pytest.fail`` is also what a ``pytest.raises`` says that saw nothing raised.
    failed = call.excinfo.errisinstance((AssertionError, pytest.fail.Exception))
    lines = str(call.excinfo.value).splitlines()
    _write(
        phase=call.when,
        test=item.nodeid,
        kind="assertion" if failed else "exception",
        said=lines[0] if failed and lines else call.excinfo.typename,
    )


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Say how the run ended; without this line it didn't."""
    _write(phase="end", ended=int(exitstatus), collected=session.testscollected)
