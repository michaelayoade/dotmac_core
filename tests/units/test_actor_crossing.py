"""K11a crossed with the shared lists (DEC-026 (2)): every example at every place.

The table is in ``docs/kernel-plan/evidence/D-094-actor.md``, "The crossing". Where
two things are compared, both sides take every example. Each expected answer is
worked out here from the paper, and each test counts what it went through.
"""

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from functools import partial
from itertools import combinations, product
from operator import eq, getitem
from typing import override
from uuid import UUID

from fixed import anew, gives, namesake, read, said, told_apart
from lets_in import HOW_MANY, IDS, VALUES
from lets_in_access import (
    AFTER,
    MOMENTS,
    NOW,
    PEOPLE,
    TEXTS,
    entry,
    signed_in,
    whole_claims,
    whole_identity,
)

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    EvidenceFault,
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

USER, SERVICE = ActorKind.USER, ActorKind.SERVICE
KINDS = (USER, SERVICE)
BOOLS = (True, False)
ONE, TWO = IDS["one"], IDS["highest"]
START, END = MOMENTS["first"], MOMENTS["last"]


def apart(text: str) -> str:
    """An equal text made apart; Python holds each single character once."""
    return anew(text) if len(text) > 1 else text


def other(one: UUID) -> UUID:
    """An equal ID made apart."""
    return UUID(int=one.int)


def verified(**other: object) -> Verified:
    """What a verifier finds: Ada's badge, with what the test changes."""
    parts: dict[str, object] = {
        **whole_claims(),
        "issuer": "badges",
        "outside_id": "ada",
        "kind": USER,
        "evidence_id": "session",
        "valid_from": START,
        "valid_until": END,
    }
    made = gives(record_from, Verified, {**parts, **other})
    assert isinstance(made, Accepted), made
    return made.value


def subject(id_: UUID = ONE, kind: ActorKind = USER, *, active: bool = True) -> Subject:
    return gives(Subject, id=id_, kind=kind, active=active)


def identity(
    id_: UUID = TWO,
    issuer: str = "badges",
    outside_id: str = "ada",
    subject_id: UUID = ONE,
    *,
    withdrawn: bool = False,
) -> Identity:
    return gives(
        Identity,
        **whole_identity(
            id=id_,
            issuer=issuer,
            outside_id=outside_id,
            subject_id=subject_id,
            # The one in use replaces the withdrawn ones beside it.
            needs_proof_after=None if withdrawn else AFTER,
            withdrawn=withdrawn,
        ),
    )


