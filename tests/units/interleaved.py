"""A second call at every place of a first one, in two orders.

A thread can be stopped between any two instructions. Here each place where one could
be stopped inside the modules is met once, one after another, in two orders. ``between``
runs the second call whole while the first one waits there. ``halfway`` lets the second
come to the same place and wait too, then the first ends, then the second: what one
call puts aside and takes back, as a stack or by hand, is then the other one's. There
the second runs in its own thread, but only one of the two goes on at a time. Either
way nothing rests on luck or on waiting.

``every`` takes the steps of the first call once for a pair, and then watches only the
function of the place where the two meet. Where a place isn't reached, or the steps
differ at the end, the pair is walked anew, with the steps counted at every place.

Two calls that stop before an instruction that only moves the frame's own values end as
two that stop after it: a call shares nothing by it. So of such places one is met for
all, the one before the next instruction that does more.

Which pairs of calls are met: a pair may be left out only if another has the same
things in common and the same things different, or if each of its places is one of
another run of the same two calls. That two differ in more is no reason: what a
wrong program keeps by the kind, the person, the evidence or the entry shows only
when two calls agree in that and differ in the rest.
"""

import dis
import sys
import threading
from collections import Counter
from collections.abc import Callable
from functools import partial
from itertools import count
from types import CodeType
from typing import Final

from dotmac_core import _asking, actor, context

_FILES: Final = frozenset(one.__file__ for one in (actor, context, _asking))
#: Some three times the steps of the longest call. A call whose steps grow with every
#: call before it would never end.
LIMIT: Final = 2000
#: Only a hang is ever waited for this long; the order rests on no time.
_PATIENCE: Final = 60
_EVENTS: Final = sys.monitoring.events
#: The optimiser's number, which nothing else takes: ``test_kind_asked_once`` takes 4,
#: a step counter of the tests of structures keeps 3, and there are no others free.
_TOOL: Final = sys.monitoring.OPTIMIZER_ID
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


#: A place of a first call: the function, the instruction or line in it, and for
#: which time the call comes there.
type _Place = tuple[CodeType, int, int]


class _Meeting:
    """Who has stopped where, and the thread of the second call.

    The place where the first call stops is its step ``at``, or ``place`` where that
    is given. With ``threaded`` false the second call runs whole there, in the same
    thread.
    """

    def __init__(
        self,
        second: Callable[[], object],
        at: int,
        *,
        fine: bool = True,
        place: _Place | None = None,
        threaded: bool = True,
    ) -> None:
        self.second = second
        self.at = at
        self.place = place
        self.threaded = threaded
        self.fine = fine
        self.steps = count()
        self.ran: list[object] = []
        self.broke: list[BaseException] = []
        self.halted, self.go = threading.Event(), threading.Event()
        self.mine = threading.get_ident()
        self.seen: Counter[tuple[bool, CodeType, int]] = Counter()
        #: Where the first call stopped, and for which time at that place.
        self.aim: _Place | None = None
        self.stopped = False
        self.other: threading.Thread | None = None

    def step(self, code: CodeType, place: int) -> object:
        # Never told of this place again, so that it costs nothing from here on.
        if code.co_filename not in _FILES or (
            self.fine and code.co_code[place] in _OWN
        ):
            return sys.monitoring.DISABLE
        first = threading.get_ident() == self.mine
        if self.other is None if first else not self.stopped:
            self.seen[first, code, place] += 1
            here = code, place, self.seen[first, code, place]
            if first and self.reached(here):
                self.aim = here
                self.meet_at(code)
            elif not first and here == self.aim:
                self.wait_here()
        return None

    def reached(self, here: _Place) -> bool:
        if self.place is None:
            return next(self.steps) == self.at
        return here == self.place

    def meet_at(self, code: CodeType) -> None:
        """Run the second call, as far as it goes before the first goes on."""
        if self.threaded:
            self.start()
        else:
            sys.monitoring.set_local_events(_TOOL, code, _EVENTS.NO_EVENTS)
            self.meet()

    def start(self) -> None:
        """Run the second call until it waits at the same place, or ends."""
        self.other = threading.Thread(target=self.meet, daemon=True)
        self.other.start()
        if not self.halted.wait(_PATIENCE):
            message = "the second call neither waits nor ends"
            raise RuntimeError(message)

    def meet(self) -> None:
        try:
            self.ran.append(self.second())
        except BaseException as raised:  # noqa: BLE001  # raised again below
            self.broke.append(raised)
        finally:
            self.halted.set()

    def wait_here(self) -> None:
        self.stopped = True
        self.halted.set()
        if not self.go.wait(_PATIENCE):
            self.broke.append(RuntimeError("the first call never ends"))

    def end(self) -> None:
        """Let the second call go on, and see it out."""
        self.go.set()
        if self.other is not None:
            self.other.join(_PATIENCE)
            if self.other.is_alive():
                self.broke.append(RuntimeError("the second call never ends"))


