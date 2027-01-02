"""The walk of ``interleaved``: a pair that it can't keep to is walked anew.

``every`` takes the steps of the first call once. A call whose steps change must not
lose a place by that: both ways to see it are made to happen here.

What is met and judged is also written down here by hand, for a call of three noted
lines. The two ways of walking share how they stop a call, so one compared with the
other would not notice what they both leave out.
"""

import threading
from collections.abc import Callable
from functools import partial
from itertools import count
from typing import Any, Final

import interleaved
import pytest
from fixed import gives, read, said
from lets_in_access import NOW
from test_actor_interleaved import World

from dotmac_core.actor import Entry


def signing(longer: Callable[[int], bool]) -> Callable[[], object]:
    """Sign in, and in the runs that ``longer`` names also ask ``made``."""
    world = World()
    desk = gives(Entry, world, world, lambda: NOW)
    runs = count(1)

    def call() -> object:
        actor = read(gives(desk.actor, "ada"), "value")
        if longer(next(runs)):
            made = gives(desk.made, actor)
            assert made
        return read(actor, "evidence_id")

    return call


#: The runs of the first call that take more steps. Two meet the first place, and the
#: third takes the steps.
SHAPES: dict[str, Callable[[int], bool]] = {
    "always as long": lambda _: False,
    # The taken steps name places that no later run comes to.
    "longer when its steps are taken": lambda run: run == 3,
    # Every taken place is reached, and the steps differ at the end.
    "longer from then on": lambda run: run > 3,
}


@pytest.mark.parametrize("shape", list(SHAPES))
def test_a_pair_whose_steps_change_is_walked_anew(
    shape: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    walked: list[int] = []
    kept = interleaved.walk_anew

    def noted(*pair: Any, **how: Any) -> int:  # noqa: ANN401  # handed on as taken
        walked.append(kept(*pair, **how))
        return walked[-1]

    monkeypatch.setattr(interleaved, "walk_anew", noted)
    first = signing(SHAPES[shape])
    second = signing(SHAPES["always as long"])
    answers = (first, "session of ada"), (second, "session of ada")
    counted = interleaved.every(*answers)
    if shape == "always as long":
        assert walked == []
    else:
        assert walked == [counted]
    # Anew, every place of the call as it then is has been met.
    plain = signing(lambda _: shape == "longer from then on")
    assert counted == kept(plain, second, lambda *_: None, fine=True)


#: Every judgement of two calls of ``noted_call``, in its order: at each of the six
#: places first the second whole, then halfway. Each says both answers and who did
#: what, so also who ended first. A mark ``'`` says that the second ran in a thread of
#: its own.
MEETINGS: Final = (
    # Before the line that makes the mark, which notes nothing.
    "1 2: 2a 2b 2c 1a 1b 1c",
    "1 2: 1a 1b 1c 2'a 2'b 2'c",
    # Before the first note.
    "1 2: 2a 2b 2c 1a 1b 1c",
    "1 2: 1a 1b 1c 2'a 2'b 2'c",
    # Before the second line.
    "1 2: 1a 2a 2b 2c 1b 1c",
    "1 2: 1a 2'a 1b 1c 2'b 2'c",
    # Before the third line.
    "1 2: 1a 1b 2a 2b 2c 1c",
    "1 2: 1a 1b 2'a 2'b 1c 2'c",
    # Before the last line, which notes nothing.
    "1 2: 1a 1b 1c 2a 2b 2c",
    "1 2: 1a 1b 1c 2'a 2'b 2'c",
    # After all of it.
    "1 2: 1a 1b 1c 2a 2b 2c",
    "1 2: 1a 1b 1c 2'a 2'b 2'c",
)


def noted_call(who: str, journal: list[str], home: int) -> str:
    mark = who if threading.get_ident() == home else f"{who}'"
    journal.append(f"{mark}a")
    journal.append(f"{mark}b")
    journal.append(f"{mark}c")
    return who


class Told:
    """The answer that a call is expected to give; it notes what it is held against."""

    __hash__ = None  # type: ignore[assignment]

    def __init__(self, note: Callable[[object], bool]) -> None:
        self.note = note

    def __eq__(self, got: object) -> bool:
        return self.note(got)


def judged(
    monkeypatch: pytest.MonkeyPatch, refused: int | None = None
) -> tuple[int, list[str]]:
    """Walk two calls of ``noted_call``; note each judgement, refuse one of them.

    The judgements are counted by answer: two for each meeting, the first call's
    before the second's.
    """
    monkeypatch.setattr(interleaved, "_FILES", frozenset({__file__}))
    journal: list[str] = []
    noted: list[str] = []
    asked = count()
    home = threading.get_ident()

    def of_first(got: object) -> bool:
        noted.append(f"{got}")
        return next(asked) != refused

    def of_second(got: object) -> bool:
        # Both have just run to their ends, so theirs are the last notes.
        noted[-1] += f" {got}: {' '.join(journal[-6:])}"
        return next(asked) != refused

    # Only ``noted_call`` may have places: any other function here that a call ran
    # through would be walked too.
    first, second = (partial(noted_call, who, journal, home) for who in ("1", "2"))
    counted = interleaved.every(
        (first, Told(of_first)), (second, Told(of_second)), fine=False
    )
    return counted, noted


@pytest.mark.parametrize("walk", ["kept", "anew"])
def test_what_is_met_and_judged(walk: str, monkeypatch: pytest.MonkeyPatch) -> None:
    anew = walk == "anew"
    if anew:
        monkeypatch.setattr(interleaved, "_kept", lambda _: None)
    counted, noted = judged(monkeypatch)
    # The first place is met before any other call, and again by a walk anew.
    assert noted == [*(MEETINGS[:2] if anew else ()), *MEETINGS]
    assert counted == len(MEETINGS) // 2


@pytest.mark.parametrize("refused", range(2 * len(MEETINGS)))
def test_each_answer_of_each_meeting_can_fail_the_walk(
    refused: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    got = said(judged, monkeypatch, refused)
    assert got.startswith("AssertionError: ")
