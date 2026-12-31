"""The small world of K11a: every sign-in in it, worked out again from the paper.

``docs/K11a-actor.md``, "The small world". The reckoning here reads only what the
test wrote down about each identity, never the program's objects or parts. An
expected answer is plain things only; the program's answer is taken apart into them.
"""

from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from functools import cache, partial
from itertools import combinations, permutations, product
from typing import Any, NamedTuple, override
from unicodedata import normalize
from uuid import UUID

from fixed import anew, gives, said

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
TICK = timedelta(microseconds=1)
#: Letters that can be written composed or decomposed.
ADA_NAME, BOT_NAME = "ad\u00e1", "b\u00f3t"
ISSUER = "badg\u00e9s.example"
SECOND = "badg\u00e9s.second.example"
STRANGER = "other.example"
NOT_PAIRS = "directory: must answer with pairs of an Identity and a Subject"
USER, SERVICE = ActorKind.USER, ActorKind.SERVICE
KINDS = (USER, SERVICE)
#: The number of each person, and when each session of each starts and ends.
NUMBERS = {ADA_NAME: 1, BOT_NAME: 2}
STARTS = {
    name: NOW - timedelta(minutes=minutes)
    for name, minutes in ((ADA_NAME, 60), (BOT_NAME, 55))
}
ENDS = {
    (name, session): NOW + timedelta(minutes=minutes)
    for name, session, minutes in (
        (ADA_NAME, 1, 60),
        (ADA_NAME, 2, 80),
        (BOT_NAME, 1, 100),
        (BOT_NAME, 2, 40),
    )
}
#: Texts that look almost like another: each is another one.
NEAR: dict[str, Callable[[str], str]] = {
    "longer": lambda text: f"{text}2",
    "shorter": lambda text: text[:-1],
    "blank": lambda text: f"{text} ",
    "slash": lambda text: f"{text}/",
    "composed": lambda text: normalize("NFD", text),
    "capitals": str.upper,
    "front": lambda text: f"x{text}",
    "blank first": lambda text: f" {text}",
}
#: Two IDs can differ only at their end, or only at their start.
HIGH = 2**120

#: What can be wrong with one pair of an answer, each with and without withdrawal.
FLAWS = ("", "issuer", "outside", "named", "second", "said", "kind")


class Item(NamedTuple):
    flaw: str
    withdrawn: bool


ITEMS = tuple(Item(flaw, gone) for flaw in FLAWS for gone in (False, True))
GOOD = Item("", withdrawn=False)
GONE = Item("", withdrawn=True)


class Who(NamedTuple):
    """The subject that the directory means: its activity and kind."""

    active: bool
    kind: ActorKind


class Case(NamedTuple):
    """One sign-in as the test wrote it down: all that the answer depends on."""

    known: tuple[Item, ...] = (GOOD,)
    who: Who = Who(active=True, kind=USER)
    proved: ActorKind = USER
    evidence: str = "badge"  # or "none"
    verifier: str = "accepts"  # or "refuses", "fails", "stranger", "junk", a NEAR
    now: datetime = NOW
    clock: str = "tells"  # or "fails", "naive"
    directory: str = "tells"  # or "fails", or a kind of BROKEN
    name: str = ADA_NAME
    at: str = ISSUER  # the issuer of the entry
    broken: int = 0  # where the one stands that is no pair
    same: tuple[int, ...] = ()  # which pairs list one identity ID
    session: int = 1
    apart: str = "low"  # or "high": where the identity IDs of the pairs differ


def subject_of(item: Item, who: Who, name: str) -> tuple[int, bool, ActorKind]:
    """Who one pair of the answer speaks of: the number, activity and kind."""
    number = NUMBERS[name]
    if item.flaw == "second":
        return (number + 10, who.active, who.kind)
    if item.flaw == "second high":
        return (number + HIGH, who.active, who.kind)
    if item.flaw == "said":
        return (number, not who.active, who.kind)
    if item.flaw == "kind":
        return (number, who.active, SERVICE if who.kind is USER else USER)
    return (number, who.active, who.kind)


