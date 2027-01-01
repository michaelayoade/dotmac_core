"""K11b: calls that overlap never show one call another's tenant, actor or answer."""

from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
from itertools import permutations, product
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read, said
from interleaved import LIMIT, ORDERS, every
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


#: Two right calls, and the gate of the second: 0 the first one's, 1 the other.
FINE: Final = (
    *(
        (first, second, side)
        for first, second in (
            ("one tenant", "another tenant"),
            ("another tenant", "one tenant"),
            ("one tenant", "one tenant"),
            ("one tenant", "own of ada"),
            ("own of ada", "one tenant"),
            ("own of robot", "own of ada"),
        )
        for side in (0, 1)
    ),
    # One actor twice, at two gates; and the program's own beside its delegated.
    ("own of ada", "own of ada", 1),
    ("own of robot", "one tenant", 0),
)
#: The right calls met between any two instructions of each wrong one.
INSIDE: Final = ("one tenant", "own of ada")


@pytest.mark.parametrize(("first", "second", "side"), FINE)
def test_a_right_call_between_any_two_instructions(
    first: str, second: str, side: int
) -> None:
    desk = Desk(lambda: NOW)
    one, two = cases(desk, 0), cases(desk, side)
    assert every(one[first], two[second]) > 50


@pytest.mark.parametrize("inside", INSIDE)
def test_a_right_call_between_any_two_instructions_of_each_wrong_one(
    inside: str,
) -> None:
    """What only a check reads from a shared place, stored and read in one line."""
    one = cases(Desk(lambda: NOW), 0)
    wrong = [name for name in one if name not in RIGHT]
    for name in wrong:
        assert every(one[name], one[inside]) > 2, name
    assert len(wrong) == len(one) - len(RIGHT)


def met_between_instructions(
    first: str, second: str, side: int, *, turned: bool
) -> bool:
    """Say whether these two places of the lines are met above already.

    ``turned``: the call at gate ``side`` is the one that the other comes between.
    """
    if not turned:
        return (first, second, side) in FINE
    if side:
        return False
    wrong_first = first not in RIGHT and second in INSIDE
    return wrong_first or (first, second, side) in FINE


@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize("good", RIGHT)
def test_a_right_call_between_any_two_lines_of_each_other_one(
    good: str, side: int
) -> None:
    """Each call beside each right one, and the other way round.

    A place between two lines is one between two instructions, so what is met above
    is left out.
    """
    desk = Desk(lambda: NOW)
    one, beside = cases(desk, 0), cases(desk, side)
    for name in one:
        if not met_between_instructions(good, name, side, turned=False):
            assert every(one[good], beside[name], fine=False) > 0, name
        if not met_between_instructions(name, good, side, turned=True):
            assert every(beside[name], one[good], fine=False) > 0, name


def test_a_wrong_call_between_any_two_lines_of_another() -> None:
    """Two that are refused: neither is given the answer of the other."""
    desk = Desk(lambda: NOW)
    one = cases(desk, 0)
    wrong = [name for name in one if name not in RIGHT]
    for first, second in permutations(wrong, 2):
        assert every(one[first], one[second], fine=False) > 0, (first, second)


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
            for meet in ORDERS:
                moments[:] = [LATER, LATER - timedelta(microseconds=1)]
                answer, ran = meet(first, second, at)
                if not ran:
                    break
                got = sorted([str(answer), str(ran[0])])
                assert got == ["context", "refused"], (at, meet.__name__)
            if not ran:
                break
            at += 1
            assert at < LIMIT
        assert at > 50
