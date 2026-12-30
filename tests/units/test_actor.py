"""Who acts: only an entry of the application says so."""

import contextlib
import copy
import dataclasses
import hashlib
import io
import logging
import pickle
import sys
import traceback
import types
import warnings
from asyncio import AbstractChildWatcher
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from typing import NamedTuple, override
from uuid import UUID, uuid4
from weakref import proxy

import pytest
from fixed import assert_fixed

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
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.fields import Accepted, DefinitionError, Rejected
from dotmac_core.record import record_from

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
TICK = timedelta(microseconds=1)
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


@dataclasses.dataclass(frozen=True)
class Badge:
    name: object
    kind: object
    number: str
    start: datetime
    end: datetime
    issued: datetime
    issuer: str
    extra: tuple[tuple[str, object], ...]
    seal: str = ""


def seal_of(badge: Badge) -> str:
    said = dataclasses.astuple(dataclasses.replace(badge, seal=""))
    return hashlib.sha256(f"key {said!r}".encode()).hexdigest()


def sealed(badge: Badge) -> Badge:
    return dataclasses.replace(badge, seal=seal_of(badge))


def badge(
    name: object = "ada", kind: object = ActorKind.USER, **other: object
) -> Badge:
    """A badge with a right seal, good for an hour before and after now."""
    good = Badge(name, kind, "n-1", NOW - HOUR, NOW + HOUR, NOW - HOUR, ISSUER, ())
    return sealed(dataclasses.replace(good, **other))


class Unshown:
    def __str__(self) -> str:
        raise RuntimeError


#: A reference to something that is gone: it can't even be asked for its class.
GONE = pytest.param(proxy(Unshown()), id="gone")


