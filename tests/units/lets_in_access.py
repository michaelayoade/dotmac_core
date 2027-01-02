"""The part of ``lets_in`` for actors and contexts (DEC-026).

It needs ``actor`` and ``context``. What needs tenants and ``place`` is in
``lets_in_place.py``. The paper lines are those of ``work/k12a``. Every call gives
things made anew; the subjects, tenants and the moment are the same each time. The
parts of a host here only carry what a test says: they are no example of an honest
one.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from types import MappingProxyType
from typing import Any, Final, override
from uuid import UUID

from fixed import gives

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    EvidenceFault,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.context import (
    Context,
    Delegation,
    Delegations,
    Gate,
    Given,
    Line,
    Reach,
)
from dotmac_core.fields import Accepted, Rejected

NOW: Final = datetime(2026, 1, 1, tzinfo=UTC)
LATER: Final = NOW + timedelta(hours=1)
ADA: Final = UUID(int=11)  # a person
BOB: Final = UUID(int=12)  # a person, who gives a delegation
ROBOT: Final = UUID(int=13)  # a service
A: Final = UUID(int=101)  # two tenants
B: Final = UUID(int=102)

#: Who signs in, by the name the issuer gives him (K11a line 19: both kinds).
PEOPLE: Final[Mapping[str, tuple[UUID, ActorKind]]] = MappingProxyType(
    {"ada": (ADA, ActorKind.USER), "robot": (ROBOT, ActorKind.SERVICE)}
)


#: One line of text as an issuer or outside ID, and each like another one. Not empty
#: and not blank; at most 512 characters (K11a lines 22-23). Compared exactly
#: (K11a line 106).
_LONG: Final = "a" * 510
TEXTS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "one character": "a",
        "begins with it": "ab",
        "ends with it": "ba",
        "capitals": "A",
        "a blank after": "a ",
        "a blank before": " a",
        "composed": "\u00e1",
        "decomposed": "a\u0301",
        "512, differs at the start": f"b{_LONG}a",
        "512, differs at the end": f"a{_LONG}b",
        "512": f"a{_LONG}a",
    }
)

#: Every moment in UTC is a moment (K11a lines 26-27): the first and the last too,
#: and two that differ by the least there is.
MOMENTS: Final[Mapping[str, datetime]] = MappingProxyType(
    {
        "first": datetime.min.replace(tzinfo=UTC),
        "now": NOW,
        "the next": NOW + timedelta(microseconds=1),
        "later": LATER,
        "last": datetime.max.replace(tzinfo=UTC),
    }
)


#: The parts that ``Verified`` and ``Identity`` need beyond those of K11a's first
#: paper. A part that is newly needed is given here, once, for every test.
#: When the holder of evidence proved who he is, long before every clock of a test
#: but those at the first moments; and a moment before it, for an identity that
#: replaces a withdrawn one.
SINCE: Final = datetime(2000, 1, 1, tzinfo=UTC)
AFTER: Final = datetime(1999, 1, 1, tzinfo=UTC)
ADDED_CLAIMS: Final[Mapping[str, object]] = MappingProxyType({"proved_since": SINCE})
ADDED_IDENTITY: Final[Mapping[str, object]] = MappingProxyType(
    {"needs_proof_after": None}
)


def whole_claims(**other: object) -> dict[str, object]:
    """Give what a verifier found, whole; a test says which part is another."""
    parts: dict[str, object] = {
        "issuer": "badges",
        "outside_id": "ada",
        "kind": ActorKind.USER,
        "evidence_id": "session",
        "valid_from": NOW,
        "valid_until": LATER,
    }
    return {**parts, **ADDED_CLAIMS, **other}


def whole_identity(**other: object) -> dict[str, Any]:
    """Give the parts of a stored identity, whole, as ``whole_claims`` does."""
    parts: dict[str, object] = {
        "id": UUID(int=200),
        "issuer": "badges",
        "outside_id": "ada",
        "subject_id": ADA,
        "withdrawn": False,
    }
    return {**parts, **ADDED_IDENTITY, **other}


def clock() -> datetime:
    return NOW


class Says(Verifier[str]):
    """Takes the evidence "ada" or "robot" as true."""

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        verified = gives(
            Verified,
            **whole_claims(
                issuer="badges",
                outside_id=evidence,
                kind=PEOPLE[evidence][1],
                evidence_id="session",
                valid_from=NOW,
                valid_until=LATER,
            ),
        )
        return gives(Accepted, verified)


@dataclass(frozen=True)
class Stored(Directory):
    """One identity in use for each person, after ``withdrawn`` earlier ones."""

    withdrawn: int = 0

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(
        self, issuer: str, outside_id: str
    ) -> tuple[tuple[Identity, Subject], ...]:
        subject_id, kind = PEOPLE[outside_id]
        subject = gives(Subject, id=subject_id, kind=kind, active=True)
        current = gives(
            Identity,
            **whole_identity(
                id=UUID(int=200),
                issuer=issuer,
                outside_id=outside_id,
                subject_id=subject_id,
                # Who comes back proves anew: the live one then states a moment.
                needs_proof_after=AFTER if self.withdrawn else None,
                withdrawn=False,
            ),
        )
        earlier = [
            gives(replace, current, id=UUID(int=201 + number), withdrawn=True)
            for number in range(self.withdrawn)
        ]
        return tuple((one, subject) for one in (*earlier, current))


def entry(withdrawn: int = 0) -> Entry[str]:
    """Give an entry; with ``withdrawn`` 1 to 3, beside as many (K11a lines 95-104)."""
    return gives(Entry, Says(), Stored(withdrawn), clock)


def signed_in(desk: Entry[str], name: str) -> Actor:
    answer = gives(desk.actor, name)
    assert isinstance(answer, Accepted), answer
    return answer.value


def actors() -> Mapping[str, tuple[Actor, Actor]]:
    """Give two equal actors of each kind, from separate entries (K11a lines 249, 170).

    Each entry says ``made`` to its own only.
    """
    return MappingProxyType(
        {name: (signed_in(entry(), name), signed_in(entry(), name)) for name in PEOPLE}
    )


def delegation(tenant: UUID = A) -> Delegation:
    """Give what Bob lets the robot do in one tenant (K11b lines 82-87)."""
    line = gives(
        Line, doctype="sample.node", action="read", reach=Reach.OWN, fields=frozenset()
    )
    return gives(
        Delegation,
        id=UUID(int=300),
        giver_id=BOB,
        service_id=ROBOT,
        tenant_id=tenant,
        lines=(line,),
        valid_until=LATER,
        withdrawn=False,
    )


class Delegated(Delegations):
    """Knows the one delegation."""

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        return delegation(), gives(Subject, id=BOB, kind=ActorKind.USER, active=True)


def contexts() -> tuple[Gate, Mapping[str, Context]]:
    """Give a person's context, and the robot's own and delegated one (K11b l. 82)."""
    desk = entry()
    gate = gives(Gate, (desk,), Delegated(), clock)
    ada, robot = signed_in(desk, "ada"), signed_in(desk, "robot")
    answers = {
        "person": gives(gate.own, ada, UUID(int=400)),
        "service for itself": gives(gate.own, robot, UUID(int=400)),
        "service for a person": gives(
            gate.delegated, robot, UUID(int=400), delegation().id
        ),
    }
    made = {}
    for name, answer in answers.items():
        assert isinstance(answer, Accepted), (name, answer)
        made[name] = answer.value
    return gate, MappingProxyType(made)
