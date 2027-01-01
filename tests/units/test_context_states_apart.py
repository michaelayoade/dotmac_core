"""K11b: one delegation ID in two states at two gates, and each refused asker.

A right call is halfway at once, at every instruction, with: the same delegation ID that
the other gate's storage has withdrawn, ended, and so on; a person who asks with a
delegation; the same program with evidence that has ended. Storage builds what it says
anew, so that a call is also met while it is being built. Taken over from the
access reviewer.
"""

from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read
from interleaved import every
from lets_in_access import LATER, NOW, SINCE, whole_claims, whole_identity
from test_context_texts import line_parts, stored_parts

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.context import Delegation, Delegations, Gate, Line
from dotmac_core.fields import Rejected
from dotmac_core.record import record_from

ROBOT: Final = UUID(int=71)
ADA: Final = UUID(int=72)
EVE: Final = UUID(int=73)
ASKED: Final = UUID(int=700)
#: Who asks: ID, kind, and the minutes until the evidence ends.
WHO: Final = {
    "robot": (ROBOT, ActorKind.SERVICE, 60),
    "robot, ended": (ROBOT, ActorKind.SERVICE, -5),
    "ada": (ADA, ActorKind.USER, 60),
    "ada, ended": (ADA, ActorKind.USER, -5),
}
#: The states of the one delegation ID, and what a program is then answered.
STATES: Final = {
    "right": None,
    "withdrawn": "WITHDRAWN",
    "ended": "EXPIRED",
    "another service": "OTHER_SERVICE",
    "giver inactive": "GIVER",
    "giver a program": "GIVER",
    "unknown": "UNKNOWN",
}
#: What a state changes in the stored delegation.
CHANGED: Final[dict[str, dict[str, object]]] = {
    "withdrawn": {"withdrawn": True},
    "ended": {"valid_until": NOW},
    "another service": {"service_id": UUID(int=99)},
}


class People(Verifier[str], Directory):
    """Each evidence names somebody who is rightly known."""

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        _, kind, minutes = WHO[evidence]
        return record_from(
            Verified,
            whole_claims(
                outside_id=evidence,
                kind=kind,
                evidence_id=evidence,
                valid_from=SINCE,
                valid_until=NOW + timedelta(minutes=minutes),
            ),
        )

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        who, kind, _ = WHO[outside_id]
        identity = Identity(**whole_identity(outside_id=outside_id, subject_id=who))
        return ((identity, Subject(id=who, kind=kind, active=True)),)

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False


class Stored(Delegations):
    """One delegation under every ID, of one tenant and in one state."""

    def __init__(self, tenant: int, state: str) -> None:
        self.tenant = tenant
        self.state = state

    @override
    def find(self, delegation_id: UUID) -> Any:
        if self.state == "unknown":
            return None
        made = Delegation(
            **stored_parts(
                **{
                    "id": delegation_id,
                    "giver_id": EVE,
                    "service_id": ROBOT,
                    "tenant_id": UUID(int=self.tenant),
                    "lines": (Line(**line_parts()),),
                    "valid_until": LATER,
                    **CHANGED.get(self.state, {}),
                }
            )
        )
        program = self.state == "giver a program"
        kind = ActorKind.SERVICE if program else ActorKind.USER
        active = self.state != "giver inactive"
        return made, Subject(id=EVE, kind=kind, active=active)


def asked(
    gate: Gate, call: Callable[[], object], actor: object, flow: int
) -> tuple[object, ...]:
    """Make the call, and give its answer as plain things."""
    answer = gives(call)
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return (read(read(one, "reason"), "name"),)
    made = read(answer, "value")
    held = read(made, "delegation")
    return (
        read(made, "actor") is actor,
        read(read(made, "correlation_id"), "int") == flow,
        None if held is None else read(read(held, "tenant_id"), "int"),
        gives(gate.made, made),
    )


type Case = tuple[Callable[[], object], object]


def early() -> datetime:
    """Sign in at a moment when no evidence has ended yet."""
    return NOW - timedelta(minutes=30)


class Desk:
    """Two gates of one entry, with the two states of the one delegation ID."""

    def __init__(self, first: str, second: str) -> None:
        people = People()
        entry = gives(Entry, people, people, early)
        self.who = {name: read(gives(entry.actor, name), "value") for name in WHO}
        self.states = first, second
        self.gates = tuple(
            gives(Gate, (entry,), Stored(800 + at, state), lambda: NOW)
            for at, state in enumerate(self.states)
        )

    def with_delegation(self, at: int, who: str, flow: int) -> Case:
        gate, actor = self.gates[at], self.who[who]
        refused = STATES[self.states[at]]
        if "ended" in who:
            refused = "EXPIRED"
        elif who == "ada" and self.states[at] != "unknown":
            refused = "OTHER_SERVICE"
        expected: tuple[object, ...] = (True, True, 800 + at, True)
        if refused is not None:
            expected = (refused,)
        call = partial(gate.delegated, actor, UUID(int=flow), ASKED)  # type: ignore[arg-type]
        return partial(asked, gate, call, actor, flow), expected

    def by_itself(self, at: int, who: str, flow: int) -> Case:
        gate, actor = self.gates[at], self.who[who]
        expected: tuple[object, ...] = (True, True, None, True)
        if "ended" in who:
            expected = ("EXPIRED",)
        call = partial(gate.own, actor, UUID(int=flow))  # type: ignore[arg-type]
        return partial(asked, gate, call, actor, flow), expected


@pytest.mark.parametrize("state", list(STATES))
def test_one_delegation_id_in_two_states(state: str) -> None:
    desk = Desk("right", state)
    good = desk.with_delegation(0, "robot", 1)
    other = desk.with_delegation(1, "robot", 2)
    assert every(other, good) > 20
    assert every(good, other) > 20


@pytest.mark.parametrize("who", ["ada", "ada, ended", "robot, ended"])
def test_each_asker_who_is_refused_beside_a_right_one(who: str) -> None:
    desk = Desk("right", "right")
    for at in (0, 1):
        for good in (
            desk.with_delegation(at, "robot", 1),
            desk.by_itself(at, "robot", 2),
            desk.by_itself(at, "ada", 3),
        ):
            assert every(desk.with_delegation(0, who, 4), good) > 20
            assert every(desk.by_itself(0, who, 5), good) > 10
