"""A whole second call between every two steps of a first one, without any thread.

A thread can be stopped between any two instructions. Here each place where one could
be stopped inside the two modules is met once, one after another: the same places every
time, so that nothing rests on luck or on waiting.

A second call before an instruction that only moves the frame's own values ends as one
after it: the first call shares nothing by it. So of such places one is met for all,
the one before the next instruction that does more.

Which pairs of calls are met: a pair may be left out only if another has the same
things in common and the same things different, or if each of its places is one of
another run of the same two calls. That two differ in more is no reason: what a
wrong program keeps by the kind, the person, the evidence or the entry shows only
when two calls agree in that and differ in the rest.
"""

import dis
import sys
from collections.abc import Callable
from itertools import count
from types import CodeType
from typing import Final

from dotmac_core import _asking, actor, context

_FILES: Final = frozenset(one.__file__ for one in (actor, context, _asking))
#: Some three times the steps of the longest call. A call whose steps grow with every
#: call before it would never end.
LIMIT: Final = 2000
_EVENTS: Final = sys.monitoring.events
#: One of the numbers that no debugger, profiler or coverage tool takes.
_TOOL: Final = 4
#: The instructions that only move values of their own frame. What isn't listed is
#: taken to do more, such as to read or to write what two calls share.
_OWN: Final = frozenset(
    dis.opmap[name]
    for name in (
        "LOAD_FAST",
        "LOAD_FAST_CHECK",
        "LOAD_FAST_AND_CLEAR",
        "LOAD_FAST_LOAD_FAST",
        "STORE_FAST",
        "STORE_FAST_STORE_FAST",
        "STORE_FAST_LOAD_FAST",
        "LOAD_CONST",
        "RETURN_CONST",
        "RETURN_VALUE",
        "PUSH_NULL",
        "KW_NAMES",
        "COPY",
        "SWAP",
        "NOP",
        "RESUME",
        "JUMP_FORWARD",
        "JUMP_BACKWARD",
        "IS_OP",
        "POP_JUMP_IF_NONE",
        "POP_JUMP_IF_NOT_NONE",
        "PUSH_EXC_INFO",
        "COPY_FREE_VARS",
        "MAKE_CELL",
        "BUILD_TUPLE",
        "BUILD_LIST",
    )
    if name in dis.opmap
) | frozenset(
    dis.opmap[name]
    for name in ("POP_JUMP_IF_TRUE", "POP_JUMP_IF_FALSE")
    if "TO_BOOL" in dis.opmap
)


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
    told = _EVENTS.INSTRUCTION if fine else _EVENTS.LINE

    def meet() -> None:
        try:
            ran.append(second())
        except BaseException as raised:  # noqa: BLE001  # raised again below
            broke.append(raised)

    def step(code: CodeType, place: int) -> object:
        # Never told of this place again, so that it costs nothing from here on.
        if code.co_filename not in _FILES or (fine and code.co_code[place] in _OWN):
            return sys.monitoring.DISABLE
        if next(steps) == at:
            # No step is told from here on: not those of the second call, and the
            # first one then runs to its end at full speed.
            sys.monitoring.set_events(_TOOL, _EVENTS.NO_EVENTS)
            meet()
        return None

    sys.monitoring.use_tool_id(_TOOL, "interleaved")
    try:
        sys.monitoring.register_callback(_TOOL, told, step)
        sys.monitoring.set_events(_TOOL, told)
        answer = first()
        # The last place: after all that the first call does.
        if next(steps) == at:
            sys.monitoring.set_events(_TOOL, _EVENTS.NO_EVENTS)
            meet()
    finally:
        sys.monitoring.set_events(_TOOL, _EVENTS.NO_EVENTS)
        sys.monitoring.register_callback(_TOOL, told, None)
        sys.monitoring.free_tool_id(_TOOL)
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
