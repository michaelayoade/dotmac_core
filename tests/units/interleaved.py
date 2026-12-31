"""A whole second call between every two steps of a first one, without any thread.

A thread can be stopped between any two instructions. Here each place where one could
be stopped inside the two modules is met once, one after another: the same places every
time, so that nothing rests on luck or on waiting.
"""

import sys
from collections.abc import Callable
from itertools import count
from types import FrameType
from typing import Any, Final

from dotmac_core import _asking, actor, context

_FILES: Final = frozenset(one.__file__ for one in (actor, context, _asking))
#: Some three times the steps of the longest call. A call whose steps grow with every
#: call before it would never end.
LIMIT: Final = 2000


def between(
    first: Callable[[], object],
    second: Callable[[], object],
    at: int,
    *,
    fine: bool = True,
) -> tuple[object, list[object]]:
    """Run ``second`` whole at step ``at`` of ``first``, if ``first`` has that step.

    A step is one instruction, or with ``fine`` false one line.
    """
    steps = count()
    ran: list[object] = []
    broke: list[BaseException] = []

    told = "opcode" if fine else "line"

    def step(frame: FrameType, event: str, _: object) -> Any:  # noqa: ANN401
        frame.f_trace_opcodes = fine
        if event == told and next(steps) == at:
            try:
                # Nothing is traced while a trace function runs.
                ran.append(second())
            except BaseException as raised:  # noqa: BLE001  # raised again below
                broke.append(raised)
        return step

    def call(frame: FrameType, _: str, __: object) -> Any:  # noqa: ANN401
        if frame.f_code.co_filename not in _FILES:
            return None
        frame.f_trace_opcodes = fine
        return step

    before = sys.gettrace()
    # On 3.12 steps are told only if a frame asks for them before tracing starts.
    sys._getframe().f_trace_opcodes = True  # noqa: SLF001
    sys.settrace(call)
    try:
        answer = first()
    finally:
        sys.settrace(before)
    if broke:
        raise broke[0]
    return answer, ran


def every(
    first: tuple[Callable[[], object], object],
    second: tuple[Callable[[], object], object],
    *,
    fine: bool = True,
) -> int:
    """Judge both answers with the second call at each step of the first; count them.

    Each call comes with what it answers when it is alone.
    """
    __tracebackhide__ = True
    (one, expected), (two, other) = first, second
    at = 0
    while True:
        answer, ran = between(one, two, at, fine=fine)
        if not ran:
            return at
        got = (answer, ran[0])
        assert got == (expected, other), at
        at += 1
        assert at < LIMIT