def identity_id(name: str, position: int, apart: str = "low") -> UUID:
    return UUID(int=100 * NUMBERS[name] + position * (HIGH if apart == "high" else 1))


@cache
def stored_pair(
    position: int,
    identity: tuple[UUID, str, str, UUID, bool],
    subject: tuple[UUID, ActorKind, bool],
) -> Known:
    """One pair as storage holds it: an object of its own for each place."""
    id_, issuer, outside, named, withdrawn = identity
    one, kind, active = subject
    assert position >= 0
    return (
        Identity(
            id=id_,
            issuer=anew(issuer),
            outside_id=anew(outside),
            subject_id=anew_id(named),
            withdrawn=withdrawn,
        ),
        Subject(id=anew_id(one), kind=kind, active=active),
    )


def anew_id(one: UUID) -> UUID:
    return UUID(int=one.int)


def answer_of(case: Case) -> tuple[Known, ...]:
    pairs: list[Known] = []
    for position, item in enumerate(case.known):
        number, active, kind = subject_of(item, case.who, case.name)
        part, _, near = item.flaw.partition(" ")
        named = number
        if part == "named":
            named = number + (HIGH if near == "high" else 20)
        issuer, outside = case.at, case.name
        if part == "issuer":
            issuer = NEAR[near](case.at) if near else STRANGER
        if part == "outside":
            outside = NEAR[near or "capitals"](case.name)
        if part == "split":
            # Glued together they are the same: split at another place.
            glued = case.at + case.name
            at = len(case.at) + (1 if near == "later" else -1)
            issuer, outside = glued[:at], glued[at:]
        listed = case.same[0] if position in case.same else position
        identity = (
            identity_id(case.name, listed, case.apart),
            issuer,
            outside,
            UUID(int=named),
            item.withdrawn,
        )
        pairs.append(stored_pair(position, identity, (UUID(int=number), kind, active)))
    return tuple(pairs)


#: What a directory may wrongly give in place of a pair, or of the whole tuple.
BROKEN = ("list", "short", "long", "swapped", "identity", "subject", "none", "whole")


def broken(pairs: tuple[Known, ...], kind: str, position: int) -> object:
    if kind == "whole":
        return list(pairs)
    identity, subject = pairs[position]
    wrong: dict[str, object] = {
        "list": [identity, subject],
        "short": (identity,),
        "long": (identity, subject, subject),
        "swapped": (subject, identity),
        "identity": (None, subject),
        "subject": (identity, None),
        "none": None,
    }
    return (*pairs[:position], wrong[kind], *pairs[position + 1 :])


def nobody(reason: str) -> tuple[str, str, str]:
    """A refusal, in plain things."""
    return ("Rejected", "NotSignedIn", reason)


def typed(value: object) -> tuple[type, object]:
    return (type(value), value)


def moment(value: datetime) -> tuple[type, datetime, bool]:
    return (type(value), value, value.tzinfo is UTC)


def taken_apart(answer: object) -> object:
    """The program's answer in plain things: each class exactly, each field."""
    if type(answer) is Rejected:
        errors: object = answer.errors
        if type(errors) is tuple and len(errors) == 1:
            one: object = errors[0]
            if type(one) is NotSignedIn and type(one.reason) is Reason:
                return nobody(one.reason.name)
    if type(answer) is Accepted:
        actor: object = answer.value
        if (
            type(actor) is Actor
            and type(actor.kind) is ActorKind
            and type(actor.origin) is object
        ):
            return (
                "Actor",
                typed(actor.subject_id),
                actor.kind.name,
                typed(actor.identity_id),
                typed(actor.evidence_id),
                moment(actor.valid_until),
            )
    return repr(answer)


def session_of(name: str, session: int) -> str:
    return f"session {session} of {name}"