def halfway(
    first: Callable[[], object],
    second: Callable[[], object],
    at: int,
    *,
    fine: bool = True,
) -> tuple[object, list[object]]:
    """Stop both halfway: first at step ``at``, then second at the same place.

    A step is one instruction, or with ``fine`` false one line. The first then ends,
    then the second. One thread goes on at a time, by two events, so the order is the
    same every time. A second call that never comes to the place ends before the first
    goes on. A first call with no step ``at`` runs alone.
    """
    meeting = _Meeting(second, at, fine=fine)
    told = _EVENTS.INSTRUCTION if fine else _EVENTS.LINE
    sys.monitoring.use_tool_id(_TOOL, "interleaved")
    try:
        sys.monitoring.register_callback(_TOOL, told, meeting.step)
        sys.monitoring.set_events(_TOOL, told)
        answer = first()
        # The last place: after all that the first call does.
        if meeting.other is None and next(meeting.steps) == at:
            meeting.start()
    finally:
        meeting.end()
        sys.monitoring.set_events(_TOOL, _EVENTS.NO_EVENTS)
        sys.monitoring.register_callback(_TOOL, told, None)
        sys.monitoring.free_tool_id(_TOOL)
    if meeting.broke:
        raise meeting.broke[0]
    return answer, meeting.ran


#: The two orders in which two calls are met at a place. The first runs both in one
#: thread, so that it also meets what is kept for each thread.
ORDERS: Final = (between, halfway)


def _ignored(code: CodeType, place: int) -> object:
    """Take no note of a step."""
    del code, place
    return None


