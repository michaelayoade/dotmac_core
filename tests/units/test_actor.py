"""Who acts: only an entry of the application says so."""

import copy
import dataclasses
import hmac
import io
import json
import logging
import pickle
import sys
import traceback
import types
import warnings
from asyncio import AbstractChildWatcher
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from functools import partial
from operator import contains, eq, getitem, ne, sub
from types import FunctionType
from typing import NamedTuple, override
from uuid import UUID, uuid4
from weakref import proxy
from zoneinfo import ZoneInfo

import pytest
from fixed import assert_fixed, gives, read, refuses, said
from lets_in_access import AFTER, whole_claims, whole_identity
from pickled import assert_not_pickled, assert_refused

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
from dotmac_core.fields import Accepted, DefinitionError, Rejected
from dotmac_core.record import record_from

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
TICK = timedelta(microseconds=1)
#: A badge says a moment as the microseconds since this one, and nothing else.
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
HOUR = timedelta(hours=1)
ISSUER = "badges.example"
OTHER_ISSUER = "badges.other.example"
ADA = UUID(int=1)
BOT = UUID(int=2)
BEN = UUID(int=3)
LINE = "must be one line of at most 512 characters"
#: A number that Python refuses to show.
HUGE = 10**5000
BIG = pytest.param(HUGE, id="huge")


#: How long the seal at the start of a badge is.
SEAL = 64


def seal_of(text: bytes) -> bytes:
    return hmac.new(b"key", text, "sha256").hexdigest().encode()


def sealed(text: bytes) -> bytes:
    """A badge is bytes: the seal, and the JSON text that it is over."""
    return seal_of(text) + text


def in_json(one: datetime | ActorKind) -> str | int:
    if isinstance(one, ActorKind):
        return one.value
    # Whole numbers throughout: whatever offset the moment has is gone.
    return (gives(sub, one, EPOCH)) // TICK


def claims(**other: object) -> dict[str, object]:
    """What a good badge says: for an hour before and after now."""
    good: dict[str, object] = {
        "issuer": ISSUER,
        "outside_id": "ada",
        "kind": ActorKind.USER,
        "evidence_id": "n-1",
        "proved_since": NOW - HOUR,
        "valid_from": NOW - HOUR,
        "valid_until": NOW + HOUR,
        "issued": NOW - HOUR,
    }
    return {**good, **other}


def text_of(said: object) -> bytes:
    return json.dumps(said, default=in_json).encode()


def badge(
    name: object = "ada", kind: object = ActorKind.USER, **other: object
) -> bytes:
    return sealed(text_of(claims(outside_id=name, kind=kind, **other)))


class Unshown:
    def __str__(self) -> str:
        raise RuntimeError


#: A reference to something that is gone: it can't even be asked for its class.
GONE = pytest.param(proxy(Unshown()), id="gone")


