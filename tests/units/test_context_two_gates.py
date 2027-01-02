"""K11b: two gates of one issuer, one call after the other.

Two entries of one issuer sign in the same evidence, so the two actors are equal in
every part and differ only in who made them. No gate takes the other's actor, whatever
it or another gate was asked before. Each sequence and way has an issuer of its own,
used nowhere else: what a program keeps by issuer would else be an earlier test's. The
sequences and their answers are the access reviewer's, written before this file
(DEC-050).
"""

from collections.abc import Callable
from datetime import datetime
from functools import partial
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read
from lets_in_access import LATER, NOW, SINCE, whole_claims, whole_identity

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.context import Delegation, Delegations, Gate, Line, Reach
from dotmac_core.record import record_from

WHO: Final = UUID(int=11)
GIVER: Final = UUID(int=12)
ASKED: Final = UUID(int=900)
REFUSED: Final = ("DefinitionError", "actor: must be made by an entry of this gate")
#: For each sequence: at which gate each actor is shown, and whether it gets a context.
SEQUENCES: Final = {
    "refusal first": "Ab- Ba- Ab- Ba- Aa+ Bb+ Ab- Ba-",
    "the other way round": "Ba- Ab- Ba- Ab- Bb+ Aa+ Ba- Ab-",
    "no refusal before": "Mm+ Ba-",
    "good call first": "Aa+ Ba- Bb+ Ab-",
}
#: The way of the first step and of the later ones, and the kind that signs in.
WAYS: Final = {
    "own, a person": ("own", "own", ActorKind.USER),
    "own, a program": ("own", "own", ActorKind.SERVICE),
    "delegated": ("delegated", "delegated", ActorKind.SERVICE),
    "own, then delegated": ("own", "delegated", ActorKind.SERVICE),
}


class Host(Verifier[str], Directory, Delegations):
    """One verifier, directory, storage and clock; it notes what a gate asks."""

    def __init__(self, issuer: str, kind: ActorKind) -> None:
        self.named = issuer
        self.kind = kind
        self.asked: list[str] = []

    @property
    @override
    def issuer(self) -> str:
        return self.named

    def clock(self) -> datetime:
        self.asked.append("clock")
        return NOW

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        return record_from(
            Verified,
            whole_claims(
                issuer=self.named,
                kind=self.kind,
                valid_from=SINCE,
                valid_until=LATER,
            ),
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, *asked: object) -> Any:
        # The directory is asked two things, the storage one.
        if len(asked) == 1:
            self.asked.append("delegation")
            line = Line(
                doctype="a.b", action="edit", reach=Reach.ALL, fields=frozenset({"x"})
            )
            made = Delegation(
                id=ASKED,
                giver_id=GIVER,
                service_id=WHO,
                tenant_id=UUID(int=70),
                lines=(line,),
                valid_until=LATER,
                withdrawn=False,
            )
            return made, Subject(id=GIVER, kind=ActorKind.USER, active=True)
        issuer, outside_id = asked
        identity = Identity(
            **whole_identity(issuer=issuer, outside_id=outside_id, subject_id=WHO)
        )
        return ((identity, Subject(id=WHO, kind=self.kind, active=True)),)


def answered(
    call: Callable[[], object], actor: object, flow: UUID, gates: dict[str, Gate]
) -> tuple[object, ...]:
    """Make the call, and give what came of it as plain things."""
    try:
        answer = call()
    except Exception as raised:  # noqa: BLE001  # compared as a whole
        return (type(raised).__name__, str(raised))
    context = read(answer, "value")
    held = read(context, "delegation")
    return (
        "context",
        read(context, "actor") is actor,
        read(context, "correlation_id") == flow,
        None if held is None else read(held, "id"),
        *(gives(gate.made, context) for gate in gates.values()),
    )


@pytest.mark.parametrize("way", list(WAYS))
@pytest.mark.parametrize("sequence", list(SEQUENCES))
def test_a_gate_takes_only_the_actors_of_its_own_entries(
    sequence: str, way: str
) -> None:
    first_way, later_way, kind = WAYS[way]
    host = Host(f"two gates, {sequence}, {way}", kind)
    other = Host(f"another, {sequence}, {way}", kind)
    entries = {
        "a": gives(Entry, host, host, host.clock),
        "b": gives(Entry, host, host, host.clock),
        "m": gives(Entry, other, other, host.clock),
    }
    actors = {
        name: read(gives(desk.actor, "badge"), "value")
        for name, desk in entries.items()
    }
    # In this order: the gate of ``a`` is made before the gate of ``b``.
    gates = {
        name: gives(Gate, tuple(entries[one] for one in of), host, host.clock)
        for name, of in (("A", "a"), ("B", "b"), ("M", "am"))
    }
    got: list[object] = []
    expected: list[object] = []
    for at, step in enumerate(SEQUENCES[sequence].split()):
        name, who, outcome = step
        gate, actor, flow = gates[name], actors[who], UUID(int=1000 + at)
        road = first_way if at == 0 else later_way
        if road == "own":
            call = partial(gate.own, actor, flow)  # type: ignore[arg-type]
            delegation, asked = None, ["clock"]
        else:
            call = partial(gate.delegated, actor, flow, ASKED)  # type: ignore[arg-type]
            delegation, asked = ASKED, ["clock", "delegation"]
        host.asked.clear()
        came = answered(call, actor, flow, gates)
        got.append((step, came, list(host.asked)))
        if outcome == "+":
            makers = (name == one for one in gates)
            expected.append((step, ("context", True, True, delegation, *makers), asked))
        else:
            expected.append((step, REFUSED, []))
    assert got == expected
