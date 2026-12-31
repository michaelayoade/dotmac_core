"""The part of ``lets_in`` for actors, contexts and tenants (DEC-026).

It needs ``actor``, ``context`` and ``place``. The paper lines are those of
``work/k12a``. Every call gives things made anew; the subjects, tenants and the
moment are the same each time. The parts of a host here only carry what a test
says: they are no example of an honest one.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from types import MappingProxyType
from typing import Final, override
from uuid import UUID

from lets_in import doctypes, node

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
from dotmac_core.snapshot import Ref, Snapshot

# isort: split
# Sorted apart: a tree without ``place`` would take it for another package.
from dotmac_core.place import (
    Found,
    Installation,
    InTenant,
    Membership,
    Memberships,
    Place,
    Tenant,
)

NOW: Final = datetime(2026, 1, 1, tzinfo=UTC)
LATER: Final = NOW + timedelta(hours=1)
ADA: Final = UUID(int=11)  # a person
BOB: Final = UUID(int=12)  # a person, who gives a delegation
ROBOT: Final = UUID(int=13)  # a service
A: Final = UUID(int=101)  # two tenants
B: Final = UUID(int=102)
SHARED_ID: Final = UUID(int=7)  # one record ID, in both (K12a line 188)

#: Who signs in, by the name the issuer gives him (K11a line 19: both kinds).
PEOPLE: Final[Mapping[str, tuple[UUID, ActorKind]]] = MappingProxyType(
    {"ada": (ADA, ActorKind.USER), "robot": (ROBOT, ActorKind.SERVICE)}
)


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
        verified = Verified(
            issuer="badges",
            outside_id=evidence,
            kind=PEOPLE[evidence][1],
            evidence_id="session",
            valid_from=NOW,
            valid_until=LATER,
        )
        return Accepted(verified)


@dataclass(frozen=True)
class Stored(Directory):
    """One identity in use for each person, after ``withdrawn`` earlier ones."""

    withdrawn: int = 0

    @override
    def find(
        self, issuer: str, outside_id: str
    ) -> tuple[tuple[Identity, Subject], ...]:
        subject_id, kind = PEOPLE[outside_id]
        subject = Subject(id=subject_id, kind=kind, active=True)
        current = Identity(
            id=UUID(int=200),
            issuer=issuer,
            outside_id=outside_id,
            subject_id=subject_id,
            withdrawn=False,
        )
        earlier = [
            replace(current, id=UUID(int=201 + number), withdrawn=True)
            for number in range(self.withdrawn)
        ]
        return tuple((one, subject) for one in (*earlier, current))


def entry(withdrawn: int = 0) -> Entry[str]:
    """Give an entry; with ``withdrawn`` 1 to 3, beside as many (K11a lines 95-104)."""
    return Entry(Says(), Stored(withdrawn), clock)


def signed_in(desk: Entry[str], name: str) -> Actor:
    answer = desk.actor(name)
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
    line = Line(
        doctype="sample.node", action="read", reach=Reach.OWN, fields=frozenset()
    )
    return Delegation(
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
        return delegation(), Subject(id=BOB, kind=ActorKind.USER, active=True)


def contexts() -> tuple[Gate, Mapping[str, Context]]:
    """Give a person's context, and the robot's own and delegated one (K11b l. 82)."""
    desk = entry()
    gate = Gate((desk,), Delegated(), clock)
    ada, robot = signed_in(desk, "ada"), signed_in(desk, "robot")
    answers = {
        "person": gate.own(ada, UUID(int=400)),
        "service for itself": gate.own(robot, UUID(int=400)),
        "service for a person": gate.delegated(robot, UUID(int=400), delegation().id),
    }
    made = {}
    for name, answer in answers.items():
        assert isinstance(answer, Accepted), (name, answer)
        made[name] = answer.value
    return gate, MappingProxyType(made)


def places() -> Mapping[str, Place]:
    """Give every kind of place, two tenants for one member (K12a lines 82, 114-116)."""
    return MappingProxyType(
        {"A": InTenant(A), "B": InTenant(B), "the installation": Installation()}
    )


def found(tenant: UUID = A) -> Mapping[str, Found]:
    """Give how Ada may stand in a tenant, every-right too (K12a l. 92-94)."""
    open_tenant = Tenant(id=tenant, active=True)
    member = Membership(tenant_id=tenant, subject_id=ADA, active=True)
    gone = replace(member, active=False)
    every, none = frozenset({ADA}), frozenset[UUID]()
    cases = {
        "member": ((member,), none),
        "withdrawn": ((gone,), none),
        "every right": ((), every),
        "withdrawn and every right": ((gone,), every),
        "member and every right": ((member,), every),
        "no member": ((), none),
    }
    return MappingProxyType(
        {
            name: Found(tenant=open_tenant, memberships=held, every_right=right)
            for name, (held, right) in cases.items()
        }
    )


class Everywhere(Memberships):
    """Ada, Bob and the robot belong to every tenant asked for."""

    @override
    def find(self, tenant_id: UUID, subject_ids: frozenset[UUID]) -> Found:
        held = tuple(
            Membership(tenant_id=tenant_id, subject_id=one, active=True)
            for one in sorted(subject_ids)
        )
        tenant = Tenant(id=tenant_id, active=True)
        return Found(tenant=tenant, memberships=held, every_right=frozenset())


def same_record_in_two_tenants() -> tuple[Snapshot[object], Snapshot[object]]:
    """Give one reference and record, stored in A and in B (K12a lines 188-189)."""
    plain = doctypes()["plain"]
    record = node()()
    reference = Ref(plain, SHARED_ID)
    one, other = (reference.at(plain, 1, record, tenant=tenant) for tenant in (A, B))
    return one, other
