"""Promises of ``docs/K11a-actor.md``, one by one, where the other tests had a gap.

Every call that should succeed is made with ``gives`` and every call that should
be refused with ``said``, so that a broken promise fails by an assertion.
"""

import copy
import dataclasses
import pickle
import sys
from datetime import UTC, date, datetime, timedelta, timezone
from functools import partial
from operator import eq
from typing import Any, NamedTuple, override
from uuid import UUID

from fixed import assert_fixed, gives, read, refuses, said
from lets_in_access import AFTER, whole_claims, whole_identity

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    EntryError,
    EvidenceFault,
    Forged,
    Identity,
    IssuedInFuture,
    Known,
    NotSignedIn,
    Reason,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)
ADA = UUID(int=1)
ISSUER = "badges.example"
LINE = "must be one line of at most 512 characters"
LONGEST = "x" * 512


class Claimed(Accepted[object]):
    """A class on an answer is not that answer."""


def claims(**other: object) -> dict[str, object]:
    good: dict[str, object] = {
        **whole_claims(),
        "issuer": ISSUER,
        "outside_id": "ada",
        "kind": ActorKind.USER,
        "evidence_id": "n-1",
        "valid_from": NOW - HOUR,
        "valid_until": NOW + HOUR,
    }
    return {**good, **other}


def verified(**other: object) -> Verified:
    answer = gives(record_from, Verified, claims(**other))
    assert isinstance(answer, Accepted), answer
    return answer.value


def person_parts(**other: object) -> dict[str, Any]:
    parts: dict[str, object] = {"id": ADA, "kind": ActorKind.USER, "active": True}
    return {**parts, **other}


def person(**other: object) -> Subject:
    return gives(Subject, **person_parts(**other))


def identity_parts(**other: object) -> dict[str, Any]:
    parts: dict[str, object] = {
        **whole_identity(),
        "id": UUID(int=11),
        "issuer": ISSUER,
        "outside_id": "ada",
        "subject_id": ADA,
        "withdrawn": False,
    }
    return {**parts, **other}


def identity(**other: object) -> Identity:
    return gives(Identity, **identity_parts(**other))


class Host(Verifier[str], Directory):
    """Says what it is set to say, and counts what it is asked."""

    def __init__(self, name: object = ISSUER) -> None:
        self.name = name
        self.answer: object = gives(Accepted, verified())
        self.pairs: object = ((gives(identity), gives(person)),)
        self.now: object = NOW
        self.raises: tuple[str, BaseException] | None = None
        self.named = 0

    @property
    @override
    def issuer(self) -> Any:
        self.named += 1
        return self.name

    def _fail(self, part: str) -> None:
        if self.raises and self.raises[0] == part:
            raise self.raises[1]

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        self._fail("verifier")
        answer: Any = self.answer
        return answer

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        self._fail("directory")
        pairs: Any = self.pairs
        return pairs

    def clock(self) -> datetime:
        self._fail("clock")
        now: Any = self.now
        return now


def desk(host: Host | None = None) -> tuple[Host, Entry[str]]:
    host = host or Host()
    entry: Entry[str] = gives(Entry, host, host, host.clock)
    return host, entry


def signed_in(entry: Entry[str]) -> Actor:
    answer = gives(entry.actor, "badge")
    assert isinstance(answer, Accepted), answer
    return answer.value


def test_who_makes_an_actor() -> None:
    _, entry = desk()
    actor = signed_in(entry)
    missing = "missing 1 required positional argument"
    bare = said(Actor)
    assert bare.startswith("TypeError: ")
    assert missing in bare
    wrong: Any
    for wrong in (None, "x", actor, 1):
        got = said(Actor, wrong)
        assert got == "DefinitionError: actor: must be made by Entry.actor"
    named: Any = Actor
    got = said(named, subject_id=ADA)
    assert got.startswith("TypeError: ")
    got = said(named, None, None)
    assert got.startswith("TypeError: ")
    replace: Any = dataclasses.replace
    changes: tuple[dict[str, object], ...] = (
        {},
        {"kind": ActorKind.SERVICE},
        {"kind": ActorKind.SERVICE, "origin": actor.origin},
    )
    for change in changes:
        got = said(replace, actor, **change)
        assert got.startswith("TypeError: ")
        if sys.version_info >= (3, 13):
            got = said(vars(copy)["replace"], actor, **change)
            assert got.startswith("TypeError: ")