class BadgeVerifier(Verifier[Badge]):
    """Synthetic: a badge with a seal over all it says."""

    def __init__(self, issuer: object = ISSUER, *, as_written: bool = False) -> None:
        self.name = issuer
        self.as_written = as_written
        self.asked: list[datetime] = []

    @property
    @override
    def issuer(self) -> str:
        return self.name

    def _moment(self, one: object) -> object:
        # Only a zone of Python's own is asked anything; every other stays.
        if self.as_written or type(one) is not datetime:
            return one
        if type(one.tzinfo) is timezone:
            with contextlib.suppress(OverflowError):
                return one.astimezone(UTC)
        return one

    @override
    def verify(
        self, evidence: Badge, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        self.asked.append(now)
        # Before the seal: what isn't a name may not even be shown.
        if type(evidence) is not Badge:
            return Rejected((Forged(),))
        own: dict[str, object] = {
            "issuer": evidence.issuer,
            "outside_id": evidence.name,
            "kind": evidence.kind,
            "evidence_id": evidence.number,
            "valid_from": self._moment(evidence.start),
            "valid_until": self._moment(evidence.end),
        }
        given = [*own.items(), *evidence.extra]
        claims = dict(given)
        # A claim given twice could replace the one that was judged.
        if len(claims) != len(given):
            return Rejected((Forged(),))
        # The core's fields judge every claim before anything else looks at one.
        answer = record_from(Verified, claims)
        if isinstance(answer, Rejected):
            return answer
        issued = self._moment(evidence.issued)
        if (
            isinstance(DateTimeField().validate(issued), Rejected)
            or type(evidence.seal) is not str
            or evidence.seal != seal_of(evidence)
        ):
            return Rejected((Forged(),))
        if issued > now:
            return Rejected((IssuedInFuture(),))
        return answer


class Records(Directory):
    """Made up by the test."""

    def __init__(self, *known: Known, ignores_case: bool = False) -> None:
        self.known = known
        self.ignores_case = ignores_case
        self.asked: list[tuple[str, str]] = []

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
    return Subject(id=one, kind=kind, active=active)


def identity(
    number: int = 11,
    name: str = "ada",
    of: UUID = ADA,
    issuer: str = ISSUER,
    *,
    withdrawn: bool = False,
) -> Identity:
    return Identity(
        id=UUID(int=number),
        issuer=issuer,
        outside_id=name,
        subject_id=of,
        withdrawn=withdrawn,
    )


ADAS: Known = (identity(), subject())
BOTS: Known = (identity(12, "bot", BOT), subject(BOT, ActorKind.SERVICE))


def entry(
    *known: Known,
    verifier: Verifier[Badge] | None = None,
    clock: Callable[[], datetime] | None = None,
) -> Entry[Badge]:
    records = Records(*(known or (ADAS, BOTS)))
    return Entry(verifier or BadgeVerifier(), records, clock or Clock())


def actor_of(way: Entry[Badge], evidence: Badge | None = None) -> Actor:
    answer = way.actor(evidence or badge())
    assert isinstance(answer, Accepted), answer
    return answer.value


def refused(way: Entry[Badge], evidence: Badge | None) -> Reason:
    answer = way.actor(evidence)
    assert isinstance(answer, Rejected), answer
    (fault,) = answer.errors
    assert type(fault) is NotSignedIn
    return fault.reason


def said(make: Callable[[], object]) -> str:
    with pytest.raises(DefinitionError) as wrong:
        make()
    return str(wrong.value)


def test_the_two_kinds() -> None:
    assert [(one.name, one.value) for one in ActorKind] == [
        ("USER", "user"),
        ("SERVICE", "service"),
    ]


def test_a_person_and_a_program_by_the_same_entry() -> None:
    way = entry()
    person = actor_of(way)
    program = actor_of(
        way, badge("bot", ActorKind.SERVICE, number="n-2", end=NOW + TICK)
    )
    assert (person.subject_id, person.kind) == (ADA, ActorKind.USER)
    assert (person.identity_id, person.evidence_id) == (UUID(int=11), "n-1")
    assert person.valid_until == NOW + HOUR
    assert (program.subject_id, program.kind) == (BOT, ActorKind.SERVICE)
    assert (program.identity_id, program.evidence_id) == (UUID(int=12), "n-2")
    assert program.valid_until == NOW + TICK
    assert way.made(person)
    assert way.made(program)
    assert way.issuer == ISSUER


@pytest.mark.parametrize(
    "evidence",
    [badge(start=NOW), badge(end=NOW + TICK)],
    ids=["at valid_from", "just before valid_until"],
)
def test_the_first_and_the_last_moment(evidence: Badge) -> None:
    assert actor_of(entry(), evidence).subject_id == ADA


def test_two_issuers_may_use_the_same_outside_id() -> None:
    records = Records(ADAS, (identity(13, "ada", BEN, OTHER_ISSUER), subject(BEN)))
    one = Entry(BadgeVerifier(), records, Clock())
    other = Entry(BadgeVerifier(OTHER_ISSUER), records, Clock())
    assert actor_of(one).subject_id == ADA
    assert actor_of(other, badge(issuer=OTHER_ISSUER)).subject_id == BEN


def test_a_new_identity_for_the_same_pair() -> None:
    old = (identity(withdrawn=True), subject())
    new = (identity(14), subject())
    for known in ((old, new), (new, old)):
        actor = actor_of(entry(*known))
        assert (actor.subject_id, actor.identity_id) == (ADA, UUID(int=14))


def test_the_same_evidence_twice_gives_equal_actors() -> None:
    way = entry()
    one, other = actor_of(way), actor_of(way)
    assert one is not other
    assert one == other
    assert hash(one) == hash(other)


@pytest.mark.parametrize(
    "evidence",
    [
        badge(number="n-9"),
        badge(end=NOW + 2 * HOUR),
        badge("bot", ActorKind.SERVICE),
    ],
)
def test_other_evidence_gives_another_actor(evidence: Badge) -> None:
    way = entry()
    assert actor_of(way) != actor_of(way, evidence)


@pytest.mark.parametrize(
    ("first", "other"),
    [
        (ADAS, (identity(15), subject())),
        (ADAS, (identity(11, "ada", BEN), subject(BEN))),
        (ADAS, (identity(), subject(kind=ActorKind.SERVICE))),
    ],
    ids=["identity", "subject", "kind"],
)
def test_actors_differ_by_each_thing(first: Known, other: Known) -> None:
    kind = other[1].kind
    assert actor_of(entry(first)) != actor_of(entry(other), badge(kind=kind))


def test_answers_and_values_stay_as_they_are() -> None:
    assert_fixed(actor_of(entry()))
    assert_fixed(NotSignedIn(Reason.MISSING))
    assert_fixed(Forged())
    assert_fixed(IssuedInFuture())
    assert_fixed(subject())
    assert_fixed(identity())
    assert_fixed(entry())


def test_subject_and_identity_are_made_by_name_only() -> None:
    said_in_order: tuple[object, ...] = (ADA, ActorKind.USER, True)
    with pytest.raises(TypeError):
        Subject(*said_in_order)
    in_order: tuple[object, ...] = (ADA, ISSUER, "ada", ADA, False)
    with pytest.raises(TypeError):
        Identity(*in_order)


def test_the_entry_keeps_the_issuer_that_it_read() -> None:
    verifier = BadgeVerifier()
    way = entry(verifier=verifier)
    verifier.name = OTHER_ISSUER
    assert way.issuer == ISSUER
    assert actor_of(way).subject_id == ADA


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


def test_another_zone_turned_into_utc_by_the_verifier() -> None:
    lagos = timezone(timedelta(hours=1))
    way = entry()
    for start, end in ((NOW, NOW + HOUR), (NOW - HOUR, NOW + TICK)):
        evidence = badge(start=start.astimezone(lagos), end=end.astimezone(lagos))
        assert actor_of(way, evidence).valid_until == end
    early = badge(start=(NOW + TICK).astimezone(lagos))
    assert refused(way, early) is Reason.NOT_YET_VALID
    assert refused(way, badge(end=NOW.astimezone(lagos))) is Reason.EXPIRED


def test_no_evidence_asks_nobody() -> None:
    records, verifier = Records(ADAS), BadgeVerifier()
    way = Entry(verifier, records, Clock())
    assert refused(way, None) is Reason.MISSING
    assert verifier.asked == []
    assert records.asked == []


def changed(**other: object) -> Badge:
    return dataclasses.replace(badge(), **other)


@pytest.mark.parametrize(
    "evidence",
    [
        changed(name="bot"),
        changed(kind=ActorKind.SERVICE),
        changed(end=NOW + 2 * HOUR),
        badge(""),
        badge(None),
        badge(kind="user"),
        str(ADA),
        "administrator",
        badge(extra=(("role", "administrator"),)),
        badge(extra=(("tenant", 7),)),
        badge(extra=(("issuer", ISSUER),)),
        badge(extra=(("outside_id", "bot"),)),
        badge(extra=(("kind", ActorKind.SERVICE),)),
        badge(end=NOW, extra=(("valid_until", NOW + HOUR),)),
        badge(issued=NOW.replace(tzinfo=None)),
        changed(name=HUGE),
    ],
    ids=[
        "name",
        "kind",
        "end",
        "empty name",
        "no name",
        "kind as text",
        "bare ID",
        "word",
        "role",
        "tenant",
        "issuer twice",
        "outside ID twice",
        "kind twice",
        "expiry twice",
        "naive issue date",
        "huge name",
    ],
)
def test_the_verifier_refuses(evidence: Badge) -> None:
    records = Records(ADAS)
    way = Entry(BadgeVerifier(), records, Clock())
    assert refused(way, evidence) is Reason.REFUSED
    assert records.asked == []


@dataclasses.dataclass(frozen=True)
class NoOffset(tzinfo):
    """A zone that says nothing: the time is as good as one without a zone."""

    @override
    def utcoffset(self, when: datetime | None) -> None:
        return None


class Unshowable:
    @override
    def __repr__(self) -> str:
        raise RuntimeError


#: Each is wrong for every claim.
WRONG: dict[str, object] = {
    "null": None,
    "huge": HUGE,
    "bytes": b"x",
    "empty": "",
    "naive": NOW.replace(tzinfo=None),
    "zone without offset": NOW.replace(tzinfo=NoOffset()),
    "before the first moment": datetime.min.replace(tzinfo=timezone(HOUR)),
    "cannot be shown": Unshowable(),
    "gone": proxy(Unshown()),
}


def with_wrong(claim: str, value: object) -> Badge:
    """A badge with one wrong claim, under the seal where one can be made."""
    wrong = dataclasses.replace(badge(), **{claim: value})
    with contextlib.suppress(Exception):
        return sealed(wrong)
    return wrong


@pytest.mark.parametrize(
    "claim", ["name", "kind", "number", "start", "end", "issued", "issuer", "seal"]
)
@pytest.mark.parametrize("wrong", list(WRONG))
def test_any_wrong_claim_is_refused(claim: str, wrong: str) -> None:
    records = Records(ADAS)
    way = Entry(BadgeVerifier(), records, Clock())
    value = WRONG[wrong]
    evidence = (
        dataclasses.replace(badge(), seal=value)
        if claim == "seal"
        else with_wrong(claim, value)
    )
    assert refused(way, evidence) is Reason.REFUSED
    assert records.asked == []


def test_issued_in_the_future() -> None:
    assert refused(entry(), badge(issued=NOW + TICK)) is Reason.REFUSED
    assert actor_of(entry(), badge(issued=NOW)).subject_id == ADA


@pytest.mark.parametrize(
    "zone", [timezone(timedelta(0), "Z"), timezone(timedelta(hours=1)), None]
)
def test_an_interval_that_is_handed_on_in_another_zone(zone: timezone | None) -> None:
    way = entry(verifier=BadgeVerifier(as_written=True))
    start = badge(start=(NOW - HOUR).replace(tzinfo=zone))
    end = badge(end=(NOW + HOUR).replace(tzinfo=zone))
    assert refused(way, start) is Reason.REFUSED
    assert refused(way, end) is Reason.REFUSED


def test_a_good_badge_of_another_issuer() -> None:
    assert refused(entry(), badge(issuer=OTHER_ISSUER)) is Reason.WRONG_ISSUER
    assert refused(entry(), badge(issuer=ISSUER.upper())) is Reason.WRONG_ISSUER


@pytest.mark.parametrize(
    ("evidence", "reason"),
    [
        (badge(start=NOW + TICK), Reason.NOT_YET_VALID),
        (badge(end=NOW), Reason.EXPIRED),
        (badge(start=NOW - HOUR, end=NOW - 2 * HOUR), Reason.EXPIRED),
        (badge(start=NOW + 2 * HOUR, end=NOW + HOUR), Reason.NOT_YET_VALID),
    ],
)
def test_outside_the_interval(evidence: Badge, reason: Reason) -> None:
    assert refused(entry(), evidence) is reason


@pytest.mark.parametrize(
    ("records", "evidence"),
    [
        (Records(ADAS), badge("eve")),
        (Records(ADAS, ignores_case=True), badge("ADA")),
        (
            Records((identity(issuer=ISSUER.upper()), subject()), ignores_case=True),
            badge(),
        ),
        (Records((identity(), subject(BEN))), badge()),
        (Records(ADAS, (identity(14), subject())), badge()),
        (Records(), badge()),
        (Records((identity(withdrawn=True), subject(BEN))), badge()),
        (
            Records(
                (identity(withdrawn=True), subject(active=False)),
                (identity(14), subject()),
            ),
            badge(),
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
def test_unknown(records: Records, evidence: Badge) -> None:
    way = Entry(BadgeVerifier(), records, Clock())
    before = records.known
    assert refused(way, evidence) is Reason.UNKNOWN
    assert records.known == before
    assert records.asked == [(ISSUER, evidence.name)]


def test_an_old_badge_never_becomes_somebody_else() -> None:
    adas = (identity(withdrawn=True), subject())
    bens = (identity(14, "ada", BEN), subject(BEN))
    for known in ((adas, bens), (bens, adas)):
        assert refused(entry(*known), badge()) is Reason.UNKNOWN


@pytest.mark.parametrize(
    ("known", "evidence", "reason"),
    [
        ((identity(withdrawn=True), subject()), badge(), Reason.WITHDRAWN),
        ((identity(), subject(active=False)), badge(), Reason.INACTIVE),
        (ADAS, badge(kind=ActorKind.SERVICE), Reason.OTHER_KIND),
        (BOTS, badge("bot", ActorKind.USER), Reason.OTHER_KIND),
    ],
)
def test_the_subject(known: Known, evidence: Badge, reason: Reason) -> None:
    assert refused(entry(known), evidence) is reason


@pytest.mark.parametrize(
    ("evidence", "reason"),
    [
        (changed(issuer=OTHER_ISSUER, end=NOW - HOUR), Reason.REFUSED),
        (badge(issuer=OTHER_ISSUER, end=NOW), Reason.WRONG_ISSUER),
        (badge(start=NOW + TICK, end=NOW), Reason.NOT_YET_VALID),
        (badge("eve", end=NOW), Reason.EXPIRED),
    ],
)
def test_the_first_fault_is_the_one(evidence: Badge, reason: Reason) -> None:
    records = Records(ADAS)
    assert refused(Entry(BadgeVerifier(), records, Clock()), evidence) is reason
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
    assert said(lambda: Entry(value, make[1](), make[2]())) == (
        "verifier: must be a Verifier"
    )
    assert said(lambda: Entry(make[0](), value, make[2]())) == (
        "directory: must be a Directory"
    )
    if not callable(value):
        assert said(lambda: Entry(make[0](), make[1](), value)) == (
            "clock: must be a function"
        )


@pytest.mark.parametrize(
    "issuer",
    ["", " ", "a\nb", "x" * 513, b"x", None, BIG, Unshown(), GONE],
)
def test_the_issuer_is_one_line(issuer: object) -> None:
    assert said(lambda: entry(verifier=BadgeVerifier(issuer))) == (
        f"verifier.issuer: {LINE}"
    )


def test_an_issuer_of_the_longest_length() -> None:
    long = "x" * 512
    known = (identity(issuer=long), subject())
    way = entry(known, verifier=BadgeVerifier(long))
    assert way.issuer == long
    assert actor_of(way, badge(issuer=long)).subject_id == ADA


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
        assert said(lambda evidence=evidence: way.actor(evidence)) == (
            "clock: must give a datetime in UTC"
        )


class Answering(Verifier[Badge]):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @property
    @override
    def issuer(self) -> str:
        return ISSUER

    @override
    def verify(
        self, evidence: Badge, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return self.answer


@pytest.mark.parametrize(
    "answer",
    [
        None,
        True,
        badge(),
        Accepted(None),
        Accepted(badge()),
        Accepted(BIG),
        Accepted(proxy(Unshown())),
        GONE,
    ],
)
def test_the_verifier_answers_with_a_verified(answer: object) -> None:
    way = entry(verifier=Answering(answer))
    assert said(lambda: way.actor(badge())) == ("verifier: must answer with a Verified")


class Finding(Directory):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        return self.answer


class Pair(NamedTuple):
    identity: Identity
    subject: Subject


@pytest.mark.parametrize(
    "answer",
    [
        None,
        [ADAS],
        ADAS,
        (list(ADAS),),
        (Pair(*ADAS),),
        ((identity(),),),
        ((identity(), subject(), subject()),),
        ((subject(), identity()),),
        ((identity(), identity()),),
        ((subject(), subject()),),
        (ADAS, None),
        BIG,
        GONE,
    ],
)
def test_the_directory_answers_with_pairs(answer: object) -> None:
    way = Entry(BadgeVerifier(), Finding(answer), Clock())
    assert said(lambda: way.actor(badge())) == (
        "directory: must answer with pairs of an Identity and a Subject"
    )


@pytest.mark.parametrize("wrong", ["1", 1, None, BIG, UUID(int=1, is_safe=[])])
def test_an_id_is_a_uuid(wrong: object) -> None:
    good = {"id": ADA, "kind": ActorKind.USER, "active": True}
    assert said(lambda: Subject(**{**good, "id": wrong})) == (
        "subject.id: must be a UUID"
    )
    fields = dataclasses.asdict(identity())
    for name in ("id", "subject_id"):
        assert said(lambda name=name: Identity(**{**fields, name: wrong})) == (
            f"identity.{name}: must be a UUID"
        )


@pytest.mark.parametrize("wrong", ["", "a\nb", "x" * 513, b"ada", None, BIG])
def test_the_texts_of_an_identity(wrong: object) -> None:
    fields = dataclasses.asdict(identity())
    for name in ("issuer", "outside_id"):
        assert said(lambda name=name: Identity(**{**fields, name: wrong})) == (
            f"identity.{name}: {LINE}"
        )


def test_texts_of_the_longest_length() -> None:
    one = identity(name="x" * 512, issuer="y" * 512)
    assert (len(one.outside_id), len(one.issuer)) == (512, 512)


@pytest.mark.parametrize("wrong", ["user", None, BIG, Reason.MISSING])
def test_the_kind_of_a_subject(wrong: object) -> None:
    assert said(lambda: Subject(id=ADA, kind=wrong, active=True)) == (
        "subject.kind: must be an ActorKind"
    )


@pytest.mark.parametrize("wrong", ["false", 0, 1, None])
def test_yes_or_no_is_a_bool(wrong: object) -> None:
    assert said(lambda: Subject(id=ADA, kind=ActorKind.USER, active=wrong)) == (
        "subject.active: must be a bool"
    )
    fields = dataclasses.asdict(identity())
    assert said(lambda: Identity(**{**fields, "withdrawn": wrong})) == (
        "identity.withdrawn: must be a bool"
    )


@pytest.mark.parametrize(
    "make",
    [lambda: Actor("x"), lambda: Actor(None), lambda: Actor(BIG)],
)
def test_an_actor_is_not_made_by_its_class(make: Callable[[], object]) -> None:
    assert said(make) == "actor: must be made by Entry.actor"


def replacers() -> list[Callable[..., object]]:
    newer = [copy.replace] if sys.version_info >= (3, 13) else []
    return [dataclasses.replace, *newer]


@pytest.mark.parametrize(
    "make",
    [
        lambda _: Actor(),
        lambda _: Actor(subject_id=ADA),
        *[lambda actor, by=by: by(actor) for by in replacers()],
        *[lambda actor, by=by: by(actor, kind=ActorKind.SERVICE) for by in replacers()],
        *[lambda actor, by=by: by(actor, origin=actor.origin) for by in replacers()],
    ],
)
def test_nothing_else_fits(make: Callable[[Actor], object]) -> None:
    actor = actor_of(entry())
    with pytest.raises(TypeError):
        make(actor)


class Yes(Verifier[Badge]):
    """A module's own verifier, which says yes to all."""

    @property
    @override
    def issuer(self) -> str:
        return ISSUER

    @override
    def verify(
        self, evidence: Badge, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return record_from(
            Verified,
            {
                "issuer": ISSUER,
                "outside_id": "ada",
                "kind": ActorKind.USER,
                "evidence_id": "n-1",
                "valid_from": now,
                "valid_until": NOW + HOUR,
            },
        )


def test_whose_actor() -> None:
    records = Records(ADAS)
    trusted = Entry(BadgeVerifier(), records, Clock())
    same = Entry(BadgeVerifier(), records, Clock())
    own = Entry(Yes(), records, Clock())
    actor = actor_of(trusted)
    for way in (same, own):
        foreign = actor_of(way)
        assert foreign == actor
        assert way.made(foreign)
        assert not trusted.made(foreign)
        assert not way.made(actor)
    stored = pickle.loads(pickle.dumps(actor))  # noqa: S301
    assert stored == actor
    assert not trusted.made(stored)


@pytest.mark.parametrize("value", [None, subject(), ADA, BIG, GONE, Unshown()])
def test_what_is_no_actor_was_not_made(value: object) -> None:
    assert entry().made(value) is False


def test_an_entry_loaded_from_storage_is_another_one() -> None:
    trusted = entry()
    stored: tuple[Entry[Badge], Actor] = pickle.loads(  # noqa: S301
        pickle.dumps((trusted, actor_of(trusted)))
    )
    loaded, actor = stored
    assert loaded.made(actor)
    assert not trusted.made(actor)
    assert not loaded.made(actor_of(trusted))


def built_on(base: type) -> list[Callable[[], object]]:
    return [
        lambda: type("Other", (base,), {}),
        lambda: dataclasses.make_dataclass("Other", [], bases=(base,), frozen=True),
        lambda: types.new_class("Other", (base,), {"more": 1}),
    ]


@pytest.mark.parametrize(("base", "name"), [(Entry, "entry"), (Actor, "actor")])
def test_nothing_is_built_on_them(base: type, name: str) -> None:
    for make in built_on(base):
        assert said(make) == f"{name}: must not be built on"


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
    build: Callable[[type], Callable[..., Entry[Badge]]],
) -> None:
    trusted = entry()
    actor = actor_of(trusted)
    records = Records((identity(15, "ada", BEN), subject(BEN)))
    clock, verifier = Clock(), BadgeVerifier()
    other = build(Entry)
    own = other(ISSUER, verifier, records, clock, actor.origin)
    calls: list[Callable[[], object]] = [
        lambda: own.actor(badge()),
        lambda: own.actor(None),
        lambda: own.made(actor),
        lambda: Entry.actor(own, badge()),
        lambda: Entry.made(own, actor),
    ]
    for call in calls:
        assert said(call) == "entry: must be an Entry"
    assert (clock.reads, verifier.asked, records.asked) == (0, [], [])


@pytest.mark.parametrize(
    "build", [beside_by_statement, beside_by_function, beside_the_standard_library]
)
def test_only_an_actor_itself_was_made(build: Callable[[type], type]) -> None:
    trusted = entry()
    actor = actor_of(trusted)
    other = object.__new__(build(Actor))
    for one in dataclasses.fields(Actor):
        object.__setattr__(other, one.name, getattr(actor, one.name))
    assert isinstance(other, Actor)
    assert trusted.made(other) is False


def test_a_copy_of_an_actor_is_the_actor() -> None:
    trusted, other = entry(), entry()
    actor = actor_of(trusted)
    assert copy.copy(actor) is actor
    assert copy.deepcopy(actor) is actor
    assert copy.deepcopy([actor])[0] is actor
    foreign = actor_of(other)
    memo: dict[int, object] = {id(foreign.origin): actor.origin}
    copied = copy.deepcopy(foreign, memo)
    assert copied is foreign
    assert not trusted.made(copied)
    assert trusted.made(actor)


def test_a_copy_of_an_entry_is_the_entry() -> None:
    records = Records(ADAS)
    trusted = Entry(BadgeVerifier(), records, Clock())
    own = Entry(Yes(), records, Clock())
    assert copy.copy(own) is own
    assert copy.deepcopy([own])[0] is own
    # The mark of an actor is in sight: a memo must not hand it to another entry.
    mine, theirs = actor_of(own), actor_of(trusted)
    memo: dict[int, object] = {id(mine.origin): theirs.origin}
    copied = copy.deepcopy(own, memo)
    assert copied is own
    assert not trusted.made(actor_of(copied))


def test_no_repr_shows_evidence() -> None:
    number = uuid4().hex
    way = entry()
    actor = actor_of(way, badge(number=number))
    record = BadgeVerifier().verify(badge(number=number), NOW)
    refusal = way.actor(badge(number=number, end=NOW))
    shown = [repr(one) for one in (actor, way, record, refusal)]
    assert not any(number in one for one in shown)
    assert shown[0] == (
        f"Actor(subject_id={ADA!r}, kind={ActorKind.USER!r}, "
        f"identity_id={UUID(int=11)!r}, valid_until={actor.valid_until!r})"
    )
    assert shown[1] == "Entry(issuer='badges.example')"


class Unhashable(BadgeVerifier):
    @override
    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def test_an_entry_is_itself() -> None:
    way = entry(verifier=Unhashable())
    assert hash(way) == hash(way)
    assert way != entry()


def failing(evidence: str) -> Callable[..., object]:
    def fail(*_: object) -> object:
        raise ValueError(evidence)

    return fail


@pytest.mark.parametrize("part", ["clock", "verifier", "directory"])
def test_a_part_that_fails_leaves_nothing_in_a_log(part: str) -> None:
    number = f"evidence-{uuid4().hex}"
    verifier, records, clock = BadgeVerifier(), Records(ADAS), Clock()
    way: Entry[Badge]
    if part == "clock":
        way = Entry(verifier, records, failing(number))
    else:
        owner = verifier if part == "verifier" else records
        name = "verify" if part == "verifier" else "find"
        setattr(owner, name, failing(number))
        way = Entry(verifier, records, clock)
    written = io.StringIO()
    log = logging.getLogger("test_actor")
    log.propagate = False
    handler = logging.StreamHandler(written)
    log.addHandler(handler)
    caught: list[EntryError] = []
    try:
        way.actor(badge(number=number))
    except EntryError as raised:
        log.exception("refused")
        caught.append(raised)
    finally:
        log.removeHandler(handler)
    (error,) = caught
    assert error.part == part
    assert str(error) == f"{part}: gave no answer"
    assert (error.__cause__, error.__context__) == (None, None)
    assert error.__suppress_context__
    texts = [str(error), repr(error), "".join(traceback.format_exception(error))]
    texts.append(written.getvalue())
    assert "gave no answer" in texts[-1]
    assert not any(number in one or "ValueError" in one for one in texts)


def test_what_is_not_an_ordinary_failure_goes_on() -> None:
    def stop() -> datetime:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        entry(clock=stop).actor(badge())
