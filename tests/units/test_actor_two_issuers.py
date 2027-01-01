"""K11a: one outside ID and one evidence ID at two issuers, and refused programs too.

What is kept by an ID alone shows only when two entries say that ID of different people
or states; what is kept for programs only, when a refused program stands beside a right
one. The host builds all that it says anew, so that a call is also met while its
identity and subject are being built. Taken over from the access reviewer.
"""

from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
from itertools import product
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read
from interleaved import every
from lets_in_access import AFTER, NOW, SINCE, whole_claims, whole_identity

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Rejected
from dotmac_core.record import record_from

#: What can be wrong with somebody, and what is then answered.
WRONG: Final = {
    "past": "EXPIRED",
    "stranger": "UNKNOWN",
    "gone": "WITHDRAWN",
    "early": "TOO_OLD",
    "over": "ENDED",
    "off": "INACTIVE",
    "changed": "OTHER_KIND",
}
STATES: Final = ("right", *WRONG)
OTHER: Final = {ActorKind.USER: ActorKind.SERVICE, ActorKind.SERVICE: ActorKind.USER}


class World(Verifier["World"], Directory):
    """One somebody, who is also the evidence; ``state`` says what is wrong.

    Their outside ID and evidence ID are ``ids``. A host asked about an ID finds it
    in ``beside``, or takes it to be its own somebody's.
    """

    def __init__(
        self, issuer: str, number: int, kind: ActorKind, state: str, ids: str = "same"
    ) -> None:
        self.name = issuer
        self.number = number
        self.kind = kind
        self.state = state
        self.ids = ids
        self.beside: dict[str, World] = {}

    @property
    @override
    def issuer(self) -> str:
        return self.name

    @override
    def verify(self, evidence: "World", now: datetime) -> Any:
        ends = timedelta(minutes=0 if evidence.state == "past" else 60)
        return record_from(
            Verified,
            whole_claims(
                issuer=self.name,
                outside_id=evidence.ids,
                kind=evidence.kind,
                evidence_id=evidence.ids,
                proved_since=AFTER if evidence.state == "early" else SINCE,
                valid_until=NOW + ends,
            ),
        )

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        one = self.beside.get(outside_id, self)
        if one.state == "stranger":
            return ()
        who = UUID(int=one.number)
        moment = AFTER if one.state == "early" else SINCE - timedelta(days=1)
        identity = Identity(
            **whole_identity(
                id=UUID(int=200 + one.number),
                issuer=issuer,
                outside_id=outside_id,
                subject_id=who,
                needs_proof_after=moment,
                withdrawn=one.state == "gone",
            )
        )
        kind = OTHER[one.kind] if one.state == "changed" else one.kind
        known = Subject(id=who, kind=kind, active=one.state != "off")
        return ((identity, known),)

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return self.beside.get(evidence_id, self).state == "over"


def signed(desk: Entry[World], world: World) -> tuple[object, ...]:
    """Sign in, and give the answer as plain things."""
    answer = gives(desk.actor, world)
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return (read(read(one, "reason"), "name"),)
    actor = read(answer, "value")
    return (
        read(read(actor, "subject_id"), "int"),
        read(read(actor, "identity_id"), "int"),
        read(actor, "kind"),
        gives(desk.made, actor),
    )


type Case = tuple[Callable[[], object], object]


def case(desk: Entry[World], world: World) -> Case:
    expected: tuple[object, ...] = (world.number, 200 + world.number, world.kind, True)
    if world.state in WRONG:
        expected = (WRONG[world.state],)
    return partial(signed, desk, world), expected


@pytest.mark.parametrize(("kind", "state"), tuple(product(ActorKind, STATES)))
def test_the_same_ids_at_two_issuers(kind: ActorKind, state: str) -> None:
    one = World("badges", 1, kind, "right")
    two = World("cards", 2, kind, state)
    good = case(gives(Entry, one, one, lambda: NOW), one)
    other = case(gives(Entry, two, two, lambda: NOW), two)
    assert every(other, good) > 20
    assert every(good, other) > 20


@pytest.mark.parametrize(("kind", "state"), tuple(product(ActorKind, STATES)))
def test_two_of_a_kind_at_one_entry(kind: ActorKind, state: str) -> None:
    one = World("badges", 1, kind, "right", "one")
    two = World("badges", 2, kind, state, "two")
    host = World("badges", 0, kind, "right")
    host.beside = {"one": one, "two": two}
    desk = gives(Entry, host, host, lambda: NOW)
    assert every(case(desk, two), case(desk, one)) > 20
