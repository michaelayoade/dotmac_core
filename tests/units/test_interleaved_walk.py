"""The walk of ``interleaved``: a pair that it can't keep to is walked anew.

``every`` takes the steps of the first call once. A call whose steps change must not
lose a place by that: both ways to see it are made to happen here.
"""

from collections.abc import Callable
from itertools import count
from typing import Any

import interleaved
import pytest
from fixed import gives, read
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
