"""The small world of K11a: every sign-in in it, worked out again from the paper.

``docs/K11a-actor.md``, "The small world". The reckoning here reads only what the
test wrote down about each identity, never the program's objects or parts.
"""

from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from itertools import product
from typing import NamedTuple, override
from uuid import UUID

from fixed import anew, gives, said

from dotmac_core.actor import (
    Actor,
    ActorKind,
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
from dotmac_core.record import record_from

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
TICK = timedelta(microseconds=1)
FROM = NOW - timedelta(hours=1)
UNTIL = NOW + timedelta(hours=1)
ISSUER = "badges.example"
SECOND = "badges.second.example"
STRANGER = "other.example"
NOT_PAIRS = "directory: must answer with pairs of an Identity and a Subject"
USER, SERVICE = ActorKind.USER, ActorKind.SERVICE
KINDS = (USER, SERVICE)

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
    verifier: str = "accepts"  # or "refuses", "fails", "stranger", "junk"
    now: datetime = NOW
    clock: str = "tells"  # or "fails", "naive"
    directory: str = "tells"  # or "fails", or a kind of BROKEN
    name: str = "ada"
    at: str = ISSUER  # the issuer of the entry
    broken: int = 0  # where the one stands that is no pair


def subject_of(item: Item, who: Who, name: str) -> tuple[int, bool, ActorKind]:
    """Who one pair of the answer speaks of: the number, activity and kind."""
    number = 1 if name == "ada" else 2
    if item.flaw == "second":
        return (number + 10, who.active, who.kind)
    if item.flaw == "said":
        return (number, not who.active, who.kind)
    if item.flaw == "kind":
        return (number, who.active, SERVICE if who.kind is USER else USER)
    return (number, who.active, who.kind)


def identity_id(position: int) -> UUID:
    return UUID(int=100 + position)


def answer_of(case: Case) -> tuple[Known, ...]:
    pairs: list[Known] = []
    for position, item in enumerate(case.known):
        number, active, kind = subject_of(item, case.who, case.name)
        named = number + 20 if item.flaw == "named" else number
        identity = Identity(
            id=identity_id(position),
            issuer=STRANGER if item.flaw == "issuer" else anew(case.at),
            outside_id=case.name.upper() if item.flaw == "outside" else anew(case.name),
            subject_id=UUID(int=named),
            withdrawn=item.withdrawn,
        )
        subject = Subject(id=UUID(int=number), kind=kind, active=active)
        pairs.append((identity, subject))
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


def nobody(reason: Reason) -> Rejected[NotSignedIn]:
    return Rejected((NotSignedIn(reason),))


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
        return nobody(Reason.MISSING), asked
    asked.append(("verify", case.now))
    wrong = of_the_evidence(case)
    if wrong is not None:
        return wrong, asked
    asked.append(("find", case.at, case.name))
    if case.directory == "fails":
        return "EntryError: directory: gave no answer", asked
    if case.directory in BROKEN:
        return f"DefinitionError: {NOT_PAIRS}", asked
    return judged(case), asked


def of_the_evidence(case: Case) -> object:
    """What is wrong before anybody is looked up; ``None`` if nothing is."""
    by_verifier: dict[str, object] = {
        "fails": "EntryError: verifier: gave no answer",
        "refuses": nobody(Reason.REFUSED),
        "junk": "DefinitionError: verifier: must answer with a Verified",
        "stranger": nobody(Reason.WRONG_ISSUER),
    }
    if case.verifier in by_verifier:
        return by_verifier[case.verifier]
    if case.now < FROM:
        return nobody(Reason.NOT_YET_VALID)
    return nobody(Reason.EXPIRED) if case.now >= UNTIL else None


def judged(case: Case) -> object:
    wrong_pair = any(i.flaw in ("issuer", "outside", "named") for i in case.known)
    subjects = {subject_of(item, case.who, case.name) for item in case.known}
    if wrong_pair or len(subjects) != 1:
        return nobody(Reason.UNKNOWN)
    live = [at for at, item in enumerate(case.known) if not item.withdrawn]
    if not live:
        return nobody(Reason.WITHDRAWN)
    if len(live) > 1:
        return nobody(Reason.UNKNOWN)
    ((number, active, kind),) = subjects
    if not active:
        return nobody(Reason.INACTIVE)
    if kind is not case.proved:
        return nobody(Reason.OTHER_KIND)
    session = f"session of {case.name}"
    return (UUID(int=number), kind, identity_id(live[0]), session, UNTIL)


def verified(name: str, kind: ActorKind, issuer: str) -> Accepted[Verified]:
    made = gives(
        record_from,
        Verified,
        {
            "issuer": issuer,
            "outside_id": name,
            "kind": kind,
            "evidence_id": f"session of {name}",
            "valid_from": FROM,
            "valid_until": UNTIL,
        },
    )
    assert isinstance(made, Accepted)
    return made


PROVED = {
    (name, kind, issuer): verified(name, kind, issuer)
    for name in ("ada", "bot")
    for kind in KINDS
    for issuer in (ISSUER, SECOND, STRANGER)
}


class Host(Verifier[str], Directory):
    """Verifier, directory and clock in one: it says what the case says now."""

    def __init__(self, issuer: str) -> None:
        self.name = issuer
        self.case = Case()
        self.stored: object = ()
        self.asked: list[object] = []
        self.answers: dict[tuple[object, ...], tuple[Known, ...]] = {}

    def set(self, case: Case) -> None:
        self.case = case
        key = (case.known, case.who, case.name, case.at)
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
        self.asked.append(("verify", now))
        if self.case.verifier == "fails":
            raise RuntimeError
        if self.case.verifier == "refuses":
            return Rejected((Forged(),))
        if self.case.verifier == "junk":
            return Accepted(None)  # type: ignore[arg-type]
        stranger = self.case.verifier == "stranger"
        issuer = STRANGER if stranger else self.name
        return PROVED[evidence, self.case.proved, issuer]

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        self.asked.append(("find", issuer, outside_id))
        if self.case.directory == "fails":
            raise RuntimeError
        return self.stored  # type: ignore[return-value]

    def clock(self) -> datetime:
        self.asked.append("clock")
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
        if not isinstance(answer, Accepted):
            return answer, asked
        actor: object = answer.value
        if type(actor) is not Actor or not gives(self.entry.made, actor):
            return repr(actor), asked
        self.actors.append(actor)
        seen = (actor.subject_id, actor.kind, actor.identity_id)
        return (*seen, actor.evidence_id, actor.valid_until), asked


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


MOMENTS = (FROM - TICK, FROM, NOW, UNTIL - TICK, UNTIL, UNTIL + TICK)


def order_cases() -> Iterable[Case]:
    """Every fault of the evidence together with every other, at every moment."""
    stored = ((), (GOOD,), (GONE,))
    for evidence, verifier, now, known, active, proved, name in product(
        ("badge", "none"),
        ("accepts", "refuses", "fails", "stranger"),
        MOMENTS,
        stored,
        (True, False),
        KINDS,
        ("ada", "bot"),
    ):
        who = Who(active=active, kind=proved)
        yield Case(known, who, proved, evidence, verifier, now, name=name)
    for now, directory, clock, evidence in product(
        MOMENTS, ("tells", "fails"), ("tells", "fails"), ("badge", "none")
    ):
        yield Case(now=now, directory=directory, clock=clock, evidence=evidence)


def broken_cases() -> Iterable[Case]:
    """No pair, first, in the middle and last, beside good and withdrawn ones."""
    for length in (1, 2, 3):
        for known, kind, at in product(
            product((GOOD, GONE), repeat=length), BROKEN, range(length)
        ):
            yield Case(known=known, directory=kind, broken=at)


def states() -> Iterable[Case]:
    """What the host may say at one of two sign-ins of the same entry."""
    on = Who(active=True, kind=USER)
    for known in ((), (GOOD,), (GONE,), (GONE, GOOD), (GOOD, GOOD)):
        yield Case(known=known, who=on)
    yield Case(who=Who(active=False, kind=USER))
    yield Case(who=Who(active=True, kind=SERVICE))
    yield Case(known=(Item("second", withdrawn=False),))
    for now in (FROM - TICK, FROM, UNTIL - TICK, UNTIL):
        yield Case(now=now)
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
    yield Case(name="bot", proved=SERVICE, who=Who(active=True, kind=SERVICE))
    yield Case(name="bot", proved=SERVICE, who=Who(active=False, kind=SERVICE))
    yield Case(proved=SERVICE, who=Who(active=True, kind=SERVICE))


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
    for case in (*directory_cases(), *order_cases(), *broken_cases()):
        compare(door, case)
    # Two sign-ins at one entry, in every order of every two states.
    for first, second in product(tuple(states()), repeat=2):
        entry = Door()
        compare(entry, first)
        compare(entry, second)
    # Two entries side by side: each asks its own host, and knows its own actors.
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
    assert wrong[:3] == []
    assert count == 10382