def test_a_copy_is_the_object_itself() -> None:
    _, entry = desk()
    actor = signed_in(entry)
    other = object()
    for one in (entry, actor):
        got = gives(copy.copy, one)
        assert got is one
        got = gives(copy.deepcopy, one)
        assert got is one
        for memo in ({}, {id(actor.origin): other}, {id(actor): other, 0: 1}):
            if id(one) not in memo:
                got = gives(copy.deepcopy, one, memo)
                assert got is one
        several = gives(copy.deepcopy, [one, one, one])
        assert [held is one for held in several] == [True, True, True]


def test_what_is_fixed_and_named() -> None:
    _, entry = desk()
    actor = signed_in(entry)
    fixed = (
        actor,
        entry,
        gives(person),
        gives(identity),
        gives(NotSignedIn, Reason.MISSING),
        gives(Forged),
        gives(IssuedInFuture),
    )
    for one in fixed:
        assert_fixed(one)
    assert [(one.name, one.value) for one in ActorKind] == [
        ("USER", "user"),
        ("SERVICE", "service"),
    ]
    assert [one.name for one in Reason] == [
        "MISSING",
        "REFUSED",
        "WRONG_ISSUER",
        "NOT_YET_VALID",
        "EXPIRED",
        "UNKNOWN",
        "WITHDRAWN",
        "TOO_OLD",
        "ENDED",
        "INACTIVE",
        "OTHER_KIND",
    ]
    by_place: Any
    for by_place, parts in (
        (Subject, (ADA, ActorKind.USER, True)),
        (Identity, (ADA, ISSUER, "ada", ADA, None, False)),
    ):
        got = said(by_place, *parts)
        assert got.startswith("TypeError: ")
    abstract: Any
    for abstract in (Verifier, Directory):
        got = said(abstract)
        assert got.startswith("TypeError: ")


def test_what_verified_needs_and_refuses() -> None:
    all_of_them = claims()
    for name in ("issuer", "outside_id", "evidence_id"):
        got = gives(getattr, verified(**{name: LONGEST}), name)
        got = gives(eq, got, LONGEST)
        assert got
        for wrong in ("", f"{LONGEST}x", "a\nb", None, 1, b"a"):
            answer = gives(record_from, Verified, claims(**{name: wrong}))
            assert type(answer) is Rejected, (name, wrong)
    for name in all_of_them:
        left = {key: value for key, value in all_of_them.items() if key != name}
        got = gives(record_from, Verified, left)
        assert type(got) is Rejected, name
    got = gives(record_from, Verified, {})
    assert type(got) is Rejected
    got = gives(record_from, Verified, claims(kind="user"))
    assert type(got) is Rejected
    naive = NOW.replace(tzinfo=None)
    for name in ("proved_since", "valid_from", "valid_until"):
        for wrong in (naive, NOW.astimezone(timezone(HOUR)), date(2026, 1, 1), 1):
            answer = gives(record_from, Verified, claims(**{name: wrong}))
            assert type(answer) is Rejected, (name, wrong)
    for extra in ({"role": "admin"}, {"role": "admin", "tenant": "a"}):
        answer = gives(record_from, Verified, {**all_of_them, **extra})
        assert type(answer) is Rejected, extra