@cache
def expected(case: Case) -> tuple[object, list[object]]:
    """The answer, and what the host is asked, in order: from the paper."""
    asked: list[object] = ["clock"]
    if case.clock != "tells":
        told = {
            "fails": "EntryError: clock: gave no answer",
            "naive": "DefinitionError: clock: must give a datetime in UTC",
        }
        return told[case.clock], asked
    if case.evidence == "none":
        return nobody("MISSING"), asked
    asked.append(("verify", case.name, case.now))
    wrong = of_the_evidence(case)
    if wrong is not None:
        return wrong, asked
    asked.append(("find", case.at, outside_of(case)))
    if case.directory == "fails":
        return "EntryError: directory: gave no answer", asked
    if case.directory in BROKEN:
        return f"DefinitionError: {NOT_PAIRS}", asked
    return judged(case), asked


def outside_of(case: Case) -> str:
    """The outside ID that the verifier finds in the evidence."""
    part, _, near = case.verifier.partition(" ")
    return NEAR[near](case.name) if part == "outside" else case.name


def of_the_evidence(case: Case) -> object:
    """What is wrong before anybody is looked up; ``None`` if nothing is."""
    by_verifier: dict[str, object] = {
        "fails": "EntryError: verifier: gave no answer",
        "refuses": nobody("REFUSED"),
        "junk": "DefinitionError: verifier: must answer with a Verified",
        "stranger": nobody("WRONG_ISSUER"),
        **dict.fromkeys(NEAR, nobody("WRONG_ISSUER")),
    }
    if case.verifier in by_verifier:
        return by_verifier[case.verifier]
    # An outside ID that only looks like a known one is looked up as it is.
    if case.now < STARTS[case.name]:
        return nobody("NOT_YET_VALID")
    return nobody("EXPIRED") if case.now >= ENDS[case.name, case.session] else None


def judged(case: Case) -> object:
    # The pairs speak of the name, not of one that looks like it.
    wrong_pair = outside_of(case) != case.name or any(
        i.flaw.partition(" ")[0] in ("issuer", "outside", "named", "split")
        for i in case.known
    )
    subjects = {subject_of(item, case.who, case.name) for item in case.known}
    if wrong_pair or case.same or len(subjects) != 1:
        return nobody("UNKNOWN")
    live = [at for at, item in enumerate(case.known) if not item.withdrawn]
    if not live:
        return nobody("WITHDRAWN")
    if len(live) > 1:
        return nobody("UNKNOWN")
    ((number, active, kind),) = subjects
    if not active:
        return nobody("INACTIVE")
    if kind is not case.proved:
        return nobody("OTHER_KIND")
    return (
        "Actor",
        typed(UUID(int=number)),
        "USER" if kind is USER else "SERVICE",
        typed(identity_id(case.name, live[0], case.apart)),
        typed(session_of(case.name, case.session)),
        moment(ENDS[case.name, case.session]),
    )


def verified(
    name: str, kind: ActorKind, issuer: str, session: int, outside: str
) -> Accepted[Verified]:
    made = gives(
        record_from,
        Verified,
        {
            "issuer": issuer,
            "outside_id": outside,
            "kind": kind,
            "evidence_id": session_of(name, session),
            "valid_from": STARTS[name],
            "valid_until": ENDS[name, session],
        },
    )
    assert isinstance(made, Accepted)
    return made


#: What a verifier can find: who it really is, and the outside ID that it says.
SAID = tuple(
    (name, session, outside)
    for name, session in ENDS
    for outside in (name, *(near(name) for near in NEAR.values()))
)
PROVED = {
    (outside, name, kind, issuer, session): verified(
        name, kind, issuer, session, outside
    )
    for name, session, outside in SAID
    for kind in KINDS
    for issuer in (ISSUER, SECOND, STRANGER, *(near(ISSUER) for near in NEAR.values()))
}