def once(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Refuse a name that is given twice: the later would replace the judged."""
    said = dict(pairs)
    if len(said) != len(pairs):
        raise ValueError
    return said


class BadgeVerifier(Verifier[bytes]):
    """Synthetic: a seal over exactly the bytes of a JSON text."""

    def __init__(
        self, issuer: object = ISSUER, *, hands_on: timezone | None = UTC
    ) -> None:
        self.name = issuer
        #: The zone in which the interval is handed on; a right verifier says UTC.
        self.hands_on = hands_on
        self.asked: list[datetime] = []

    @property
    @override
    def issuer(self) -> str:
        return self.name

    def _moment(self, number: object) -> datetime:
        """Read a whole number; a bool is none, though Python counts with it."""
        if type(number) is not int:
            raise ValueError
        return EPOCH + timedelta(microseconds=number)

    def _handed_on(self, moment: datetime) -> datetime:
        if self.hands_on is None:
            return moment.replace(tzinfo=None)
        return moment.astimezone(self.hands_on)

    def _read(self, text: bytes) -> tuple[dict[str, object], datetime]:
        """Give the claims and the moment of issue, as the text says them."""
        said = json.loads(text.decode("utf-8"), object_pairs_hook=once)
        if type(said) is not dict:
            raise ValueError
        for name in ("proved_since", "valid_from", "valid_until"):
            if name in said:
                said[name] = self._handed_on(self._moment(said[name]))
        if "kind" in said:
            kinds = list(ActorKind)
            said["kind"] = kinds[[one.value for one in kinds].index(said["kind"])]
        return said, self._moment(said.pop("issued", None))

    @override
    def verify(
        self, evidence: bytes, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        self.asked.append(now)
        if type(evidence) is not bytes or not hmac.compare_digest(
            evidence[:SEAL], seal_of(evidence[SEAL:])
        ):
            return gives(Rejected, (gives(Forged),))
        # Whatever reading the text raises, it is no badge.
        given = evidence[SEAL:]
        try:
            said, issued = self._read(given)
        except (ValueError, RecursionError, OverflowError):
            return gives(Rejected, (gives(Forged),))
        answer = gives(record_from, Verified, said)
        if isinstance(answer, Rejected):
            return answer
        if issued > now:
            return gives(Rejected, (gives(IssuedInFuture),))
        return answer


class Records(Directory):
    """Made up by the test."""

    def __init__(self, *known: Known, ignores_case: bool = False) -> None:
        self.known = known
        self.ignores_case = ignores_case
        self.asked: list[tuple[str, str]] = []

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        self.asked.append((issuer, outside_id))

        def folded(text: str) -> str:
            return text.lower() if self.ignores_case else text

        return tuple(
            (identity, subject)
            for identity, subject in self.known
            if folded(identity.issuer) == folded(issuer)
            and folded(identity.outside_id) == folded(outside_id)
        )


class Clock:
    def __init__(self, now: object = NOW) -> None:
        self.now = now
        self.reads = 0

    def __call__(self) -> datetime:
        self.reads += 1
        return self.now


def subject(
    one: UUID = ADA, kind: ActorKind = ActorKind.USER, *, active: bool = True
) -> Subject:
    # An object of its own, as storage gives one: equal IDs, never the same.
    return gives(Subject, id=UUID(int=one.int), kind=kind, active=active)


def identity(
    number: int = 11,
    name: str = "ada",
    of: UUID = ADA,
    issuer: str = ISSUER,
    *,
    withdrawn: bool = False,
) -> Identity:
    return gives(
        Identity,
        **whole_identity(
            id=UUID(int=number),
            issuer=issuer,
            outside_id=name,
            subject_id=UUID(int=of.int),
            withdrawn=withdrawn,
        ),
    )


def adas() -> Known:
    return (identity(), subject())


def bots() -> Known:
    return (identity(12, "bot", BOT), subject(BOT, ActorKind.SERVICE))


def entry(
    *known: Known,
    verifier: Verifier[bytes] | None = None,
    clock: Callable[[], datetime] | None = None,
) -> Entry[bytes]:
    records = Records(*(known or (adas(), bots())))
    return gives(Entry, verifier or BadgeVerifier(), records, clock or Clock())


def actor_of(way: Entry[bytes], evidence: bytes | None = None) -> Actor:
    answer = gives(way.actor, evidence or badge())
    assert isinstance(answer, Accepted), answer
    return answer.value


def refused(way: Entry[bytes], evidence: bytes | None) -> Reason:
    answer = gives(way.actor, evidence)
    assert isinstance(answer, Rejected), answer
    (fault,) = answer.errors
    assert type(fault) is NotSignedIn
    return fault.reason


def test_the_two_kinds() -> None:
    assert [(one.name, one.value) for one in ActorKind] == [
        ("USER", "user"),
        ("SERVICE", "service"),
    ]


def test_a_person_and_a_program_by_the_same_entry() -> None:
    way = entry()
    person = actor_of(way)
    program = actor_of(
        way, badge("bot", ActorKind.SERVICE, evidence_id="n-2", valid_until=NOW + TICK)
    )
    got = gives(eq, (person.subject_id, person.kind), (ADA, ActorKind.USER))
    assert got
    got = gives(eq, (person.identity_id, person.evidence_id), (UUID(int=11), "n-1"))
    assert got
    got = gives(eq, person.valid_until, NOW + HOUR)
    assert got
    got = gives(eq, (program.subject_id, program.kind), (BOT, ActorKind.SERVICE))
    assert got
    got = gives(eq, (program.identity_id, program.evidence_id), (UUID(int=12), "n-2"))
    assert got
    got = gives(eq, program.valid_until, NOW + TICK)
    assert got
    got = gives(way.made, person)
    assert got
    got = gives(way.made, program)
    assert got
    got = read(way, "issuer")
    got = gives(eq, got, ISSUER)
    assert got


@pytest.mark.parametrize(
    "evidence",
    [badge(valid_from=NOW), badge(valid_until=NOW + TICK)],
    ids=["at valid_from", "just before valid_until"],
)
def test_the_first_and_the_last_moment(evidence: bytes) -> None:
    got = gives(eq, actor_of(entry(), evidence).subject_id, ADA)
    assert got


def test_two_issuers_may_use_the_same_outside_id() -> None:
    records = Records(adas(), (identity(13, "ada", BEN, OTHER_ISSUER), subject(BEN)))
    one = gives(Entry, BadgeVerifier(), records, Clock())
    other = gives(Entry, BadgeVerifier(OTHER_ISSUER), records, Clock())
    got = gives(eq, actor_of(one).subject_id, ADA)
    assert got
    got = gives(eq, actor_of(other, badge(issuer=OTHER_ISSUER)).subject_id, BEN)
    assert got


def test_a_new_identity_for_the_same_pair() -> None:
    old = (identity(withdrawn=True), subject())
    after = gives(dataclasses.replace, identity(14), needs_proof_after=AFTER)
    new = (after, subject())
    for known in ((old, new), (new, old)):
        actor = actor_of(entry(*known))
        got = gives(eq, (actor.subject_id, actor.identity_id), (ADA, UUID(int=14)))
        assert got


def test_the_same_evidence_twice_gives_equal_actors() -> None:
    way = entry()
    one, other = actor_of(way), actor_of(way)
    assert one is not other
    got = gives(eq, one, other)
    assert got
    got = gives(hash, one)
    got_2 = gives(hash, other)
    assert got == got_2


@pytest.mark.parametrize(
    "evidence",
    [
        badge(evidence_id="n-9"),
        badge(valid_until=NOW + 2 * HOUR),
        badge("bot", ActorKind.SERVICE),
    ],
)
def test_other_evidence_gives_another_actor(evidence: bytes) -> None:
    way = entry()
    got = gives(ne, actor_of(way), actor_of(way, evidence))
    assert got


@pytest.mark.parametrize(
    ("first", "other"),
    [
        (adas, lambda: (identity(15), subject())),
        (adas, lambda: (identity(11, "ada", BEN), subject(BEN))),
        (adas, lambda: (identity(), subject(kind=ActorKind.SERVICE))),
    ],
    ids=["identity", "subject", "kind"],
)
def test_actors_differ_by_each_thing(first: Known, other: Known) -> None:
    first = built(first)
    other = built(other)
    kind = gives(getitem, other, 1).kind
    got = gives(ne, actor_of(entry(first)), actor_of(entry(other), badge(kind=kind)))
    assert got


def test_answers_and_values_stay_as_they_are() -> None:
    assert_fixed(actor_of(entry()))
    assert_fixed(gives(NotSignedIn, Reason.MISSING))
    assert_fixed(gives(Forged))
    assert_fixed(gives(IssuedInFuture))
    assert_fixed(subject())
    assert_fixed(identity())
    assert_fixed(entry())


def test_subject_and_identity_are_made_by_name_only() -> None:
    said_in_order: tuple[object, ...] = (ADA, ActorKind.USER, True)
    refuses(TypeError, Subject, *said_in_order)
    in_order: tuple[object, ...] = (ADA, ISSUER, "ada", ADA, False)
    refuses(TypeError, Identity, *in_order)


def test_the_entry_keeps_the_issuer_that_it_read() -> None:
    verifier = BadgeVerifier()
    way = entry(verifier=verifier)
    verifier.name = OTHER_ISSUER
    got = read(way, "issuer")
    assert got == ISSUER
    got = gives(eq, actor_of(way).subject_id, ADA)
    assert got


class Changing(BadgeVerifier):
    """Says another issuer each time that it is asked."""

    reads = 0

    @property
    @override
    def issuer(self) -> str:
        self.reads += 1
        return ISSUER if self.reads == 1 else OTHER_ISSUER


def test_the_issuer_is_asked_for_once() -> None:
    verifier = Changing()
    way = entry(verifier=verifier)
    got = read(way, "issuer")
    assert (got, verifier.reads) == (ISSUER, 1)


def test_the_clock_is_read_once_for_each_call() -> None:
    clock, verifier = Clock(), BadgeVerifier()
    way = entry(verifier=verifier, clock=clock)
    assert clock.reads == 0
    actor_of(way)
    assert clock.reads == 1
    assert verifier.asked == [NOW]
    assert verifier.asked[0] is clock.now
    refused(way, None)
    assert clock.reads == 2


@pytest.mark.parametrize(
    "zone",
    [
        ZoneInfo("Africa/Lagos"),
        timezone(HOUR),
        timezone(timedelta(microseconds=500_000)),
    ],
    ids=["Lagos", "plus one hour", "half a second"],
)
def test_another_zone_turned_into_utc_by_the_verifier(zone: tzinfo) -> None:
    way = entry()
    for start, end in ((NOW, NOW + HOUR), (NOW - HOUR, NOW + TICK)):
        evidence = badge(
            valid_from=start.astimezone(zone), valid_until=end.astimezone(zone)
        )
        until = actor_of(way, evidence).valid_until
        got = gives(eq, (until, until.tzinfo), (end, UTC))
        assert got
    early = badge(valid_from=(NOW + TICK).astimezone(zone))
    assert refused(way, early) is Reason.NOT_YET_VALID
    late = badge(valid_until=NOW.astimezone(zone))
    assert refused(way, late) is Reason.EXPIRED


@pytest.mark.parametrize("part", [500_000, -500_000], ids=["ahead", "behind"])
def test_an_offset_of_half_a_second_moves_no_moment(part: int) -> None:
    zone = timezone(timedelta(microseconds=part))
    way = entry()
    start = badge(valid_from=(NOW + TICK).astimezone(zone))
    assert refused(way, start) is Reason.NOT_YET_VALID
    end = badge(valid_until=NOW.astimezone(zone))
    assert refused(way, end) is Reason.EXPIRED
    issued = badge(issued=(NOW + TICK).astimezone(zone))
    assert refused(way, issued) is Reason.REFUSED


def test_no_evidence_asks_nobody() -> None:
    records, verifier = Records(adas()), BadgeVerifier()
    way = gives(Entry, verifier, records, Clock())
    assert refused(way, None) is Reason.MISSING
    assert verifier.asked == []
    assert records.asked == []


def changed(**other: object) -> bytes:
    """Another text under the seal of the first badge."""
    return badge()[:SEAL] + badge(**other)[SEAL:]


def instead(claim: str, fragment: bytes) -> bytes:
    """A badge under a right seal, with this piece of JSON as one claim."""
    return sealed(text_of(claims(**{claim: "@@"})).replace(b'"@@"', fragment))


def twice(claim: str, value: object) -> bytes:
    """A badge that says one claim a second time."""
    again = text_of({claim: value})[1:]
    return sealed(badge()[SEAL:-1] + b", " + again)


GOOD = badge()[SEAL:]
#: Deeper than Python reads.
DEEP = b"[" * 100_000 + b"]" * 100_000

REFUSED: dict[str, object] = {
    "name": changed(name="bot"),
    "kind": changed(kind=ActorKind.SERVICE),
    "end": changed(valid_until=NOW + 2 * HOUR),
    "empty name": badge(""),
    "no name": badge(None),
    "unknown kind": badge(kind="administrator"),
    "bare ID": str(ADA).encode(),
    "word": b"administrator",
    "role": badge(role="administrator"),
    "tenant": badge(tenant=7),
    "issuer twice": twice("issuer", ISSUER),
    "outside ID twice": twice("outside_id", "bot"),
    "kind twice": twice("kind", ActorKind.SERVICE),
    "expiry twice": twice("valid_until", NOW + HOUR),
    "no bytes at all": b"",
    "a seal alone": seal_of(b""),
    "cut off": badge()[:-1],
    "cut off under the seal": sealed(GOOD[:-1]),
    "not UTF-8": sealed(b"\xff" + GOOD),
    "UTF-16": sealed(GOOD.decode().encode("utf-16")),
    "a list": sealed(b"[" + GOOD + b"]"),
    "null": sealed(b"null"),
    "a number": sealed(b"7"),
    "very deep": sealed(DEEP),
    "text, not bytes": GOOD.decode(),
    "a number, not bytes": 7,
}


@pytest.mark.parametrize("wrong", list(REFUSED))
def test_the_verifier_refuses(wrong: str) -> None:
    records = Records(adas())
    way = gives(Entry, BadgeVerifier(), records, Clock())
    assert refused(way, REFUSED[wrong]) is Reason.REFUSED
    assert records.asked == []


#: Pieces of JSON, each wrong for every claim.
WRONG: dict[str, bytes] = {
    "null": b"null",
    "a list": b'["x"]',
    "an object": b'{"x": 1}',
    "5000 digits": b"1" * 5000,
    "yes": b"true",
    "empty": b'""',
    "half a character": b'"\\ud800"',
    "very deep": DEEP,
}
#: And each wrong for one kind of claim.
NO_TEXT: dict[str, bytes] = {"a number": b"7"}
NO_TIME: dict[str, bytes] = {
    "a date as text": b'"2026-12-30T12:00:00+00:00"',
    "a number as text": b'"0"',
    "a float": b"0.0",
    "a large float": b"1e300",
    "after the last moment": b"1" + b"0" * 18,
    "before the first moment": b"-1" + b"0" * 18,
    "far after": b"1" + b"0" * 30,
    "far before": b"-1" + b"0" * 30,
}
TEXTS = ("issuer", "outside_id", "kind", "evidence_id")
TIMES = ("valid_from", "valid_until", "issued")
WRONG_CLAIMS = [
    *[(claim, value) for claim in TEXTS + TIMES for value in WRONG],
    *[(claim, value) for claim in TEXTS for value in NO_TEXT],
    *[(claim, value) for claim in TIMES for value in NO_TIME],
]


@pytest.mark.parametrize(("claim", "wrong"), WRONG_CLAIMS)
def test_any_wrong_claim_is_refused(claim: str, wrong: str) -> None:
    records = Records(adas())
    way = gives(Entry, BadgeVerifier(), records, Clock())
    evidence = instead(claim, (WRONG | NO_TEXT | NO_TIME)[wrong])
    assert refused(way, evidence) is Reason.REFUSED
    assert records.asked == []


@pytest.mark.parametrize("claim", TEXTS + TIMES)
def test_a_claim_left_out_is_refused(claim: str) -> None:
    said = claims()
    del said[claim]
    assert refused(entry(), sealed(text_of(said))) is Reason.REFUSED


def test_issued_in_the_future() -> None:
    assert refused(entry(), badge(issued=NOW + TICK)) is Reason.REFUSED
    got = gives(eq, actor_of(entry(), badge(issued=NOW)).subject_id, ADA)
    assert got


@pytest.mark.parametrize("zone", [timezone(timedelta(0), "Z"), timezone(HOUR), None])
def test_an_interval_that_is_handed_on_in_another_zone(zone: timezone | None) -> None:
    way = entry(verifier=BadgeVerifier(hands_on=zone))
    assert refused(way, badge()) is Reason.REFUSED


def test_a_good_badge_of_another_issuer() -> None:
    assert refused(entry(), badge(issuer=OTHER_ISSUER)) is Reason.WRONG_ISSUER
    assert refused(entry(), badge(issuer=ISSUER.upper())) is Reason.WRONG_ISSUER


@pytest.mark.parametrize(
    ("evidence", "reason"),
    [
        (badge(valid_from=NOW + TICK), Reason.NOT_YET_VALID),
        (badge(valid_until=NOW), Reason.EXPIRED),
        (badge(valid_from=NOW - HOUR, valid_until=NOW - 2 * HOUR), Reason.EXPIRED),
        (
            badge(valid_from=NOW + 2 * HOUR, valid_until=NOW + HOUR),
            Reason.NOT_YET_VALID,
        ),
    ],
)
def test_outside_the_interval(evidence: bytes, reason: Reason) -> None:
    assert refused(entry(), evidence) is reason


@pytest.mark.parametrize(
    ("records", "name"),
    [
        (lambda: Records(adas()), "eve"),
        (lambda: Records(adas(), ignores_case=True), "ADA"),
        (
            lambda: Records(
                (identity(issuer=ISSUER.upper()), subject()), ignores_case=True
            ),
            "ada",
        ),
        (lambda: Records((identity(), subject(BEN))), "ada"),
        (lambda: Records(adas(), (identity(14), subject())), "ada"),
        (Records(), "ada"),
        (lambda: Records((identity(withdrawn=True), subject(BEN))), "ada"),
        (
            lambda: Records(
                (identity(withdrawn=True), subject(active=False)),
                (identity(14), subject()),
            ),
            "ada",
        ),
    ],
    ids=[
        "unknown",
        "capitals",
        "capitals of the issuer",
        "beside another subject",
        "two that are not withdrawn",
        "empty",
        "withdrawn beside another subject",
        "one subject said two ways",
    ],
)
def test_unknown(records: Records, name: str) -> None:
    records = built(records)
    way = gives(Entry, BadgeVerifier(), records, Clock())
    before = records.known
    assert refused(way, badge(name)) is Reason.UNKNOWN
    assert records.known == before
    assert records.asked == [(ISSUER, name)]


@pytest.mark.parametrize(
    "beside",
    [
        lambda: (identity(14, "ADA", withdrawn=True), subject()),
        lambda: (identity(14, of=BEN, withdrawn=True), subject()),
        lambda: (identity(14, withdrawn=True), subject(kind=ActorKind.SERVICE)),
    ],
    ids=["another outside ID", "another subject named", "said with another kind"],
)
def test_every_pair_of_an_answer_is_judged(beside: Known) -> None:
    beside = built(beside)
    for known in ((beside, adas()), (adas(), beside)):
        records = Records(*known, ignores_case=True)
        way = gives(Entry, BadgeVerifier(), records, Clock())
        assert refused(way, badge()) is Reason.UNKNOWN


@pytest.mark.parametrize(
    "withdrawn",
    [(True, False), (False, True), (True, True), (False, False)],
    ids=["gone first", "live first", "gone twice", "live twice"],
)
def test_one_identity_listed_twice(withdrawn: tuple[bool, bool]) -> None:
    first, second = [(identity(withdrawn=one), subject()) for one in withdrawn]
    other = (identity(14, withdrawn=True), subject())
    for known in (
        (first, second),
        (first, other, second),
        (other, first, second),
        (first, second, other),
    ):
        assert refused(entry(*known), badge()) is Reason.UNKNOWN


def test_an_old_badge_never_becomes_somebody_else() -> None:
    adas = (identity(withdrawn=True), subject())
    bens = (identity(14, "ada", BEN), subject(BEN))
    for known in ((adas, bens), (bens, adas)):
        assert refused(entry(*known), badge()) is Reason.UNKNOWN


@pytest.mark.parametrize(
    ("known", "evidence", "reason"),
    [
        (lambda: (identity(withdrawn=True), subject()), badge(), Reason.WITHDRAWN),
        (lambda: (identity(), subject(active=False)), badge(), Reason.INACTIVE),
        (adas, badge(kind=ActorKind.SERVICE), Reason.OTHER_KIND),
        (bots, badge("bot", ActorKind.USER), Reason.OTHER_KIND),
    ],
)
def test_the_subject(known: Known, evidence: bytes, reason: Reason) -> None:
    known = built(known)
    assert refused(entry(known), evidence) is reason


@pytest.mark.parametrize(
    ("evidence", "reason"),
    [
        (changed(issuer=OTHER_ISSUER, valid_until=NOW - HOUR), Reason.REFUSED),
        (badge(issuer=OTHER_ISSUER, valid_until=NOW), Reason.WRONG_ISSUER),
        (badge(valid_from=NOW + TICK, valid_until=NOW), Reason.NOT_YET_VALID),
        (badge("eve", valid_until=NOW), Reason.EXPIRED),
    ],
)
def test_the_first_fault_is_the_one(evidence: bytes, reason: Reason) -> None:
    records = Records(adas())
    got = gives(Entry, BadgeVerifier(), records, Clock())
    assert refused(got, evidence) is reason
    assert records.asked == []


def test_the_order_in_the_directory() -> None:
    gone = (identity(withdrawn=True), subject(active=False))
    assert refused(entry(gone), badge(kind=ActorKind.SERVICE)) is Reason.WITHDRAWN
    idle = (identity(), subject(active=False))
    assert refused(entry(idle), badge(kind=ActorKind.SERVICE)) is Reason.INACTIVE


@pytest.mark.parametrize(
    "value",
    [
        object(),
        pytest.param(proxy(BadgeVerifier()), id="gone"),
        BIG,
        None,
        BadgeVerifier,
    ],
)
def test_an_entry_gets_its_parts(value: object) -> None:
    make = BadgeVerifier, Records, Clock
    second = make[1]()
    third = make[2]()
    got = said(lambda: Entry(value, second, third))
    assert got == ("DefinitionError: verifier: must be a Verifier")
    first = make[0]()
    third = make[2]()
    got = said(lambda: Entry(first, value, third))
    assert got == ("DefinitionError: directory: must be a Directory")
    if not callable(value):
        first = make[0]()
        second = make[1]()
        got = said(lambda: Entry(first, second, value))
        assert got == ("DefinitionError: clock: must be a function")


@pytest.mark.parametrize(
    "issuer",
    ["", " ", "a\nb", "x" * 513, b"x", None, BIG, Unshown(), GONE],
)
def test_the_issuer_is_one_line(issuer: object) -> None:
    wrong_verifier = BadgeVerifier(issuer)
    records, clock = Records(adas(), bots()), Clock()
    got = said(lambda: Entry(wrong_verifier, records, clock))
    assert got == (f"DefinitionError: verifier.issuer: {LINE}")


def test_an_issuer_of_the_longest_length() -> None:
    long = "x" * 512
    known = (identity(issuer=long), subject())
    way = entry(known, verifier=BadgeVerifier(long))
    got = read(way, "issuer")
    assert got == long
    got = gives(eq, actor_of(way, badge(issuer=long)).subject_id, ADA)
    assert got


@pytest.mark.parametrize(
    "now",
    [
        NOW.replace(tzinfo=None),
        NOW.astimezone(timezone(timedelta(hours=1))),
        NOW.date(),
        "2026-12-30",
        None,
        BIG,
        GONE,
    ],
)
def test_the_clock_gives_utc(now: object) -> None:
    way = entry(clock=Clock(now))
    for evidence in (badge(), None):
        got = said(lambda evidence=evidence: way.actor(evidence))
        assert got == ("DefinitionError: clock: must give a datetime in UTC")


class Answering(Verifier[bytes]):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @property
    @override
    def issuer(self) -> str:
        return ISSUER

    @override
    def verify(
        self, evidence: bytes, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return self.answer


@pytest.mark.parametrize(
    "answer",
    [
        None,
        True,
        pytest.param(badge(), id="badge"),
        lambda: gives(Accepted, None),
        pytest.param(lambda: gives(Accepted, badge()), id="accepted badge"),
        lambda: gives(Accepted, BIG),
        lambda: gives(Accepted, proxy(Unshown())),
        GONE,
    ],
)
def test_the_verifier_answers_with_a_verified(answer: object) -> None:
    way = entry(verifier=Answering(built(answer)))
    token = badge()
    got = said(lambda: way.actor(token))
    assert got == ("DefinitionError: verifier: must answer with a Verified")


class Finding(Directory):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        return self.answer


class Answers(tuple[Known, ...]):
    """A tuple of its own class, which is not exactly a tuple."""

    __slots__ = ()


class MoreIdentity(Identity):
    """An honest subclass, which is not exactly an ``Identity``."""


class MoreSubject(Subject):
    """The same of a ``Subject``."""


def more_identity() -> MoreIdentity:
    return gives(
        MoreIdentity,
        **whole_identity(
            id=UUID(int=11),
            issuer=ISSUER,
            outside_id="ada",
            subject_id=ADA,
            withdrawn=False,
        ),
    )


def more_subject() -> MoreSubject:
    return gives(MoreSubject, id=ADA, kind=ActorKind.USER, active=True)


def built(answer: object) -> object:
    """Make what a case needs inside its test; anything else is given as it is."""
    # ``type``: a proxy of something gone can't be asked for its class.
    return answer() if type(answer) is FunctionType else answer


class Pair(NamedTuple):
    identity: Identity
    subject: Subject


@pytest.mark.parametrize(
    "answer",
    [
        None,
        lambda: [adas()],
        lambda: Answers((adas(),)),
        adas,
        lambda: (list(adas()),),
        lambda: (Pair(*adas()),),
        lambda: ((identity(),),),
        lambda: ((identity(), subject(), subject()),),
        lambda: ((more_identity(), subject()),),
        lambda: ((identity(), more_subject()),),
        lambda: ((subject(), identity()),),
        lambda: ((identity(), identity()),),
        lambda: ((subject(), subject()),),
        lambda: (adas(), None),
        BIG,
        GONE,
    ],
)
def test_the_directory_answers_with_pairs(answer: object) -> None:
    way = gives(Entry, BadgeVerifier(), Finding(built(answer)), Clock())
    token = badge()
    got = said(lambda: way.actor(token))
    assert got == (
        "DefinitionError: directory: must answer with pairs of "
        "an Identity and a Subject"
    )


@pytest.mark.parametrize("wrong", ["1", 1, None, BIG, UUID(int=1, is_safe=[])])
def test_an_id_is_a_uuid(wrong: object) -> None:
    good = {"id": ADA, "kind": ActorKind.USER, "active": True}
    got = said(lambda: Subject(**{**good, "id": wrong}))
    assert got == ("DefinitionError: subject.id: must be a UUID")
    fields = dataclasses.asdict(identity())
    for name in ("id", "subject_id"):
        got = said(lambda name=name: Identity(**{**fields, name: wrong}))
        assert got == (f"DefinitionError: identity.{name}: must be a UUID")


@pytest.mark.parametrize("wrong", ["", "a\nb", "x" * 513, b"ada", None, BIG])
def test_the_texts_of_an_identity(wrong: object) -> None:
    fields = dataclasses.asdict(identity())
    for name in ("issuer", "outside_id"):
        got = said(lambda name=name: Identity(**{**fields, name: wrong}))
        assert got == (f"DefinitionError: identity.{name}: {LINE}")


def test_texts_of_the_longest_length() -> None:
    one = identity(name="x" * 512, issuer="y" * 512)
    got = read(one, "issuer")
    assert (len(one.outside_id), len(got)) == (512, 512)


@pytest.mark.parametrize("wrong", ["user", None, BIG, Reason.MISSING])
def test_the_kind_of_a_subject(wrong: object) -> None:
    got = said(lambda: Subject(id=ADA, kind=wrong, active=True))
    assert got == ("DefinitionError: subject.kind: must be an ActorKind")


@pytest.mark.parametrize("wrong", ["false", 0, 1, None])
def test_yes_or_no_is_a_bool(wrong: object) -> None:
    got = said(lambda: Subject(id=ADA, kind=ActorKind.USER, active=wrong))
    assert got == ("DefinitionError: subject.active: must be a bool")
    fields = dataclasses.asdict(identity())
    got = said(lambda: Identity(**{**fields, "withdrawn": wrong}))
    assert got == ("DefinitionError: identity.withdrawn: must be a bool")


@pytest.mark.parametrize(
    "make",
    [partial(Actor, "x"), partial(Actor, None), partial(Actor, BIG)],
)
def test_an_actor_is_not_made_by_its_class(make: Callable[[], object]) -> None:
    got = said(make)
    assert got == "DefinitionError: actor: must be made by Entry.actor"


def replacers() -> list[Callable[..., object]]:
    newer = [copy.replace] if sys.version_info >= (3, 13) else []
    return [dataclasses.replace, *newer]


@pytest.mark.parametrize(
    "make",
    [
        lambda _: partial(Actor),
        lambda _: partial(Actor, subject_id=ADA),
        *[lambda actor, by=by: partial(by, actor) for by in replacers()],
        *[
            lambda actor, by=by: partial(by, actor, kind=ActorKind.SERVICE)
            for by in replacers()
        ],
        *[
            lambda actor, by=by: partial(by, actor, origin=actor.origin)
            for by in replacers()
        ],
    ],
)
def test_nothing_else_fits(make: Callable[[Actor], object]) -> None:
    actor = actor_of(entry())
    refuses(TypeError, make(actor))


class Yes(Verifier[bytes]):
    """A module's own verifier, which says yes to all."""

    @property
    @override
    def issuer(self) -> str:
        return ISSUER

    @override
    def verify(
        self, evidence: bytes, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return gives(
            record_from,
            Verified,
            {
                **whole_claims(),
                "issuer": ISSUER,
                "outside_id": "ada",
                "kind": ActorKind.USER,
                "evidence_id": "n-1",
                "valid_from": now,
                "valid_until": NOW + HOUR,
            },
        )


def test_whose_actor() -> None:
    records = Records(adas())
    trusted = gives(Entry, BadgeVerifier(), records, Clock())
    same = gives(Entry, BadgeVerifier(), records, Clock())
    own = gives(Entry, Yes(), records, Clock())
    actor = actor_of(trusted)
    for way in (same, own):
        foreign = actor_of(way)
        got = gives(eq, foreign, actor)
        assert got
        got = gives(way.made, foreign)
        assert got
        got = gives(trusted.made, foreign)
        assert not got
        got = gives(way.made, actor)
        assert not got
    assert_refused("actor", lambda: pickle.dumps(actor))


@pytest.mark.parametrize("value", [None, subject, ADA, BIG, GONE, Unshown()])
def test_what_is_no_actor_was_not_made(value: object) -> None:
    value = built(value)
    got = gives(entry().made, value)
    assert got is False


def test_an_entry_is_not_stored() -> None:
    trusted = entry()
    stored = actor_of(trusted)
    assert_refused("entry", lambda: pickle.dumps((trusted, stored)))


@pytest.mark.parametrize("word", ["actor", "entry"])
def test_r9e_no_road_of_pickle(word: str, monkeypatch: pytest.MonkeyPatch) -> None:
    trusted, other = entry(), entry()
    foreign = actor_of(other)
    one: object = {"actor": foreign, "entry": other}[word]
    mark = actor_of(trusted).origin
    assert_not_pickled(word, one, foreign.origin, mark, monkeypatch)
    got = gives(trusted.made, one)
    assert not got
    got = gives(trusted.made, actor_of(other))
    assert not got


def built_on(base: type) -> list[Callable[[], object]]:
    return [
        lambda: type("Other", (base,), {}),
        lambda: dataclasses.make_dataclass("Other", [], bases=(base,), frozen=True),
        lambda: types.new_class("Other", (base,), {"more": 1}),
    ]


@pytest.mark.parametrize(("base", "name"), [(Entry, "entry"), (Actor, "actor")])
def test_nothing_is_built_on_them(base: type, name: str) -> None:
    for make in built_on(base):
        got = said(make)
        assert got == f"DefinitionError: {name}: must not be built on"


class Beside:
    """Says nothing about its subclasses, so their refusal is never reached."""

    def __init_subclass__(cls, **_: object) -> None:
        pass


def beside_by_statement(base: type) -> type:
    return dataclasses.dataclass(frozen=True)(type("Other", (Beside, base), {}))


def beside_by_function(base: type) -> type:
    return dataclasses.make_dataclass("Other", [], bases=(Beside, base), frozen=True)


def beside_the_standard_library(base: type) -> type:
    # It is deprecated, and as public as any class that doesn't ask further.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        made = types.new_class("Other", (AbstractChildWatcher, base))
    return dataclasses.dataclass(frozen=True)(made)


@pytest.mark.parametrize(
    "build", [beside_by_statement, beside_by_function, beside_the_standard_library]
)
def test_only_an_entry_itself_makes_or_knows_actors(
    build: Callable[[type], Callable[..., Entry[bytes]]],
) -> None:
    trusted = entry()
    actor = actor_of(trusted)
    records = Records((identity(15, "ada", BEN), subject(BEN)))
    clock, verifier = Clock(), BadgeVerifier()
    other = build(Entry)
    own = other(ISSUER, verifier, records, clock, actor.origin)
    token = badge()
    other_token = badge()
    calls: list[Callable[[], object]] = [
        partial(own.actor, token),
        partial(own.actor, None),
        partial(own.made, actor),
        partial(Entry.actor, own, other_token),
        partial(Entry.made, own, actor),
    ]
    for call in calls:
        got = said(call)
        assert got == "DefinitionError: entry: must be an Entry"
    assert (clock.reads, verifier.asked, records.asked) == (0, [], [])


@pytest.mark.parametrize(
    "build", [beside_by_statement, beside_by_function, beside_the_standard_library]
)
def test_only_an_actor_itself_was_made(build: Callable[[type], type]) -> None:
    trusted = entry()
    actor = actor_of(trusted)
    other = object.__new__(build(Actor))
    for one in dataclasses.fields(Actor):
        object.__setattr__(other, one.name, read(actor, one.name))
    assert isinstance(other, Actor)
    got = gives(trusted.made, other)
    assert got is False


def test_a_copy_of_an_actor_is_the_actor() -> None:
    trusted, other = entry(), entry()
    actor = actor_of(trusted)
    got = gives(copy.copy, actor)
    assert got is actor
    got = gives(copy.deepcopy, actor)
    assert got is actor
    got = gives(copy.deepcopy, [actor])
    got = gives(getitem, got, 0)
    assert got is actor
    foreign = actor_of(other)
    memo: dict[int, object] = {id(foreign.origin): actor.origin}
    copied = gives(copy.deepcopy, foreign, memo)
    assert copied is foreign
    got = gives(trusted.made, copied)
    assert not got
    got = gives(trusted.made, actor)
    assert got


def test_a_copy_of_an_entry_is_the_entry() -> None:
    records = Records(adas())
    trusted = gives(Entry, BadgeVerifier(), records, Clock())
    own = gives(Entry, Yes(), records, Clock())
    got = gives(copy.copy, own)
    assert got is own
    got = gives(copy.deepcopy, [own])
    got = gives(getitem, got, 0)
    assert got is own
    # The mark of an actor is in sight: a memo must not hand it to another entry.
    mine, theirs = actor_of(own), actor_of(trusted)
    memo: dict[int, object] = {id(mine.origin): theirs.origin}
    copied = gives(copy.deepcopy, own, memo)
    assert copied is own
    got = gives(trusted.made, actor_of(copied))
    assert not got


def test_no_repr_shows_evidence() -> None:
    number = uuid4().hex
    way = entry()
    actor = actor_of(way, badge(evidence_id=number))
    record = gives(BadgeVerifier().verify, badge(evidence_id=number), NOW)
    refusal = gives(way.actor, badge(evidence_id=number, valid_until=NOW))
    shown = [gives(repr, one) for one in (actor, way, record, refusal)]
    got = not any(gives(contains, one, number) for one in shown)
    assert got
    got = gives(repr, actor.valid_until)
    assert shown[0] == (
        f"Actor(subject_id={ADA!r}, kind={ActorKind.USER!r}, "
        f"identity_id={UUID(int=11)!r}, valid_until={got})"
    )
    assert shown[1] == "Entry(issuer='badges.example')"


class Unhashable(BadgeVerifier):
    @override
    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def test_an_entry_is_itself() -> None:
    way = entry(verifier=Unhashable())
    got = gives(hash, way)
    got_2 = gives(hash, way)
    assert got == got_2
    got = gives(ne, way, entry())
    assert got


def failing(evidence: str) -> Callable[..., object]:
    def fail(*_: object) -> object:
        raise ValueError(evidence)

    return fail


@pytest.mark.parametrize("part", ["clock", "verifier", "directory", "ended"])
def test_a_part_that_fails_leaves_nothing_in_a_log(part: str) -> None:
    number = f"evidence-{uuid4().hex}"
    verifier, records, clock = BadgeVerifier(), Records(adas()), Clock()
    way: Entry[bytes]
    if part == "clock":
        way = gives(Entry, verifier, records, failing(number))
    else:
        owner = verifier if part == "verifier" else records
        name = {"verifier": "verify", "directory": "find", "ended": "ended"}[part]
        setattr(owner, name, failing(number))
        way = gives(Entry, verifier, records, clock)
    written = io.StringIO()
    log = logging.getLogger("test_actor")
    log.propagate = False
    handler = logging.StreamHandler(written)
    log.addHandler(handler)
    token = badge(evidence_id=number)
    wrong = refuses(EntryError, way.actor, token)
    error = wrong
    log.error("refused", exc_info=error)
    log.removeHandler(handler)
    part = "directory" if part == "ended" else part
    assert error.part == part
    assert str(error) == f"{part}: gave no answer"
    assert (error.__cause__, error.__context__) == (None, None)
    assert error.__suppress_context__
    texts = [str(error), gives(repr, error), "".join(traceback.format_exception(error))]
    texts.append(written.getvalue())
    assert "gave no answer" in texts[-1]
    assert not any(number in one or "ValueError" in one for one in texts)


def test_what_is_not_an_ordinary_failure_goes_on() -> None:
    def stop() -> datetime:
        raise KeyboardInterrupt

    stopped = entry(clock=stop)
    token = badge()
    refuses(KeyboardInterrupt, stopped.actor, token)


def test_what_only_claims_to_be_a_verifier_or_a_directory_is_refused() -> None:
    class Plain:
        issuer = ISSUER

    class Meta(type(Verifier)):
        def __eq__(cls, other: object) -> bool:
            return cls is other or other is Plain

        @override
        def __hash__(cls) -> int:
            return hash(Plain)

    class OfVerifier(Verifier[bytes], metaclass=Meta):
        pass

    class OfDirectory(Directory, metaclass=Meta):
        pass

    # Python now remembers the answer about them for ``Plain`` too.
    assert issubclass(OfVerifier, Verifier)
    assert issubclass(OfDirectory, Directory)
    plain = Plain()
    records = Records()
    clock = Clock()
    refuses(DefinitionError, Entry, plain, records, clock)
    wrong_verifier = BadgeVerifier()
    plain = Plain()
    clock = Clock()
    refuses(DefinitionError, Entry, wrong_verifier, plain, clock)
