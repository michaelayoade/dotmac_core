"""K11a: no check depends on how many identities there are, or where one stands.

A directory gives every identity that a pair ever had. A check that looks only
at the first ones, at the last, or that gives way in a long history, lets the
wrong one in: so every reason is asked at many numbers and places.
"""

from datetime import timedelta
from itertools import product
from typing import Any, Final, override
from uuid import UUID

from fixed import gives, read, said
from lets_in_access import NOW, whole_claims, whole_identity
from promise_parts import TICK

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

ADA: Final = UUID(int=11)
BEN: Final = UUID(int=12)
MOMENT: Final = NOW - timedelta(hours=3)
#: How many withdrawn identities stand beside the one that is judged.
SIZES: Final = (*range(12), 33, 39, 40)
NOT_PAIRS: Final = (
    "DefinitionError: directory: must answer with pairs of an Identity and a Subject"
)
NOT_A_BOOL: Final = "DefinitionError: directory: must answer ended with a bool"
NO_ANSWER: Final = "EntryError: directory: gave no answer"


class World(Verifier[str], Directory):
    """A verifier and a directory that say what the test has set."""

    def __init__(self, kind: ActorKind) -> None:
        self.claims: dict[str, object] = {
            **whole_claims(),
            "proved_since": NOW,
            "kind": kind,
        }
        self.pairs: tuple[object, ...] = ()
        self.over: object = False

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: object) -> Any:
        if evidence == "forged":
            return Rejected((ValueError(),))
        return record_from(Verified, self.claims)

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        return self.pairs

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        if isinstance(self.over, Exception):
            raise self.over
        return self.over  # type: ignore[return-value]


def pair(
    number: int,
    kind: ActorKind,
    *,
    active: bool = True,
    told: UUID = ADA,
    **other: object,
) -> tuple[object, object]:
    """One entry of an answer; ``other`` changes what the identity says."""
    stored: dict[str, object] = {
        "id": UUID(int=number),
        "subject_id": ADA,
        "needs_proof_after": MOMENT,
        "withdrawn": False,
        **other,
    }
    return (
        gives(Identity, **whole_identity(**stored)),
        gives(Subject, id=told, kind=kind, active=active),
    )


def history(size: int, kind: ActorKind, *, active: bool = True) -> list[object]:
    return [
        pair(100 + number, kind, withdrawn=True, active=active)
        for number in range(size)
    ]


def among(old: list[object], one: object, place: int) -> tuple[object, ...]:
    return (*old[:place], one, *old[place:])


def places(size: int) -> tuple[int, ...]:
    """First, in the middle and last."""
    return tuple(sorted({0, size // 2, size}))


def answered(world: World, evidence: str | None = "badge") -> str:
    """Give the identity that signs in, or the reason why none does."""
    desk = gives(Entry, world, world, lambda: NOW)
    answer = gives(desk.actor, evidence)
    if gives(type, answer) is Accepted:
        actor = read(answer, "value")
        return f"actor {read(actor, 'identity_id')}"
    errors = read(answer, "errors")
    (one,) = errors  # type: ignore[misc]
    return str(read(read(one, "reason"), "name"))


def the_one_judged(size: int, place: int, kind: ActorKind) -> None:
    """One identity not withdrawn, or none, among ``size`` withdrawn ones."""
    other = ActorKind.SERVICE if kind is ActorKind.USER else ActorKind.USER
    actor = f"actor {UUID(int=2)}"
    world = World(kind)
    old = history(size, kind)
    live = pair(2, kind)
    world.pairs = among(old, live, place)
    right = dict(world.claims)
    for claim, value, reason in (
        ("proved_since", NOW, actor),
        ("proved_since", MOMENT + TICK, actor),
        ("proved_since", MOMENT, "TOO_OLD"),
        ("proved_since", NOW + TICK, "NOT_YET_VALID"),
        ("valid_from", NOW + TICK, "NOT_YET_VALID"),
        ("valid_until", NOW, "EXPIRED"),
        ("issuer", "other", "WRONG_ISSUER"),
    ):
        world.claims = {**right, claim: value}
        got = answered(world)
        assert got == reason, (claim, value, size, place)
    world.claims = right
    got = answered(world, None)
    assert got == "MISSING", (size, place)
    got = answered(world, "forged")
    assert got == "REFUSED", (size, place)
    world.over = True
    got = answered(world)
    assert got == "ENDED", (size, place)
    for over, refusal in ((0, NOT_A_BOOL), (ValueError(), NO_ANSWER)):
        world.over = over
        desk = gives(Entry, world, world, lambda: NOW)
        got = said(desk.actor, "badge")
        assert got == refusal, (size, place)
    world.over = False
    for beside, one, reason in (
        (history(size, kind, active=False), pair(2, kind, active=False), "INACTIVE"),
        (history(size, other), pair(2, other), "OTHER_KIND"),
        (old, pair(2, kind, withdrawn=True), "WITHDRAWN"),
        (old, pair(2, kind, needs_proof_after=None), "UNKNOWN" if size else actor),
    ):
        world.pairs = among(beside, one, place)
        got = answered(world)
        assert got == reason, (reason, size, place)


def test_however_many_identities_and_wherever_the_one_judged_stands() -> None:
    for kind, size in product(ActorKind, SIZES):
        for place in places(size):
            the_one_judged(size, place, kind)


def test_however_many_identities_and_wherever_the_fault_stands() -> None:
    """One entry of the answer is wrong: first, in the middle or last of all.

    The identity that is not withdrawn stands first, in the middle or last among
    the others; the wrong entry then stands anywhere of those three again.
    """
    for kind, size in product(ActorKind, SIZES):
        if not size:
            continue
        other = ActorKind.SERVICE if kind is ActorKind.USER else ActorKind.USER
        old = history(size, kind)
        live = pair(2, kind)
        wrong = {
            "two live ones": pair(3, kind),
            "listed twice": live,
            "listed twice, withdrawn": pair(2, kind, withdrawn=True),
            "another person": pair(3, kind, withdrawn=True, subject_id=BEN, told=BEN),
            "beside another subject": pair(3, kind, withdrawn=True, subject_id=BEN),
            "another outside ID": pair(3, kind, withdrawn=True, outside_id="ADA"),
            "another issuer": pair(3, kind, withdrawn=True, issuer="Badges"),
            "told inactive": pair(3, kind, withdrawn=True, active=False),
            "told another kind": pair(3, other, withdrawn=True),
        }
        world = World(kind)
        for place, (name, entry) in product(places(size), wrong.items()):
            whole = among(old, live, place)
            for at in places(len(whole)):
                world.pairs = (*whole[:at], entry, *whole[at:])
                got = answered(world)
                assert got == "UNKNOWN", (name, size, place, at)
        # Nor is an entry that is no pair passed over.
        whole = among(old, live, 0)
        for at, no_pair in product(places(len(whole)), (None, (), [*whole[0]])):  # type: ignore[misc]
            world.pairs = (*whole[:at], no_pair, *whole[at:])
            desk = gives(Entry, world, world, lambda: NOW)
            got = said(desk.actor, "badge")
            assert got == NOT_PAIRS, (size, at)