class Host(Verifier[str], Directory):
    """Verifier, directory and clock in one: it says what the case says now."""

    def __init__(self, issuer: str) -> None:
        self.name = issuer
        self.case = Case()
        self.stored: object = ()
        self.asked: list[object] = []
        self.answers: dict[tuple[object, ...], tuple[Known, ...]] = {}
        #: What happens while the host is asked at ``point``, before it answers.
        self.meanwhile: Callable[[], None] | None = None
        self.point = ""

    def interrupt(self, point: str) -> None:
        if self.meanwhile is None or point != self.point:
            return
        meanwhile, self.meanwhile = self.meanwhile, None
        saved = (self.case, self.stored, self.asked)
        self.asked = []
        meanwhile()
        self.case, self.stored, self.asked = saved

    def set(self, case: Case) -> None:
        self.case = case
        key = (case.known, case.who, case.name, case.at, case.same, case.apart)
        if key not in self.answers:
            self.answers[key] = answer_of(case)
        self.stored = self.answers[key]
        if case.directory in BROKEN:
            self.stored = broken(self.answers[key], case.directory, case.broken)
        self.asked.clear()

    @property
    @override
    def issuer(self) -> str:
        return self.name

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        self.asked.append(("verify", evidence, now))
        self.interrupt("verify")
        if self.case.verifier == "fails":
            raise RuntimeError
        if self.case.verifier == "refuses":
            return Rejected((Forged(),))
        if self.case.verifier == "junk":
            return Accepted(None)  # type: ignore[arg-type]
        issuer = self.name
        if self.case.verifier == "stranger":
            issuer = STRANGER
        elif self.case.verifier in NEAR:
            issuer = NEAR[self.case.verifier](issuer)
        outside = outside_of(self.case._replace(name=evidence))
        return PROVED[outside, evidence, self.case.proved, issuer, self.case.session]

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        self.asked.append(("find", issuer, outside_id))
        self.interrupt("find")
        if self.case.directory == "fails":
            raise RuntimeError
        return self.stored  # type: ignore[return-value]

    def clock(self) -> datetime:
        self.asked.append("clock")
        self.interrupt("clock")
        if self.case.clock == "fails":
            raise RuntimeError
        if self.case.clock == "naive":
            return self.case.now.replace(tzinfo=None)
        return self.case.now


class Door:
    """One entry with its host."""

    def __init__(self, issuer: str = ISSUER) -> None:
        self.host = Host(issuer)
        self.entry = gives(Entry, self.host, self.host, self.host.clock)
        self.actors: list[Actor] = []

    def signs_in(self, case: Case, right: object) -> tuple[object, list[object]]:
        self.host.set(case)
        evidence = None if case.evidence == "none" else case.name
        if isinstance(right, str):
            return said(self.entry.actor, evidence), list(self.host.asked)
        answer: object = gives(self.entry.actor, evidence)
        asked = list(self.host.asked)
        seen = taken_apart(answer)
        if type(answer) is Accepted and type(answer.value) is Actor:
            if gives(self.entry.made, answer.value) is not True:
                return "not made by its entry", asked
            self.actors.append(answer.value)
        return seen, asked


def lists(items: tuple[Item, ...], most: int) -> Iterable[tuple[Item, ...]]:
    for length in range(most + 1):
        yield from product(items, repeat=length)


WHOS = tuple(Who(active, kind) for active in (True, False) for kind in KINDS)


def directory_cases() -> Iterable[Case]:
    """Answers of up to three pairs, for a person and a service.

    The cut: of three, at least one is a right pair, or all three are wrong in
    one way. Up to two, every answer is here.
    """
    right = (GOOD, GONE)
    cut = (
        known
        for known in lists(ITEMS, 3)
        if len(known) < 3
        or any(item in right for item in known)
        or len({item.flaw for item in known}) == 1
    )
    for known, kind in product(cut, KINDS):
        yield Case(known=known, who=Who(active=True, kind=kind), proved=kind)
    # Inactive, or of the other kind: behind every answer of up to two pairs,
    for known, who, proved in product(lists(ITEMS, 2), WHOS, KINDS):
        yield Case(known=known, who=who, proved=proved)
    # and behind every good history of three.
    for known, who, proved in product(product((GOOD, GONE), repeat=3), WHOS, KINDS):
        yield Case(known=known, who=who, proved=proved)


def moments(name: str) -> tuple[datetime, ...]:
    start, end = STARTS[name], ENDS[name, 1]
    return (start - TICK, start, NOW, end - TICK, end, end + TICK)