class Host(Verifier[object], Directory):
    """Verifier, directory and clock: they say what the test set."""

    def __init__(self, issuer: str = "badges") -> None:
        self.name = issuer
        self.now = NOW
        self.found = verified(issuer=issuer)
        self.pairs: tuple[Known, ...] = ((identity(issuer=issuer), subject()),)
        self.asked: list[tuple[object, ...]] = []

    @property
    @override
    def issuer(self) -> str:
        return self.name

    @override
    def verify(
        self, evidence: object, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        self.asked.append(("verify", evidence, now))
        return Accepted(self.found)

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        self.asked.append(("find", issuer, outside_id))
        return self.pairs

    def clock(self) -> datetime:
        return self.now


def door(issuer: str = "badges") -> tuple[Host, Entry[object]]:
    host = Host(issuer)
    made: Entry[object] = gives(Entry, host, host, host.clock)
    return host, made


def answer(desk: Entry[object], evidence: object = "badge") -> Actor | str:
    """Give the actor, or the name of the one reason why nobody is signed in."""
    said: object = gives(desk.actor, evidence)
    if type(said) is Accepted:
        actor: object = said.value
        assert type(actor) is Actor
        got = gives(desk.made, actor)
        assert got is True
        return actor
    assert type(said) is Rejected
    errors: object = said.errors
    assert type(errors) is tuple
    (one,) = errors
    assert type(one) is NotSignedIn
    assert type(one.reason) is Reason
    return one.reason.name


def refused(desk: Entry[object], reason: str) -> None:
    said = answer(desk)
    got = gives(eq, said, reason)
    assert got, said


def carries(
    desk: Entry[object], id_: UUID, identity_id: UUID, kind: ActorKind = USER
) -> Actor:
    actor = answer(desk)
    assert isinstance(actor, Actor), actor
    assert actor.subject_id is id_
    assert actor.identity_id is identity_id
    assert actor.kind is kind
    return actor


def test_stored_things_take_every_example() -> None:
    count = 0
    for one, kind, active in product(IDS.values(), KINDS, BOOLS):
        made = subject(one, kind, active=active)
        got = gives(eq, (made.id is one, made.kind, made.active), (True, kind, active))
        assert got
        count += 1
    for one, two, gone in product(IDS.values(), IDS.values(), BOOLS):
        stored = identity(one, subject_id=two, withdrawn=gone)
        assert stored.id is one
        assert stored.subject_id is two
        assert stored.withdrawn is gone
        count += 1
    for first, second in product(TEXTS.values(), repeat=2):
        stored = identity(issuer=first, outside_id=second)
        got = read(stored, "issuer")
        assert got is first
        assert stored.outside_id is second
        count += 1
    for text, kind, moment in product(TEXTS.values(), KINDS, MOMENTS.values()):
        found = verified(
            issuer=text,
            outside_id=text,
            kind=kind,
            evidence_id=text,
            valid_from=moment,
            valid_until=moment,
        )
        for part in ("issuer", "outside_id", "evidence_id"):
            got = gives(getattr, found, part)
            assert got == text, part
        got = gives(getattr, found, "kind")
        assert got is kind
        for part in ("valid_from", "valid_until"):
            got = gives(getattr, found, part)
            assert got == moment, part
        count += 1
    assert count == 24 + 72 + 121 + 110


def test_equality_over_every_example() -> None:
    ids, texts = tuple(IDS.values()), tuple(TEXTS.values())
    parts = [(one, USER, True) for one in ids]
    parts += [(one, SERVICE, True) for one in ids]
    parts += [(one, USER, False) for one in ids]
    told_apart(
        *(
            (
                subject(one, kind, active=on),
                subject(other(one), kind, active=on),
            )
            for one, kind, on in parts
        )
    )
    base = (ids[1], "a", "a", ids[1], False)
    rows = [base]
    for at, examples in enumerate((ids, texts, texts, ids, BOOLS)):
        rows += [
            (*base[:at], example, *base[at + 1 :])
            for example in examples
            if example != base[at]
        ]
    assert len(rows) == 1 + 5 + 10 + 10 + 5 + 1

    def made(row: Sequence[object]) -> Identity:
        one, issuer, outside, named, gone = row
        assert isinstance(one, UUID)
        assert isinstance(named, UUID)
        assert isinstance(issuer, str)
        assert isinstance(outside, str)
        assert isinstance(gone, bool)
        return identity(
            other(one), apart(issuer), apart(outside), other(named), withdrawn=gone
        )

    told_apart(*((made(row), made(row)) for row in rows))


def test_the_issuer_on_both_sides() -> None:
    count = 0
    for at_entry, found in product(TEXTS, repeat=2):
        host, desk = door(TEXTS[at_entry])
        got = read(desk, "issuer")
        assert got is TEXTS[at_entry]
        host.found = verified(issuer=TEXTS[found])
        if at_entry == found:
            carries(desk, ONE, gives(getitem, host.pairs, 0)[0].id)
        else:
            refused(desk, "WRONG_ISSUER")
        count += 1
    assert count == 121


def test_the_stored_pair_on_both_sides() -> None:
    count = 0
    for found, stored in product(TEXTS, repeat=2):
        for part in ("issuer", "outside_id"):
            said = {"issuer": "badges", "outside_id": "ada", part: TEXTS[found]}
            held = {**said, part: TEXTS[stored]}
            host, desk = door(said["issuer"])
            host.found = verified(**said)
            host.pairs = ((identity(**held), subject()),)  # type: ignore[arg-type]
            if found == stored:
                carries(desk, ONE, gives(getitem, host.pairs, 0)[0].id)
            else:
                refused(desk, "UNKNOWN")
            # Looked up as the verifier said it, unchanged.
            got = gives(getitem, host.asked, -1)
            assert got == ("find", said["issuer"], said["outside_id"])
            count += 1
    assert count == 242


def test_subject_ids_on_both_sides() -> None:
    count = 0
    host, desk = door()
    for named, one in product(IDS, repeat=2):
        stored = identity(subject_id=other(IDS[named]))
        host.pairs = ((stored, subject(IDS[one])),)
        if named == one:
            carries(desk, IDS[one], stored.id)
        else:
            refused(desk, "UNKNOWN")
        count += 1
    # Two pairs, each fitting in itself: one subject, or two.
    for first, second, live in product(IDS, IDS, (0, 1)):
        pairs = tuple(
            (
                identity(
                    UUID(int=50 + at),
                    subject_id=IDS[name],
                    withdrawn=at != live,
                ),
                subject(other(IDS[name])),
            )
            for at, name in enumerate((first, second))
        )
        host.pairs = pairs
        if first == second:
            actor = answer(desk)
            assert isinstance(actor, Actor), actor
            got = gives(eq, actor.subject_id, IDS[first])
            assert got
            assert actor.identity_id is pairs[live][0].id
        else:
            refused(desk, "UNKNOWN")
        count += 1
    assert count == 36 + 72


def test_identity_ids_on_both_sides() -> None:
    count = 0
    host, desk = door()
    who = subject()
    for first, second, live in product(IDS, IDS, (0, 1)):
        pairs = tuple(
            (identity(other(IDS[name]), withdrawn=at != live), who)
            for at, name in enumerate((first, second))
        )
        host.pairs = pairs
        # One identity listed twice contradicts itself (D-096).
        if first == second:
            refused(desk, "UNKNOWN")
        else:
            carries(desk, who.id, pairs[live][0].id)
        count += 1
    for first, second, third in combinations(IDS.values(), 3):
        for live in range(3):
            host.pairs = tuple(
                (identity(one, withdrawn=at != live), who)
                for at, one in enumerate((first, second, third))
            )
            carries(desk, who.id, gives(getitem, host.pairs, live)[0].id)
            count += 1
    assert count == 72 + 60


def test_every_moment_on_both_sides() -> None:
    count = 0
    host, desk = door()
    # Proof and identity as old as can be, so that the interval alone decides.
    alone = gives(replace, identity(), needs_proof_after=None)
    host.pairs = ((alone, subject()),)
    for now, start, end in product(MOMENTS.values(), repeat=3):
        host.now, host.found = (
            now,
            verified(proved_since=MOMENTS["first"], valid_from=start, valid_until=end),
        )
        host.asked.clear()
        if now < start:
            refused(desk, "NOT_YET_VALID")
        elif not now < end:
            refused(desk, "EXPIRED")
        else:
            actor = carries(desk, ONE, gives(getitem, host.pairs, 0)[0].id)
            got = gives(eq, actor.valid_until, end)
            assert got
        got = gives(getitem, host.asked, 0)
        assert got[2] is now
        count += 1
    assert count == 125


def test_kinds_states_and_session_ids() -> None:
    count = 0
    host, desk = door()
    for proved, kind, active, text in product(KINDS, KINDS, BOOLS, TEXTS.values()):
        who = subject(kind=kind, active=active)
        host.found = verified(kind=proved, evidence_id=text)
        host.pairs = ((identity(), who),)
        if not active:
            refused(desk, "INACTIVE")
        elif kind is not proved:
            refused(desk, "OTHER_KIND")
        else:
            actor = carries(desk, who.id, gives(getitem, host.pairs, 0)[0].id, kind)
            got = gives(eq, actor.evidence_id, text)
            assert got
        count += 1
    assert count == 88


def test_every_value_as_evidence_and_as_what_is_asked_about() -> None:
    host, desk = door()
    actor = answer(desk)
    assert isinstance(actor, Actor), actor
    count = 0
    for name, value in VALUES.items():
        host.asked.clear()
        if value is None:
            got = gives(eq, answer(desk, value), "MISSING")
            assert got, name
            got = gives(eq, host.asked, [])
            assert got, name
        else:
            assert isinstance(answer(desk, value), Actor), name
            got = gives(getitem, host.asked, 0)
            got = gives(getitem, got, 1)
            assert got is value, name
        got = gives(desk.made, value)
        assert got is False, name
        got = gives(deepcopy, actor, {id(actor.origin): value})
        assert got is actor, name
        got = gives(actor.__deepcopy__, value)
        assert got is actor, name
        got = gives(desk.__deepcopy__, value)
        assert got is desk, name
        count += 1
    assert count == len(VALUES)
    assert count > 30


def test_each_entry_and_each_actor_on_both_sides() -> None:
    count = 0
    for withdrawn, name in product(HOW_MANY, PEOPLE):
        first, second = entry(withdrawn), entry(withdrawn)
        desks = (first, second)
        made = tuple(signed_in(desk, name) for desk in desks)
        for actor in made:
            assert (actor.subject_id, actor.kind) == PEOPLE[name]
            assert actor.identity_id == UUID(int=200)
        for (i, desk), (j, actor) in product(enumerate(desks), enumerate(made)):
            got = gives(desk.made, actor)
            assert got is (i == j), (withdrawn, name, i, j)
            count += 1
    others = [signed_in(entry(), name) for name in PEOPLE]
    told_apart(
        *(
            (signed_in(entry(), name), one)
            for name, one in zip(PEOPLE, others, strict=True)
        )
    )
    assert count == 4 * 2 * 4


class Answers(Host):
    """A verifier that answers with whatever the test set."""

    says: object = None

    @override
    def verify(
        self, evidence: object, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return self.says  # type: ignore[return-value]


def test_a_namesake_is_not_taken_for_the_class() -> None:
    """Ask every place that wants the exact class (K11a lines 124-126)."""
    count = 0
    for setting, call, rule in (
        (
            "subject.active",
            partial(Subject, id=ONE, kind=USER, active=namesake(bool)),  # type: ignore[arg-type]
            "must be a bool",
        ),
        (
            "identity.withdrawn",
            partial(
                Identity,
                **whole_identity(
                    id=TWO,
                    issuer="badges",
                    outside_id="ada",
                    subject_id=ONE,
                    withdrawn=namesake(bool),
                ),
            ),
            "must be a bool",
        ),
        (
            "subject.kind",
            partial(Subject, id=ONE, kind=namesake(ActorKind), active=True),  # type: ignore[arg-type]
            "must be an ActorKind",
        ),
    ):
        got = said(call)
        got = gives(eq, got, f"DefinitionError: {setting}: {rule}")
        assert got
        count += 1

    host = Answers()
    desk: Entry[object] = gives(Entry, host, host, host.clock)
    for answered in (
        namesake(Accepted),
        namesake(Rejected),
        gives(Accepted, namesake(Verified)),
    ):
        host.says = answered
        got = said(desk.actor, "badge")
        got = gives(eq, got, "DefinitionError: verifier: must answer with a Verified")
        assert got
        count += 1

    plain, entered = door()
    for pair in (
        (namesake(Identity), subject()),
        (identity(), namesake(Subject)),
    ):
        plain.pairs = (pair,)  # type: ignore[assignment]
        got = said(entered.actor, "badge")
        got = gives(
            eq,
            got,
            (
                "DefinitionError: directory: "
                "must answer with pairs of an Identity and a Subject"
            ),
        )
        assert got
        count += 1

    plain.pairs = ((identity(), subject()),)
    actor = answer(entered)
    assert isinstance(actor, Actor), actor
    got = gives(entered.made, namesake(Actor))
    assert got is False
    stranger: Entry[object] = namesake(Entry)  # type: ignore[assignment]
    refusal = "DefinitionError: entry: must be an Entry"
    got = said(Entry.actor, stranger, "badge")
    got = gives(eq, got, refusal)
    assert got
    got = said(Entry.made, stranger, actor)
    got = gives(eq, got, refusal)
    assert got
    assert count == 3 + 3 + 2
