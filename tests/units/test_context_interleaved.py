"""K11b: calls that overlap never show one call another's tenant, actor or answer."""

from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
from itertools import product
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read, said
from interleaved import LIMIT, between, every
from lets_in_access import BOB, LATER, NOW, entry, signed_in
from test_context_texts import line_parts, stored_parts

from dotmac_core.actor import Actor, ActorKind, Subject
from dotmac_core.context import Delegation, Delegations, Gate, Line
from dotmac_core.fields import Rejected

#: Each asked delegation: its number and what is wrong with it.
STORED: Final[dict[str, tuple[int, dict[str, object]]]] = {
    "one tenant": (1, {}),
    "another tenant": (2, {}),
    "withdrawn": (3, {"withdrawn": True}),
    "ended": (4, {"valid_until": NOW}),
    "another service": (5, {"service_id": UUID(int=99)}),
    "giver inactive": (6, {}),
    "unknown": (7, {}),
    "storage fails": (8, {}),
}
REFUSED: Final = {
    "withdrawn": "WITHDRAWN",
    "ended": "EXPIRED",
    "another service": "OTHER_SERVICE",
    "giver inactive": "GIVER",
    "unknown": "UNKNOWN",
}


def number(name: str) -> UUID:
    return UUID(int=600 + STORED[name][0])


class Storage(Delegations):
    """Holds a delegation of its own, with tenant, giver and lines, for each ID."""

    def __init__(self, shift: int) -> None:
        self.given: dict[UUID, tuple[Delegation, Subject] | None] = {}
        for name, (at, other) in STORED.items():
            giver = BOB if at == 1 else UUID(int=700 + at + shift)
            line = gives(Line, **line_parts(action=f"act_{at + shift}"))
            stored = gives(
                Delegation,
                **stored_parts(
                    **{
                        "id": number(name),
                        "giver_id": giver,
                        "tenant_id": UUID(int=800 + at + shift),
                        "lines": (line,),
                        "valid_until": LATER,
                        **other,
                    }
                ),
            )
            subject = gives(
                Subject, id=giver, kind=ActorKind.USER, active=name != "giver inactive"
            )
            self.given[number(name)] = (stored, subject)
        self.given[number("unknown")] = None

    @override
    def find(self, delegation_id: UUID) -> Any:
        if delegation_id == number("storage fails"):
            raise RuntimeError
        return self.given[delegation_id]


class Desk:
    """Two gates of one entry: the same delegation IDs, other tenants behind them."""

    def __init__(self, clock: Callable[[], datetime]) -> None:
        self.entry = gives(entry)
        self.robot = gives(signed_in, self.entry, "robot")
        self.ada = gives(signed_in, self.entry, "ada")
        self.stranger = gives(signed_in, gives(entry), "robot")
        self.storage = (Storage(0), Storage(100))
        self.gates = tuple(
            gives(Gate, (self.entry,), one, clock) for one in self.storage
        )


def answered(
    desk: Desk, at: int, call: Callable[[], object], actor: Actor, flow: UUID
) -> tuple[object, ...]:
    """Make the call, and give its answer as plain things."""
    gate, other = desk.gates[at], desk.gates[1 - at]
    answer = gives(call)
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return ("refused", read(read(one, "reason"), "name"))
    made = read(answer, "value")
    held = read(made, "delegation")
    stored = [
        key
        for key, given in desk.storage[at].given.items()
        if given is not None and given[0] is held
    ]
    carried = read(made, "actor")
    return (
        "context",
        carried is actor,
        read(made, "correlation_id") == flow,
        held is None,
        tuple(stored),
        gives(gate.made, made),
        gives(other.made, made),
    )


type Case = tuple[Callable[[], object], object]