def order_cases() -> Iterable[Case]:
    """Every fault of the evidence together with every other, at every moment."""
    stored = ((), (GOOD,), (GONE,))
    for evidence, verifier, at, known, active, proved, name in product(
        ("badge", "none"),
        ("accepts", "refuses", "fails", "stranger"),
        range(6),
        stored,
        (True, False),
        KINDS,
        NUMBERS,
    ):
        now = moments(name)[at]
        who = Who(active=active, kind=proved)
        yield Case(known, who, proved, evidence, verifier, now, name=name)
    for now, directory, clock, evidence in product(
        moments(ADA_NAME), ("tells", "fails"), ("tells", "fails"), ("badge", "none")
    ):
        yield Case(now=now, directory=directory, clock=clock, evidence=evidence)


def broken_cases() -> Iterable[Case]:
    """No pair, first, in the middle and last, beside good and withdrawn ones."""
    for length in (1, 2, 3):
        for known, kind, at in product(
            product((GOOD, GONE), repeat=length), BROKEN, range(length)
        ):
            yield Case(known=known, directory=kind, broken=at)


def twice_cases() -> Iterable[Case]:
    """One identity ID listed more than once, live, withdrawn or both."""
    for length in (2, 3, 4):
        places = [
            some
            for size in range(2, length + 1)
            for some in combinations(range(length), size)
        ]
        for known, same, active in product(
            product((GOOD, GONE), repeat=length), places, (True, False)
        ):
            who = Who(active=active, kind=USER)
            yield Case(known=known, who=who, same=same)


def near_cases() -> Iterable[Case]:
    """A text almost like the right one, in a pair or in what a verifier says."""
    for part, near, gone in product(("issuer", "outside"), NEAR, (False, True)):
        bad = Item(f"{part} {near}", gone)
        for length in (1, 2, 3, 4):
            # Of four, the bad one is last.
            for at in range(length) if length < 4 else (3,):
                for others in product((GOOD, GONE), repeat=length - 1):
                    yield Case(known=(*others[:at], bad, *others[at:]))
    for near, known in product(NEAR, ((GOOD,), (GONE,))):
        yield Case(known=known, verifier=near)
        yield Case(known=known, verifier=f"outside {near}")


def alike_cases() -> Iterable[Case]:
    """Texts split at another place, and IDs that differ at one end only."""
    flaws = ("split later", "split earlier", "named high", "second high")
    for flaw, gone, length in product(flaws, (False, True), (1, 2, 3)):
        bad = Item(flaw, gone)
        for at in range(length):
            for others in product((GOOD, GONE), repeat=length - 1):
                yield Case(known=(*others[:at], bad, *others[at:]))
    for known in product((GOOD, GONE), repeat=2):
        yield Case(known=known, apart="high")
    for known in product((GOOD, GONE), repeat=3):
        yield Case(known=known, apart="high")


def four_cases() -> Iterable[Case]:
    """Four pairs, the last one anything: and four with no pair at the end."""
    for first, last in product(product((GOOD, GONE), repeat=3), ITEMS):
        yield Case(known=(*first, last))
    for first, kind in product(product((GOOD, GONE), repeat=3), BROKEN):
        yield Case(known=(*first, GOOD), directory=kind, broken=3)


#: Who may call while another is being answered, each with a right answer, at
#: moments far apart: the second comes after the first's end, the third after
#: the second's.
PRESENT = tuple(
    Case(
        name=name,
        session=session,
        proved=kind,
        who=Who(active=True, kind=kind),
        now=NOW + timedelta(minutes=minutes),
    )
    for name, session, kind, minutes in (
        (ADA_NAME, 1, USER, 0),
        (ADA_NAME, 2, USER, 70),
        (BOT_NAME, 1, SERVICE, 90),
    )
)


