from datetime import UTC, datetime
from typing import override
from uuid import UUID

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    EvidenceFault,
    Forged,
    Known,
    NotSignedIn,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected


class Badge: ...


class BadgeVerifier(Verifier[Badge]):
    @property
    @override
    def issuer(self) -> str:
        return "badges.example"

    @override
    def verify(
        self, evidence: Badge, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return Rejected((Forged(),))


class Records(Directory):
    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        return ()


def clock() -> datetime:
    return datetime.now(UTC)


def text() -> str:
    return "now"


def enter[E](way: Entry[E], evidence: E) -> Accepted[Actor] | Rejected[NotSignedIn]:
    return way.actor(evidence)


def use(actor: Actor) -> None: ...


desk = Entry(BadgeVerifier(), Records(), clock)
desk.actor("x")  # expect-mypy: arg-type expect-pyright: reportArgumentType
Entry(BadgeVerifier(), Records(), clock).actor("x")  # expect-mypy: arg-type expect-pyright: reportArgumentType
desk.actor(object())  # expect-mypy: arg-type expect-pyright: reportArgumentType
enter(desk, "x")  # expect-mypy: misc expect-pyright: reportArgumentType
enter(Entry(BadgeVerifier(), Records(), clock), "x")  # expect-mypy: misc expect-pyright: reportArgumentType
enter(desk, object())  # expect-mypy: misc expect-pyright: reportArgumentType
any_entry: Entry[object] = desk  # expect-mypy: assignment expect-pyright: reportAssignmentType
either: Entry[Badge | str] = desk  # expect-mypy: assignment expect-pyright: reportAssignmentType
any_verifier: Verifier[object] = BadgeVerifier()  # expect-mypy: assignment expect-pyright: reportAssignmentType
made_wide: Entry[object] = Entry(BadgeVerifier(), Records(), clock)  # expect-mypy: arg-type expect-pyright: reportAssignmentType
Entry[str](BadgeVerifier(), Records(), clock)  # expect-mypy: arg-type expect-pyright: reportArgumentType
desk.actor(Badge(), clock())  # expect-mypy: call-arg expect-pyright: reportCallIssue
Entry(BadgeVerifier(), Records())  # expect-mypy: call-arg expect-pyright: reportCallIssue
Entry(BadgeVerifier(), Records(), clock())  # expect-mypy: arg-type expect-pyright: reportArgumentType
Entry(BadgeVerifier(), Records(), text)  # expect-mypy: arg-type expect-pyright: reportArgumentType
desk.actor(Badge()).value  # expect-mypy: union-attr expect-pyright: reportAttributeAccessIssue expect-pyright: reportUnknownMemberType
use(UUID(int=1))  # expect-mypy: arg-type expect-pyright: reportArgumentType
subject = Subject(id=UUID(int=1), kind=ActorKind.USER, active=True)
use(subject)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Actor()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Actor("x")  # expect-mypy: arg-type expect-pyright: reportArgumentType
Actor(subject_id=UUID(int=1))  # expect-mypy: call-arg expect-pyright: reportCallIssue
Subject(id=UUID(int=1), kind="user", active=True)  # expect-mypy: arg-type expect-pyright: reportArgumentType
answer = desk.actor(Badge())
if isinstance(answer, Accepted):
    answer.value.kind = ActorKind.SERVICE  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