class _Walk:
    """One pair, with the steps of the first call taken once.

    The tool is held for the whole pair, and at each place only the function of that
    place is watched.
    """

    def __init__(
        self,
        first: Callable[[], object],
        second: Callable[[], object],
        judge: Callable[[object, list[object], int, str], None],
        *,
        fine: bool,
    ) -> None:
        self.first = first
        self.second = second
        self.judge = judge
        self.fine = fine
        self.told = _EVENTS.INSTRUCTION if fine else _EVENTS.LINE
        self.step: Callable[[CodeType, int], object] = _ignored

    def heard(self, code: CodeType, place: int) -> object:
        return self.step(code, place)

    def places(self) -> list[_Place]:
        """Run the first call alone, and give its places in their order."""
        found: list[_Place] = []
        seen: Counter[tuple[CodeType, int]] = Counter()

        def note(code: CodeType, place: int) -> object:
            if code.co_filename not in _FILES or (
                self.fine and code.co_code[place] in _OWN
            ):
                return sys.monitoring.DISABLE
            seen[code, place] += 1
            found.append((code, place, seen[code, place]))
            return None

        self.step = note
        sys.monitoring.set_events(_TOOL, self.told)
        try:
            self.first()
        finally:
            sys.monitoring.set_events(_TOOL, _EVENTS.NO_EVENTS)
        return found

    def meet(self, at: int, place: _Place, *, threaded: bool) -> bool:
        """Meet the two calls at one place; say whether the first call came there."""
        meeting = _Meeting(
            self.second, at, fine=self.fine, place=place, threaded=threaded
        )
        self.step = meeting.step
        code = place[0]
        sys.monitoring.set_local_events(_TOOL, code, self.told)
        try:
            answer = self.first()
        finally:
            meeting.end()
            sys.monitoring.set_local_events(_TOOL, code, _EVENTS.NO_EVENTS)
        if meeting.broke:
            raise meeting.broke[0]
        if meeting.aim is None:
            return False
        self.judge(answer, meeting.ran, at, "halfway" if threaded else "between")
        return True

    def last(self, at: int, *, threaded: bool) -> None:
        """Meet the two after all that the first call does."""
        meeting = _Meeting(self.second, at, fine=self.fine, threaded=threaded)
        answer = self.first()
        if threaded:
            meeting.start()
        else:
            meeting.meet()
        meeting.end()
        if meeting.broke:
            raise meeting.broke[0]
        self.judge(answer, meeting.ran, at, "halfway" if threaded else "between")

    def walked(self) -> int | None:
        """Meet every place but the first; count the places.

        Give ``None`` where the first call didn't come to a place, or no longer
        takes the steps that it took: the pair is then walked anew.
        """
        places = self.places()
        # Each place starts from what the second call left, as in a walk anew.
        self.second()
        for at in range(1, len(places)):
            for threaded in (False, True):
                if not self.meet(at, places[at], threaded=threaded):
                    return None
        if places:
            self.last(len(places), threaded=False)
            self.last(len(places), threaded=True)
        return len(places) + 1 if self.places() == places else None


def _kept(walk: _Walk) -> int | None:
    sys.monitoring.use_tool_id(_TOOL, "interleaved")
    try:
        sys.monitoring.register_callback(_TOOL, walk.told, walk.heard)
        return walk.walked()
    finally:
        sys.monitoring.set_events(_TOOL, _EVENTS.NO_EVENTS)
        sys.monitoring.register_callback(_TOOL, walk.told, None)
        sys.monitoring.free_tool_id(_TOOL)


def _met(
    first: Callable[[], object],
    second: Callable[[], object],
    at: int,
    judge: Callable[[object, list[object], int, str], None],
    *,
    fine: bool,
) -> bool:
    """Meet the two at step ``at`` in both orders, each step counted anew."""
    for meet in ORDERS:
        answer, ran = meet(first, second, at, fine=fine)
        if not ran:
            return False
        judge(answer, ran, at, meet.__name__)
    return True


def walk_anew(
    first: Callable[[], object],
    second: Callable[[], object],
    judge: Callable[[object, list[object], int, str], None],
    *,
    fine: bool,
) -> int:
    """Walk a pair with the steps of the first call counted at every place."""
    at = 0
    while _met(first, second, at, judge, fine=fine):
        at += 1
        assert at < LIMIT
    return at


def every(
    first: tuple[Callable[[], object], object],
    second: tuple[Callable[[], object], object],
    *,
    fine: bool = True,
) -> int:
    """Judge both answers at each place where the first call can stop; count them.

    Each call comes with what it answers when it is alone. At each place both orders
    are met.
    """
    __tracebackhide__ = True
    (one, expected), (two, other) = first, second

    def judge(answer: object, ran: list[object], at: int, order: str) -> None:
        __tracebackhide__ = True
        got = (answer, ran[0])
        assert got == (expected, other), (at, order)

    # The first place before any other call, with whatever a first use does.
    if not _met(one, two, 0, judge, fine=fine):
        return 0
    anew = partial(walk_anew, one, two, judge, fine=fine)
    count_of = _kept(_Walk(one, two, judge, fine=fine))
    if count_of is None:
        return anew()
    assert count_of < LIMIT
    return count_of