def states() -> Iterable[Case]:
    """What the host may say at one of two sign-ins of the same entry."""
    on = Who(active=True, kind=USER)
    for known in ((), (GOOD,), (GONE,), (GONE, GOOD), (GOOD, GOOD)):
        yield Case(known=known, who=on)
    yield Case(who=Who(active=False, kind=USER))
    yield Case(who=Who(active=True, kind=SERVICE))
    yield Case(known=(Item("second", withdrawn=False),))
    start, end = STARTS[ADA_NAME], ENDS[ADA_NAME, 1]
    for now in (start - TICK, start, end - TICK, end):
        yield Case(now=now)
        yield Case(now=now, session=2)
    yield Case(verifier="refuses")
    yield Case(verifier="stranger")
    yield Case(verifier="fails")
    yield Case(directory="fails")
    yield Case(clock="fails")
    yield Case(clock="naive")
    yield Case(verifier="junk")
    yield Case(known=(GOOD, GOOD, GOOD), directory="none", broken=1)
    yield Case(evidence="none")
    # Another one, and the same person proved as a program.
    bot = Who(active=True, kind=SERVICE)
    yield Case(name=BOT_NAME, proved=SERVICE, who=bot)
    yield Case(name=BOT_NAME, proved=SERVICE, who=bot, session=2)
    yield Case(name=BOT_NAME, proved=SERVICE, who=Who(active=False, kind=SERVICE))
    yield Case(proved=SERVICE, who=Who(active=True, kind=SERVICE))


def overlapping(compare: Callable[[Door, Case], None]) -> None:
    """A second call, of somebody else, while the host answers the first."""
    for (outer, inner), point, where in product(
        permutations(PRESENT, 2),
        ("clock", "verify", "find"),
        ("same", ISSUER, SECOND),
    ):
        one = Door()
        other = one if where == "same" else Door(where)
        within = inner if where == "same" else inner._replace(at=where)

        def meanwhile(door: Door = other, case: Case = within) -> None:
            compare(door, case)

        one.host.meanwhile, one.host.point = meanwhile, point
        compare(one, outer)
        assert one.host.meanwhile is None
        if other is not one:
            for actor in one.actors:
                assert gives(other.entry.made, actor) is False
            for actor in other.actors:
                assert gives(one.entry.made, actor) is False


def side_by_side(compare: Callable[[Door, Case], None]) -> None:
    """Two entries, of one issuer or of two: each asks its own host."""
    for (first, then), issuer in product(
        product(tuple(states()), repeat=2), (ISSUER, SECOND)
    ):
        one, other = Door(), Door(issuer)
        second = then._replace(at=issuer)
        compare(one, first)
        compare(other, second)
        compare(one, first)
        for actor in one.actors:
            assert gives(one.entry.made, actor) is True
            assert gives(other.entry.made, actor) is False
        for actor in other.actors:
            assert gives(one.entry.made, actor) is False


class Tiny(Verifier[str], Directory):
    """A host that says what it was given, for actors one part apart."""

    def __init__(self, **other: object) -> None:
        parts: dict[str, object] = {
            "subject": UUID(int=1),
            "kind": USER,
            "identity": UUID(int=11),
            "session": "session",
            "until": ENDS[ADA_NAME, 1],
        }
        self.parts = {**parts, **other}

    @property
    @override
    def issuer(self) -> str:
        return ISSUER

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return record_from(
            Verified,
            {
                "issuer": ISSUER,
                "outside_id": evidence,
                "kind": self.parts["kind"],
                "evidence_id": self.parts["session"],
                "valid_from": STARTS[ADA_NAME],
                "valid_until": self.parts["until"],
            },
        )

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        subject: Any = self.parts["subject"]
        kind: Any = self.parts["kind"]
        number: Any = self.parts["identity"]
        identity = Identity(
            id=number,
            issuer=issuer,
            outside_id=outside_id,
            subject_id=subject,
            withdrawn=False,
        )
        return ((identity, Subject(id=subject, kind=kind, active=True)),)


def signed_in(host: Tiny) -> tuple[Entry[str], Actor]:
    entry: Entry[str] = gives(Entry, host, host, partial(datetime.replace, NOW))
    answer = gives(entry.actor, ADA_NAME)
    assert isinstance(answer, Accepted), answer
    return entry, answer.value