def test_a_refusal_of_the_verifier_whatever_it_holds() -> None:
    host, entry = desk()
    for errors in (
        (),
        (gives(Forged),),
        (gives(IssuedInFuture), gives(Forged), gives(Forged)),
    ):
        host.answer = gives(Rejected, errors)
        answer = gives(entry.actor, "badge")
        assert type(answer) is Rejected
        assert [one.reason.name for one in answer.errors] == ["REFUSED"]


def test_what_is_given_in_place_of_a_verified() -> None:
    host, entry = desk()
    found = verified()
    wrong: tuple[object, ...] = (
        None,
        found,
        claims(),
        (found,),
        gives(Accepted, None),
        gives(Accepted, claims()),
        gives(Accepted, gives(Accepted, found)),
        gives(Claimed, found),
    )
    for answer in wrong:
        host.answer = answer
        got = said(entry.actor, "badge")
        assert got == ("DefinitionError: verifier: must answer with a Verified"), answer


class Pair(NamedTuple):
    identity: Identity
    subject: Subject


class Pairs(NamedTuple):
    first: object


def test_what_is_given_in_place_of_the_pairs() -> None:
    host, entry = desk()
    one, subject = gives(identity), gives(person)
    good = (one, subject)
    # Beside a withdrawn identity of the pair, the one in use states a moment.
    returned = (gives(identity, needs_proof_after=AFTER), subject)
    gone = (gives(identity, id=UUID(int=12), withdrawn=True), subject)
    older = (gives(identity, id=UUID(int=13), withdrawn=True), subject)
    for pairs, signs_in in (
        ((), False),
        ((good,), True),
        ((gone, returned), True),
        ((gone, returned, older), True),
    ):
        host.pairs = pairs
        answer = gives(entry.actor, "badge")
        assert (type(answer) is Accepted) is signs_in, pairs
    wrong: tuple[object, ...] = (
        None,
        [],
        [good],
        good,
        one,
        subject,
        (one,),
        (None,),
        (Pair(one, subject),),
        Pairs(good),
        (good, None),
        (good, gone, None),
    )
    for pairs in wrong:
        host.pairs = pairs
        got = said(entry.actor, "badge")
        assert got == (
            "DefinitionError: directory: must answer with pairs of "
            "an Identity and a Subject"
        ), pairs


class Registered:
    pass


def test_what_is_given_in_place_of_a_part() -> None:
    host = Host()
    gives(Verifier.register, Registered)
    gives(Directory.register, Registered)
    wrong: tuple[object, ...] = (None, object(), Host, Registered(), "host", ())
    for one in wrong:
        value: Any = one
        got = said(Entry, value, host, host.clock)
        assert got == ("DefinitionError: verifier: must be a Verifier")
        got = said(Entry, host, value, host.clock)
        assert got == ("DefinitionError: directory: must be a Directory")
    for one in (None, NOW, "clock", ()):
        value = one
        got = said(Entry, host, host, value)
        assert got == ("DefinitionError: clock: must be a function")


def test_the_issuer_is_one_line_and_read_once() -> None:
    host, entry = desk(Host(LONGEST))
    got = read(entry, "issuer")
    assert got == LONGEST
    got = gives(eq, host.named, 1)
    assert got
    for _ in range(3):
        gives(entry.actor, "badge")
    got = gives(eq, host.named, 1)
    assert got
    for wrong in ("", f"{LONGEST}x", "a\nb", None, b"a", 1):
        host = Host(wrong)
        got = said(Entry, host, host, host.clock)
        assert got == (f"DefinitionError: verifier.issuer: {LINE}"), wrong


def test_what_is_given_in_place_of_the_time() -> None:
    host, entry = desk()
    zone = timezone(HOUR)
    for wrong in (None, "now", date(2026, 1, 1), 1, NOW.astimezone(zone)):
        host.now = wrong
        for evidence in ("badge", None):
            got = said(entry.actor, evidence)
            assert got == ("DefinitionError: clock: must give a datetime in UTC"), wrong
    host.now = NOW
    later: Any = entry.actor
    got = said(later, "badge", NOW)
    assert got.startswith("TypeError: ")


