"""K11a: calls that overlap at one entry, or at two, never take from each other."""

from collections.abc import Callable
from datetime import timedelta
from functools import partial
from itertools import product
from typing import Any, Final, override
from uuid import UUID

from fixed import gives, read, said
from interleaved import LIMIT, between, every
from lets_in_access import (
    AFTER,
    LATER,
    NOW,
    SINCE,
    whole_claims,
    whole_identity,
)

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

#: Who each evidence names: ID, kind, and the minutes until it ends.
WHO: Final = {
    "ada": (UUID(int=11), ActorKind.USER, 60),
    "bot": (UUID(int=13), ActorKind.SERVICE, 30),
    "past": (UUID(int=14), ActorKind.USER, 0),
    "other": (UUID(int=15), ActorKind.USER, 60),
    "stranger": (UUID(int=16), ActorKind.USER, 60),
    "gone": (UUID(int=17), ActorKind.USER, 60),
    "off": (UUID(int=18), ActorKind.USER, 60),
    "changed": (UUID(int=19), ActorKind.USER, 60),
    "broken": (UUID(int=20), ActorKind.USER, 60),
    "early": (UUID(int=21), ActorKind.USER, 60),
    "over": (UUID(int=22), ActorKind.USER, 60),
}


class World(Verifier[str], Directory):
    """Each evidence names somebody of its own, whose case the name says."""

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: object) -> Any:
        if evidence == "forged":
            return Rejected((ValueError(),))
        _, kind, minutes = WHO[evidence]
        return record_from(
            Verified,
            whole_claims(
                issuer="elsewhere" if evidence == "other" else "badges",
                outside_id=evidence,
                kind=kind,
                evidence_id=f"session of {evidence}",
                # One proved before the moment of the identity, or in the future.
                proved_since=AFTER if evidence == "early" else SINCE,
                valid_until=NOW + timedelta(minutes=minutes),
            ),
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return (issuer, evidence_id) == ("badges", "session of over")

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        if outside_id == "broken":
            raise RuntimeError
        if outside_id == "stranger":
            return ()
        subject, kind, _ = WHO[outside_id]
        if outside_id == "changed":
            kind = ActorKind.SERVICE
        identity = Identity(
            **whole_identity(
                id=UUID(int=200 + subject.int),
                issuer=issuer,
                outside_id=outside_id,
                subject_id=subject,
                needs_proof_after=SINCE - timedelta(days=1)
                if outside_id != "early"
                else AFTER,
                withdrawn=outside_id == "gone",
            )
        )
        return ((identity, Subject(id=subject, kind=kind, active=outside_id != "off")),)


def signed(desk: Entry[str], evidence: str | None) -> tuple[object, ...]:
    """Sign in, and give the answer as plain things, each part of the actor."""
    answer = gives(desk.actor, evidence)
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return ("refused", read(read(one, "reason"), "name"))
    actor = read(answer, "value")
    names = ("subject_id", "kind", "identity_id", "evidence_id", "valid_until")
    return (
        "actor",
        *(read(actor, name) for name in names),
        gives(desk.made, actor),
    )


def right(evidence: str) -> tuple[object, ...]:
    subject, kind, minutes = WHO[evidence]
    return (
        "actor",
        subject,
        kind,
        UUID(int=200 + subject.int),
        f"session of {evidence}",
        NOW + timedelta(minutes=minutes),
        True,
    )


def cases(desk: Entry[str]) -> dict[str, tuple[Callable[[], object], object]]:
    refusals = {
        "past": "EXPIRED",
        "other": "WRONG_ISSUER",
        "stranger": "UNKNOWN",
        "gone": "WITHDRAWN",
        "off": "INACTIVE",
        "changed": "OTHER_KIND",
        "early": "TOO_OLD",
        "over": "ENDED",
        "forged": "REFUSED",
    }
    made: dict[str, tuple[Callable[[], object], object]] = {
        name: (partial(signed, desk, name), right(name)) for name in ("ada", "bot")
    }
    for name, reason in refusals.items():
        made[name] = (partial(signed, desk, name), ("refused", reason))
    made["nothing"] = (partial(signed, desk, None), ("refused", "MISSING"))
    failed = "EntryError: directory: gave no answer"
    made["broken"] = (partial(said, desk.actor, "broken"), failed)
    return made


def test_a_sign_in_beside_every_other_one() -> None:
    world = World()
    desk = gives(Entry, world, world, lambda: NOW)
    beside = gives(Entry, world, world, lambda: NOW)
    at_one = cases(desk)
    at_another = cases(beside)
    goods = ("ada", "bot")
    # Two right ones: between any two instructions.
    for first, second in product(goods, repeat=2):
        for other in (at_one, at_another):
            # Fewer would mean that the steps inside weren't met.
            assert every(at_one[first], other[second]) > 200, (first, second)
    # A right one and each other: between any two lines.
    for good, name in product(goods, at_one):
        for first, second in (
            (at_one[good], at_one[name]),
            (at_one[name], at_one[good]),
        ):
            assert every(first, second, fine=False) > 2, (good, name)


def test_whose_actor_while_another_is_asked_about() -> None:
    world = World()
    desk = gives(Entry, world, world, lambda: NOW)
    beside = gives(Entry, world, world, lambda: NOW)
    mine = read(gives(desk.actor, "ada"), "value")
    theirs = read(gives(beside.actor, "ada"), "value")
    own = (partial(gives, desk.made, mine), True)
    foreign = (partial(gives, desk.made, theirs), False)
    for first, second in ((own, foreign), (foreign, own)):
        assert every(first, second) > 5
    signing = (partial(signed, desk, "bot"), right("bot"))
    for asked in (own, foreign):
        assert every(asked, signing) > 5
        assert every(signing, asked) > 100


def test_each_call_keeps_its_own_moment() -> None:
    """One evidence, asked at two moments: only the earlier one holds."""
    world = World()
    moments: list[object] = []
    desk = gives(Entry, world, world, moments.pop)

    def one() -> str:
        return str(signed(desk, "ada")[0])

    at = 0
    while True:
        # The call that reads first takes ``NOW``; the other one the end itself.
        moments[:] = [LATER, NOW]
        answer, ran = between(one, one, at)
        if not ran:
            break
        got = sorted([str(answer), str(ran[0])])
        assert got == ["actor", "refused"], at
        at += 1
        assert at < LIMIT
    assert at > 100