def compared(one: object, other: object) -> tuple[object, ...]:
    """Everything that equality says of two, each way round."""
    entries = len({one, other})
    return (one == other, other == one, one != other, entries)


EQUAL = (True, True, False, 1)
DIFFERENT = (False, False, True, 2)


def one_part_apart(
    make: Callable[..., object], base: dict[str, object], other: dict[str, object]
) -> list[object]:
    """Equal when every part is; different when exactly one is."""
    one = gives(make, **base)
    twin = gives(make, **base)
    wrong: list[object] = []
    if compared(one, twin) != EQUAL or hash(one) != hash(twin):
        wrong.append((make, "a twin"))
    for part, value in other.items():
        changed = gives(make, **{**base, part: value})
        if compared(one, changed) != DIFFERENT:
            wrong.append((make, part))
    return wrong


def twins(number: int) -> tuple[UUID, UUID]:
    """One ID that differs from this at its end, and one at its start."""
    return (UUID(int=number + 1), UUID(int=number + HIGH))


def equality() -> list[object]:
    wrong: list[object] = []
    for end, start in (twins(1),):
        wrong += one_part_apart(
            Subject,
            {"id": UUID(int=1), "kind": USER, "active": True},
            {"id": end, "kind": SERVICE, "active": False},
        )
        wrong += one_part_apart(
            Subject, {"id": UUID(int=1), "kind": USER, "active": True}, {"id": start}
        )
    identity: dict[str, object] = {
        "id": UUID(int=11),
        "issuer": ISSUER,
        "outside_id": ADA_NAME,
        "subject_id": UUID(int=1),
        "withdrawn": False,
    }
    for name, near in product(("issuer", "outside_id"), NEAR.values()):
        text: Any = identity[name]
        wrong += one_part_apart(Identity, identity, {name: near(text)})
    for at in (0, 1):
        wrong += one_part_apart(
            Identity,
            identity,
            {"id": twins(11)[at], "subject_id": twins(1)[at], "withdrawn": True},
        )
    claims: dict[str, object] = {
        "issuer": ISSUER,
        "outside_id": ADA_NAME,
        "kind": USER,
        "evidence_id": "session",
        "valid_from": NOW,
        "valid_until": NOW + TICK,
    }
    wrong += one_part_apart(
        Verified,
        claims,
        {
            "issuer": SECOND,
            "outside_id": f"{ADA_NAME}2",
            "kind": SERVICE,
            "evidence_id": "session2",
            "valid_from": NOW - TICK,
            "valid_until": NOW + 2 * TICK,
        },
    )
    for one, other in product(Reason, repeat=2):
        same = EQUAL if one is other else DIFFERENT
        if compared(gives(NotSignedIn, one), gives(NotSignedIn, other)) != same:
            wrong.append((NotSignedIn, one, other))
    for one_class, other_class in product((Forged, IssuedInFuture), repeat=2):
        same = EQUAL if one_class is other_class else DIFFERENT
        if compared(gives(one_class), gives(other_class)) != same:
            wrong.append((one_class, other_class))
    wrong += actor_equality()
    host = Tiny()
    clock = partial(datetime.replace, NOW)
    entry, other = gives(Entry, host, host, clock), gives(Entry, host, host, clock)
    if compared(entry, other) != DIFFERENT or compared(entry, entry) != EQUAL:
        wrong.append(Entry)
    # An exception is not a thing that ``gives`` hands on.
    failed, again = EntryError("clock"), EntryError("clock")
    if compared(failed, again) != DIFFERENT or compared(failed, failed) != EQUAL:
        wrong.append(EntryError)
    return wrong


