"""``check_structures`` with a number of steps: a walk that never ends fails a claim.

A time limit ends a run and notices nothing. So each call gets far more lines of
``structure.py`` than it can need, and past them it raises an ``AssertionError``.
"""

import inspect
import sys
from types import CodeType

from dotmac_core import structure
from dotmac_core.structure import Structure

#: The structures of these tests take under 500 lines.
STEPS = 2_000
#: No debugger, coverage, profiler or optimiser has it; it is never freed, and
#: ``test_kind_asked_once`` takes 4.
TOOL = 3
_left = [sys.maxsize]


def _step(_code: CodeType, _line: int) -> None:
    _left[0] -= 1
    if _left[0] < 0:
        message = f"no end within {STEPS} steps"
        raise AssertionError(message)


def _count() -> None:
    """Count the lines of the module's own functions, from the first call on."""
    if sys.monitoring.get_tool(TOOL) is not None:
        return
    sys.monitoring.use_tool_id(TOOL, "steps")
    line = sys.monitoring.events.LINE
    sys.monitoring.register_callback(TOOL, line, _step)
    for one in vars(structure).values():
        if inspect.isfunction(one) and one.__module__ == structure.__name__:
            sys.monitoring.set_local_events(TOOL, one.__code__, line)


def walked(structures: tuple[Structure, ...]) -> object:
    """Ask ``check_structures``, and give it an end."""
    _count()
    _left[0] = STEPS
    try:
        return structure.check_structures(structures)
    finally:
        _left[0] = sys.maxsize