def cases(desk: Desk, at: int) -> dict[str, Case]:
    gate = desk.gates[at]
    made: dict[str, Case] = {}
    for name in STORED:
        flow = UUID(int=900 + at * 50 + STORED[name][0])
        call = partial(gate.delegated, desk.robot, flow, number(name))
        if name == "storage fails":
            words = "EntryError: delegations: gave no answer"
            made[name] = (
                partial(said, gate.delegated, desk.robot, flow, number(name)),
                words,
            )
            continue
        expected: object = ("context", True, True, False, (number(name),), True, False)
        if name in REFUSED:
            expected = ("refused", REFUSED[name])
        made[name] = (partial(answered, desk, at, call, desk.robot, flow), expected)
    for name, actor in (("own of ada", desk.ada), ("own of robot", desk.robot)):
        flow = UUID(int=990 + at + len(made))
        call = partial(gate.own, actor, flow)
        expected = ("context", True, True, True, (), True, False)
        made[name] = (partial(answered, desk, at, call, actor, flow), expected)
    foreign = "DefinitionError: actor: must be made by an entry of this gate"
    made["foreign own"] = (partial(said, gate.own, desk.stranger, BOB), foreign)
    made["foreign delegated"] = (
        partial(said, gate.delegated, desk.stranger, BOB, number("one tenant")),
        foreign,
    )
    return made


RIGHT: Final = ("one tenant", "another tenant", "own of ada", "own of robot")
GOOD: Final = ("one tenant", "own of ada")


#: Two right calls, and the gate of the second: 0 the first one's, 1 the other. A
#: pair that differs from one of these only in which of two tenants comes first, or
#: in which of the two gates, is left out.
FINE: Final = (
    ("one tenant", "another tenant", 0),
    ("one tenant", "another tenant", 1),
    ("one tenant", "one tenant", 0),
    ("one tenant", "own of ada", 1),
    ("own of ada", "one tenant", 0),
    ("own of robot", "own of ada", 0),
)


@pytest.mark.parametrize(("first", "second", "side"), FINE)
def test_a_right_call_between_any_two_instructions(
    first: str, second: str, side: int
) -> None:
    desk = Desk(lambda: NOW)
    one, two = cases(desk, 0), cases(desk, side)
    assert every(one[first], two[second]) > 50


@pytest.mark.parametrize("good", GOOD)
def test_a_right_call_between_any_two_lines_of_each_wrong_one(good: str) -> None:
    """Right ones are met above between any two instructions; here the wrong ones.

    "another tenant" is "one tenant" with other values, and "own of robot" is the
    program's own context, which "own of ada" is for a person: one of each.
    """
    desk = Desk(lambda: NOW)
    one, two = cases(desk, 0), cases(desk, 1)
    wrong = [name for name in one if name not in RIGHT]
    count = 0
    for name, beside in product(wrong, (one, two)):
        for first, second in ((one[good], beside[name]), (beside[name], one[good])):
            assert every(first, second, fine=False) > 0, name
            count += 1
    assert count == (len(one) - len(RIGHT)) * 4


def test_each_call_keeps_its_own_moment() -> None:
    """Two calls at two moments, of which only the earlier one still holds."""
    moments: list[datetime] = []
    desk = Desk(lambda: NOW)
    storage = desk.storage[0]
    gate = gives(Gate, (desk.entry,), storage, moments.pop)

    def outcome(call: Callable[[], object]) -> str:
        answer = gives(call)
        return "refused" if gives(type, answer) is Rejected else "context"

    # The delegation ends with the evidence; one call reads that moment itself.
    calls = (
        partial(gate.delegated, desk.robot, BOB, number("one tenant")),
        partial(gate.own, desk.robot, BOB),
    )
    for one, two in product(calls, repeat=2):
        first, second = partial(outcome, one), partial(outcome, two)
        at = 0
        while True:
            moments[:] = [LATER, LATER - timedelta(microseconds=1)]
            answer, ran = between(first, second, at)
            if not ran:
                break
            got = sorted([str(answer), str(ran[0])])
            assert got == ["context", "refused"], at
            at += 1
            assert at < LIMIT
        assert at > 50