def actor_equality() -> list[object]:
    wrong: list[object] = []
    _, actor = signed_in(Tiny())
    entry, twin = signed_in(Tiny())
    # Two entries: the mark differs, and it isn't compared. ``made`` tells.
    if compared(actor, twin) != EQUAL or hash(actor) != hash(twin):
        wrong.append((Actor, "a twin"))
    if gives(entry.made, actor) is not False or gives(entry.made, twin) is not True:
        wrong.append((Actor, "made"))
    other: dict[str, tuple[object, ...]] = {
        "subject": twins(1),
        "kind": (SERVICE,),
        "identity": twins(11),
        "session": ("session2", "xsession"),
        "until": (ENDS[ADA_NAME, 1] + TICK,),
    }
    for part, values in other.items():
        for value in values:
            _, changed = signed_in(Tiny(**{part: value}))
            if compared(actor, changed) != DIFFERENT:
                wrong.append((Actor, part))
    return wrong


def refusals() -> list[object]:
    """A refused call: twice, then after a good one, twice again."""
    wrong: list[object] = []
    # Every state of the host that signs nobody in.
    good = Case()
    for case in states():
        if expected(case)[0] == expected(good)[0]:
            continue
        door = Door()
        for one in (case, case, good, case, case):
            right, asked = expected(one)
            if door.signs_in(one, right) != (right, asked):
                wrong.append((case, one))
    host = Tiny()
    entry, actor = signed_in(host)
    _, foreign = signed_in(Tiny())
    clock = partial(datetime.replace, NOW)
    subject: dict[str, object] = {"id": UUID(int=1), "kind": USER, "active": True}
    identity: dict[str, object] = {
        "id": UUID(int=11),
        "issuer": ISSUER,
        "outside_id": ADA_NAME,
        "subject_id": UUID(int=1),
        "withdrawn": False,
    }
    nothing: Any = None
    refused: list[tuple[Callable[[], object], str]] = [
        (partial(Entry, nothing, host, clock), "verifier: must be a Verifier"),
        (partial(Entry, host, nothing, clock), "directory: must be a Directory"),
        (partial(Entry, host, host, nothing), "clock: must be a function"),
        (partial(Actor, nothing), "actor: must be made by Entry.actor"),
    ]
    refused += [
        (partial(Subject, **{**subject, part: nothing}), f"subject.{part}: {rule}")
        for part, rule in (
            ("id", "must be a UUID"),
            ("kind", "must be an ActorKind"),
            ("active", "must be a bool"),
        )
    ]
    line = "must be one line of at most 512 characters"
    refused += [
        (partial(Identity, **{**identity, part: nothing}), f"identity.{part}: {rule}")
        for part, rule in (
            ("id", "must be a UUID"),
            ("issuer", line),
            ("outside_id", line),
            ("subject_id", "must be a UUID"),
            ("withdrawn", "must be a bool"),
        )
    ]
    for call, rule in refused:
        right = f"DefinitionError: {rule}"
        seen = [said(call), said(call)]
        gives(Entry, host, host, clock)
        gives(Subject, **subject)
        gives(Identity, **identity)
        seen += [said(call), said(call)]
        if seen != [right] * 4:
            wrong.append((call, seen))
    # ``made`` says no, says no again, and says no after it said yes.
    answers = [gives(entry.made, one) for one in (foreign, foreign, actor, foreign)]
    if answers != [False, False, True, False]:
        wrong.append(("made", answers))
    return wrong


def test_every_sign_in_of_the_small_world() -> None:
    wrong: list[object] = []
    count = 0

    def compare(door: Door, case: Case) -> None:
        nonlocal count
        count += 1
        right, asked = expected(case)
        seen = door.signs_in(case, right)
        if seen != (right, asked):
            wrong.append((case, seen, right, asked))

    door = Door()
    for case in (
        *directory_cases(),
        *order_cases(),
        *broken_cases(),
        *twice_cases(),
        *near_cases(),
        *alike_cases(),
        *four_cases(),
    ):
        compare(door, case)
    overlapping(compare)
    # Two sign-ins at one entry, in every order of every two states.
    for first, second in product(tuple(states()), repeat=2):
        entry = Door()
        compare(entry, first)
        compare(entry, second)
    side_by_side(compare)
    wrong += equality()
    wrong += refusals()
    assert wrong[:3] == []
    assert count == 14190