def test_what_is_given_in_place_of_a_subject_or_identity() -> None:
    for name in ("issuer", "outside_id"):
        got = read(identity(**{name: LONGEST}), name)
        assert got == LONGEST
        for wrong in ("", f"{LONGEST}x", "a\nb", None, b"a", 1):
            got = said(Identity, **identity_parts(**{name: wrong}))
            assert got == (f"DefinitionError: identity.{name}: {LINE}")
    others: tuple[object, ...] = (None, str(ADA), 1, ADA.bytes, person(), identity())
    for wrong in others:
        got = said(Subject, **person_parts(id=wrong))
        assert got == "DefinitionError: subject.id: must be a UUID"
        for name in ("id", "subject_id"):
            got = said(Identity, **identity_parts(**{name: wrong}))
            assert got == (f"DefinitionError: identity.{name}: must be a UUID")
    for wrong in ("user", None, 1, ActorKind):
        got = said(Subject, **person_parts(kind=wrong))
        assert got == ("DefinitionError: subject.kind: must be an ActorKind")
    for wrong in ("false", "", 0, 1, None):
        got = said(Subject, **person_parts(active=wrong))
        assert got == ("DefinitionError: subject.active: must be a bool")
        got = said(Identity, **identity_parts(withdrawn=wrong))
        assert got == ("DefinitionError: identity.withdrawn: must be a bool")


def test_a_part_that_fails_and_what_is_kept_of_it() -> None:
    host, entry = desk()
    for part in ("clock", "verifier", "directory"):
        host.raises = (part, RuntimeError("secret"))
        got = said(entry.actor, "badge")
        got = gives(eq, got, f"EntryError: {part}: gave no answer")
        assert got
        failed = refuses(EntryError, entry.actor, "badge")
        assert failed.part == part
        assert failed.__context__ is None
        assert failed.__cause__ is None
        assert failed.__suppress_context__ is True
        # What is no ordinary failure passes through.
        host.raises = (part, KeyboardInterrupt())
        refuses(KeyboardInterrupt, entry.actor, "badge")
    host.raises = None
    got = gives(entry.actor, "badge")
    assert type(got) is Accepted


def test_an_entry_changes_nothing_after_it_is_made() -> None:
    host, entry = desk()
    names = [one.name for one in dataclasses.fields(entry)]
    before = [read(entry, name) for name in names]
    actor = signed_in(entry)
    host.answer = gives(Rejected, (gives(Forged),))
    gives(entry.actor, "badge")
    gives(entry.actor, None)
    after = [read(entry, name) for name in names]
    got = gives(eq, after, before)
    assert got
    assert all(one is was for one, was in zip(after, before, strict=True))
    got = gives(entry.made, actor)
    assert got is True


def test_what_is_shown_and_never_stored() -> None:
    host, entry = desk()
    host.answer = gives(Accepted, verified(evidence_id="secret-session"))
    actor = signed_in(entry)
    shown = gives(repr, actor)
    assert "secret-session" not in shown
    assert "object at" not in shown
    assert "origin" not in shown
    got = gives(repr, entry)
    assert "Host" not in got
    for one, name in ((actor, "actor"), (entry, "entry")):
        refused = f"TypeError: {gives(format, name)}: must not be pickled"
        for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
            got = said(pickle.dumps, one, protocol)
            assert got == refused
        state: Any = one
        got = said(state.__setstate__, {})
        assert got == refused


def test_no_class_is_built_on_them() -> None:
    for base, name in ((Actor, "actor"), (Entry, "entry")):
        bases: tuple[type, ...]
        for bases in ((base,), (base, Registered)):
            make = partial(type, "Built", bases, {})
            got = said(make)
            assert got == f"DefinitionError: {name}: must not be built on"
