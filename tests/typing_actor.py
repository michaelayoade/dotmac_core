"""Entries and actors, as both type checkers see them."""

from copy import copy, deepcopy
from datetime import UTC, datetime
from typing import assert_type, override
from uuid import UUID

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Clock,
    Directory,
    Entry,
    EvidenceFault,
    Forged,
    Identity,
    Known,
    NotSignedIn,
    Reason,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected


class Badge:
    """What this host takes as evidence."""


class SpecialBadge(Badge):
    """A badge with something more."""


class BadgeVerifier(Verifier[Badge]):
    """Stands for the verifier of a host."""

    @property
    @override
    def issuer(self) -> str:
        return "badges.example"

    @override
    def verify(
        self, evidence: Badge, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return Rejected((Forged(),))


class AnyVerifier(Verifier[object]):
    """Takes anything, so it may stand for badges."""

    @property
    @override
    def issuer(self) -> str:
        return "any.example"

    @override
    def verify(
        self, evidence: object, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return Rejected((Forged(),))


class Records(Directory):
    """Stands for the storage of a host."""

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        return ()


def clock() -> datetime:
    return datetime.now(UTC)


def enter[E](way: Entry[E], evidence: E) -> Accepted[Actor] | Rejected[NotSignedIn]:
    """Stand for what enters in a generic way."""
    return way.actor(evidence)


time: Clock = clock
desk = Entry(BadgeVerifier(), Records(), clock)
assert_type(desk, Entry[Badge])
assert_type(desk.issuer, str)
answer = desk.actor(Badge())
assert_type(answer, Accepted[Actor] | Rejected[NotSignedIn])
assert_type(desk.actor(None), Accepted[Actor] | Rejected[NotSignedIn])
desk.actor(SpecialBadge())
enter(desk, Badge())
enter(desk, SpecialBadge())
enter(Entry(BadgeVerifier(), Records(), clock), Badge())
assert_type(desk.made(answer), bool)

special: Entry[SpecialBadge] = desk
narrow: Entry[Badge] = Entry(AnyVerifier(), Records(), clock)
wide: Verifier[Badge] = AnyVerifier()

if isinstance(answer, Accepted):
    actor = answer.value
    assert_type(actor, Actor)
    assert_type(actor.subject_id, UUID)
    assert_type(actor.kind, ActorKind)
    assert_type(actor.identity_id, UUID)
    assert_type(actor.evidence_id, str)
    assert_type(actor.valid_until, datetime)
    assert_type(actor.origin, object)
    assert_type(copy(actor), Actor)
    assert_type(deepcopy(actor), Actor)
    desk.made(actor)
else:
    assert_type(answer.errors[0].reason, Reason)

subject = Subject(id=UUID(int=1), kind=ActorKind.USER, active=True)
identity = Identity(
    id=UUID(int=2),
    issuer="badges.example",
    outside_id="ada",
    subject_id=subject.id,
    needs_proof_after=None,
    withdrawn=False,
)
assert_type(identity.needs_proof_after, datetime | None)
pair: Known = (identity, subject)
assert_type(deepcopy(desk), Entry[Badge])
assert_type(Records().ended("badges.example", "n-1"), bool)
