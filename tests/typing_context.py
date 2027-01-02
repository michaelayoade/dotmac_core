"""Gates and contexts, as both type checkers see them."""

from copy import copy, deepcopy
from datetime import UTC, datetime
from typing import assert_type, override
from uuid import UUID

from dotmac_core.actor import (
    Actor,
    Clock,
    Directory,
    Entry,
    EvidenceFault,
    Forged,
    Known,
    NotSignedIn,
    Reason,
    Verified,
    Verifier,
)
from dotmac_core.context import (
    Context,
    Delegation,
    DelegationReason,
    Delegations,
    Gate,
    Given,
    Line,
    NotDelegated,
    Reach,
)
from dotmac_core.fields import Accepted, Rejected


class Badge:
    """What one entry takes as evidence."""


class Key:
    """What another entry takes."""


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


class KeyVerifier(Verifier[Key]):
    """Stands for another verifier of the same host."""

    @property
    @override
    def issuer(self) -> str:
        return "keys.example"

    @override
    def verify(
        self, evidence: Key, now: datetime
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


class Stored(Delegations):
    """Stands for the storage of a host."""

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        return None


def clock() -> datetime:
    return datetime.now(UTC)


def close(context: Context, order: UUID) -> Context:
    """Stand for an operation: it takes the context and hands the same one on."""
    del order
    return context


time: Clock = clock
desk = Entry(BadgeVerifier(), Records(), clock)
machines = Entry(KeyVerifier(), Records(), clock)
entries = (desk, machines)
gate = Gate((desk, machines), Stored(), clock)
Gate(entries, Stored(), clock)
Gate((desk,), Stored(), clock)


def use(actor: Actor, correlation_id: UUID, delegation_id: UUID) -> None:
    """Stand for the way in."""
    own = gate.own(actor, correlation_id)
    assert_type(own, Accepted[Context] | Rejected[NotSignedIn])
    given = gate.delegated(actor, correlation_id, delegation_id)
    assert_type(
        given,
        Accepted[Context] | Rejected[NotSignedIn] | Rejected[NotDelegated],
    )
    if isinstance(own, Accepted):
        context = own.value
        assert_type(context, Context)
        assert_type(context.actor, Actor)
        assert_type(context.correlation_id, UUID)
        assert_type(context.delegation, Delegation | None)
        assert_type(context.origin, object)
        assert_type(close(context, delegation_id), Context)
        assert_type(copy(context), Context)
        assert_type(deepcopy(context), Context)
        assert_type(gate.made(context), bool)
    else:
        assert_type(own.errors[0].reason, Reason)
    if isinstance(given, Rejected):
        fault = given.errors[0]
        if isinstance(fault, NotDelegated):
            assert_type(fault.reason, DelegationReason)


line = Line(
    doctype="sample.node", action="change", reach=Reach.ALL, fields=frozenset({"name"})
)
assert_type(line.fields, frozenset[str])
delegation = Delegation(
    id=UUID(int=1),
    giver_id=UUID(int=2),
    service_id=UUID(int=3),
    tenant_id=UUID(int=4),
    lines=(line,),
    valid_until=datetime.now(UTC),
    withdrawn=False,
)
assert_type(delegation.lines, tuple[Line, ...])
pair: Given | None = None
assert_type(deepcopy(gate), Gate)
