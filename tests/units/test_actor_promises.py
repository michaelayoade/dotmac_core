"""K11a: each access promise, with the things that decide it crossed in pairs."""

from datetime import datetime, timedelta
from itertools import combinations, product
from typing import Any, Final, override
from uuid import UUID

from fixed import gives, read, said
from lets_in_access import (
    AFTER,
    NOW,
    SINCE,
    whole_claims,
    whole_identity,
)
from promise_parts import END, EPOCH, FIRST, LAST, START, TICK, not_utc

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
from dotmac_core.schema import schema_of

ADA: Final = UUID(int=11)
OTHER: Final = UUID(int=12)
UTC_CLOCK: Final = "DefinitionError: clock: must give a datetime in UTC"


class World(Verifier[str], Directory):
    """One verifier, directory and clock that say what the test has set."""

    def __init__(self) -> None:
        self.now: object = NOW
        self.claims: dict[str, object] = {
            **whole_claims(),
            "issuer": "badges",
            "outside_id": "ada",
            "kind": ActorKind.USER,
            "evidence_id": "session",
            "valid_from": FIRST,
            "valid_until": LAST,
        }
        self.pairs: tuple[tuple[Identity, Subject], ...] = ()

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        return record_from(Verified, self.claims)

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        return self.pairs

    def clock(self) -> datetime:
        return self.now  # type: ignore[return-value]


def pair(
    number: int,
    *,
    withdrawn: bool = True,
    subject: UUID = ADA,
    active: bool = True,
    kind: ActorKind = ActorKind.USER,
    **other: object,
) -> tuple[Identity, Subject]:
    parts: dict[str, object] = {
        **whole_identity(),
        "id": UUID(int=number),
        "issuer": "badges",
        "outside_id": "ada",
        "subject_id": subject,
        # The live one replaces those that are withdrawn, and states a moment.
        "needs_proof_after": None if withdrawn else AFTER,
        "withdrawn": withdrawn,
        **other,
    }
    return (
        gives(Identity, **parts),
        gives(Subject, id=subject, kind=kind, active=active),
    )


def answered(desk: Entry[str]) -> str:
    """Sign in: ``actor``, or the reason."""
    answer = gives(desk.actor, "badge")
    if gives(type, answer) is Accepted:
        return "actor"
    errors = read(answer, "errors")
    (one,) = errors  # type: ignore[misc]
    return str(read(read(one, "reason"), "name"))


def entry_of(world: World) -> Entry[str]:
    return gives(Entry, world, world, world.clock)


def test_however_many_identities_and_wherever_the_fault_stands() -> None:
    faults: dict[str, dict[str, object]] = {
        "another issuer": {"issuer": "badge"},
        "another outside ID": {"outside_id": "adb"},
        "names another subject": {"subject_id": OTHER},
        "a second subject": {"subject": OTHER},
        "the subject told inactive": {"active": False},
        "the subject told of another kind": {"kind": ActorKind.SERVICE},
    }
    world = World()
    desk = entry_of(world)
    count = 0
    for size in range(1, 10):
        for live in range(size):
            good = [pair(n + 1, withdrawn=n != live) for n in range(size)]
            world.pairs = tuple(good)
            assert answered(desk) == "actor", (size, live)
        gone = tuple(pair(n + 1) for n in range(size))
        world.pairs = gone
        assert answered(desk) == "WITHDRAWN", size
        for at, live in product(range(size), range(size)):
            good = [pair(n + 1, withdrawn=n != live) for n in range(size)]
            for name, fault in faults.items():
                if size == 1 and name.startswith(("a second", "the subject")):
                    continue  # one row alone says one thing
                rows = list(good)
                rows[at] = pair(at + 1, **{"withdrawn": at != live, **fault})  # type: ignore[arg-type]
                world.pairs = tuple(rows)
                got = answered(desk)
                assert got == "UNKNOWN", (size, at, live, name)
                count += 1
        for first, second in combinations(range(size), 2):
            rows = list(gone)
            rows[second] = gone[first]
            world.pairs = tuple(rows)
            assert answered(desk) == "UNKNOWN", (size, first, second)
            rows = [
                pair(n + 1, withdrawn=n not in (first, second)) for n in range(size)
            ]
            world.pairs = tuple(rows)
            assert answered(desk) == "UNKNOWN", (size, first, second)
            count += 2
    assert count > 1000


def test_each_moment_with_each_kind_and_state() -> None:
    world = World()
    desk = entry_of(world)
    intervals = {
        "with microseconds": (START, END),
        "from the first": (FIRST, END),
        "to the last": (START, LAST),
        "ends at the first": (FIRST, FIRST),
        "starts at the last": (LAST, LAST),
        "backwards": (END, START),
        "ended at the epoch": (FIRST, EPOCH),
    }
    half = timedelta(milliseconds=500)
    near = (timedelta(0), TICK, half, timedelta(seconds=1), timedelta(days=1))
    states = ("good", "withdrawn", "inactive", "other kind", "nobody")
    count = 0
    for name, (start, end) in intervals.items():
        moments = {FIRST, LAST, start, end}
        for bound, by, sign in product((start, end), near, (-1, 1)):
            if FIRST - bound <= by * sign <= LAST - bound:
                moments.add(bound + by * sign)
        for now, kind, state in product(moments, ActorKind, states):
            other = next(one for one in ActorKind if one is not kind)
            world.now = now
            world.claims.update(
                kind=kind, proved_since=FIRST, valid_from=start, valid_until=end
            )
            world.pairs = (
                ()
                if state == "nobody"
                else (
                    pair(
                        1,
                        withdrawn=state == "withdrawn",
                        active=state != "inactive",
                        kind=other if state == "other kind" else kind,
                        needs_proof_after=None,
                    ),
                )
            )
            if now < start:
                expected = "NOT_YET_VALID"
            elif not now < end:
                expected = "EXPIRED"
            else:
                expected = {
                    "good": "actor",
                    "withdrawn": "WITHDRAWN",
                    "inactive": "INACTIVE",
                    "other kind": "OTHER_KIND",
                    "nobody": "UNKNOWN",
                }[state]
            got = answered(desk)
            assert got == expected, (name, now, kind, state)
            count += 1
    assert count > 500


def test_a_moment_that_is_not_a_datetime_in_utc_signs_nobody_in() -> None:
    world = World()
    world.pairs = (pair(1, withdrawn=False),)
    desk = entry_of(world)
    for name, moment in not_utc(NOW).items():
        world.now = moment
        got = said(desk.actor, "badge")
        assert got == UTC_CLOCK, name
        world.now = NOW
        for claim, at in (
            ("proved_since", SINCE),
            ("valid_from", FIRST),
            ("valid_until", LAST),
        ):
            # A moment that would hold, said in another way.
            inside = NOW + timedelta(1) if at is LAST else NOW - timedelta(days=1)
            world.claims[claim] = not_utc(inside)[name]
            assert answered(desk) == "REFUSED", (name, claim)
            world.claims[claim] = at
        assert answered(desk) == "actor", name


def test_no_part_of_what_is_stored_or_verified_may_be_left_out() -> None:
    subject: dict[str, object] = {"id": ADA, "kind": ActorKind.USER, "active": True}
    identity: dict[str, object] = {
        **whole_identity(),
        "id": ADA,
        "issuer": "badges",
        "outside_id": "ada",
        "subject_id": ADA,
        "withdrawn": False,
    }
    count = 0
    for one, parts in ((Subject, subject), (Identity, identity)):
        got = said(one, **parts)
        assert got == "made"
        for left_out in parts:
            rest = {name: value for name, value in parts.items() if name != left_out}
            got = said(one, **rest)
            refused = got.startswith("TypeError: ") and f"'{left_out}'" in got
            assert refused, (left_out, got)
            count += 1
    claims = World().claims
    for left_out in claims:
        rest = {name: value for name, value in claims.items() if name != left_out}
        answer = gives(record_from, Verified, rest)
        kind = gives(type, answer)
        assert kind is Rejected, left_out
        count += 1
    assert count == len(subject) + len(identity) + len(claims)


def test_entries_that_share_their_parts_take_only_their_own_actors() -> None:
    one, two = World(), World()
    for world in (one, two):
        world.pairs = (pair(1, withdrawn=False),)
    shared: dict[str, tuple[World, World, Any]] = {
        "nothing": (two, two, two.clock),
        "the verifier": (one, two, two.clock),
        "the directory": (two, one, two.clock),
        "the clock": (two, two, one.clock),
        "all": (one, one, one.clock),
    }
    for (name, parts), end in product(shared.items(), (LAST, END)):
        one.claims["valid_until"] = two.claims["valid_until"] = end
        first, second = entry_of(one), gives(Entry, *parts)
        mine = gives(first.actor, "badge")
        theirs = gives(second.actor, "badge")
        mine_one, theirs_one = read(mine, "value"), read(theirs, "value")
        got = (
            gives(first.made, mine_one),
            gives(first.made, theirs_one),
            gives(second.made, mine_one),
            gives(second.made, theirs_one),
        )
        a, b, c, d = got
        assert a is True, (name, end)
        assert b is False, (name, end)
        assert c is False, (name, end)
        assert d is True, (name, end)


#: One of each of the 128 bits of an ID, so that no part of one can go unread.
BITS: Final = tuple(1 << place for place in range(128))


def flipped(one: UUID, bit: int) -> UUID:
    return UUID(int=one.int ^ bit)


def test_every_part_of_an_id_counts() -> None:
    world = World()
    desk = entry_of(world)
    for bit in BITS:
        other = flipped(ADA, bit)
        # The identity names another subject than the one beside it.
        identity, subject = pair(1, withdrawn=False)
        _, stranger = pair(1, subject=other)
        world.pairs = ((identity, stranger),)
        assert answered(desk) == "UNKNOWN", bit
        world.pairs = (pair(1, withdrawn=False, subject_id=other),)
        assert answered(desk) == "UNKNOWN", bit
        # A second subject among the rows.
        world.pairs = ((identity, subject), pair(2, subject=other))
        assert answered(desk) == "UNKNOWN", bit
        # Two identities whose IDs differ in one bit are two.
        world.pairs = (pair(1, withdrawn=False), pair(1 ^ bit))
        assert answered(desk) == "actor", bit
        # The actor has both IDs whole.
        world.pairs = (pair(1 ^ bit, withdrawn=False, subject=other),)
        answer = gives(desk.actor, "badge")
        actor = read(answer, "value")
        held = (read(actor, "subject_id"), read(actor, "identity_id"))
        same = held == (other, UUID(int=1 ^ bit))
        assert same, bit


def test_an_identitys_own_id_is_not_its_subjects() -> None:
    world = World()
    desk = entry_of(world)
    world.pairs = (pair(ADA.int, withdrawn=False, subject_id=OTHER),)
    assert answered(desk) == "UNKNOWN"
    identity, _ = pair(OTHER.int, withdrawn=False)
    _, stranger = pair(1, subject=OTHER)
    world.pairs = ((identity, stranger),)
    assert answered(desk) == "UNKNOWN"


def test_the_subjects_state_counts_however_long_the_history() -> None:
    world = World()
    desk = entry_of(world)
    wrong: dict[str, dict[str, object]] = {
        "INACTIVE": {"active": False},
        "OTHER_KIND": {"kind": ActorKind.SERVICE},
    }
    for size in range(1, 13):
        for (reason, state), live in product(wrong.items(), range(size)):
            world.pairs = tuple(
                pair(n + 1, **{"withdrawn": n != live, **state})  # type: ignore[arg-type]
                for n in range(size)
            )
            assert answered(desk) == reason, (size, live)


def test_two_identities_in_use_are_one_too_many_whatever_the_subject_object() -> None:
    world = World()
    desk = entry_of(world)
    for size in range(2, 10):
        for first, second in combinations(range(size), 2):
            _, one = pair(1)
            rows = [
                pair(n + 1, withdrawn=n not in (first, second)) for n in range(size)
            ]
            # The very same object beside every identity.
            world.pairs = tuple((identity, one) for identity, _ in rows)
            assert answered(desk) == "UNKNOWN", (size, first, second)


DIRECTORY: Final = (
    "DefinitionError: directory: must answer with pairs of an Identity and a Subject"
)
VERIFIER: Final = "DefinitionError: verifier: must answer with a Verified"


class Hands(World):
    """A verifier that hands back exactly what the test has set."""

    handed: object = None

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        return self.handed


def test_only_an_exact_verified_gives_an_actor() -> None:
    world = Hands()
    world.pairs = (pair(1, withdrawn=False),)
    desk = entry_of(world)
    claims = World().claims

    values: dict[str, object] = {
        "a bare ID": ADA,
        "a name": "ada",
        "a word": "administrator",
        "a mapping with a role": {**claims, "role": "administrator"},
        "a mapping with a tenant": {**claims, "tenant": OTHER},
        "the claims as a mapping": claims,
        "a refusal that names itself": "Rejected",
        "nothing": None,
    }
    for name, value in values.items():
        for handed in (value, gives(Accepted, value)):
            world.handed = handed
            got = said(desk.actor, "badge")
            assert got == VERIFIER, name
    # An exact one signs in, so that the refusals above are for what was handed.
    world.handed = gives(record_from, Verified, claims)
    assert answered(desk) == "actor"
    members = read(gives(schema_of, Verified), "members")
    names = [read(one, "name") for one in members]  # type: ignore[attr-defined]
    assert "role" not in names
    assert "tenant" not in names
    for extra in ("role", "tenant"):
        answer = gives(record_from, Verified, {**claims, extra: "x"})
        kind = gives(type, answer)
        assert kind is Rejected, extra


def test_a_wrong_form_is_never_converted_or_read_as_true() -> None:
    """How it is said follows the place: at a making, or during a call."""
    world = World()
    world.pairs = (pair(1, withdrawn=False),)
    desk = entry_of(world)
    subject: dict[str, object] = {"id": ADA, "kind": ActorKind.USER, "active": True}
    identity = whole_identity(id=ADA)
    making: tuple[tuple[type, dict[str, object], str, str], ...] = (
        (Subject, subject, "active", "subject.active: must be a bool"),
        (Identity, identity, "withdrawn", "identity.withdrawn: must be a bool"),
    )
    # When something is made.
    for one, parts, name, rule in making:
        for wrong in ("false", "true", "", 0, 1, None):
            got = said(one, **{**parts, name: wrong})
            assert got == f"DefinitionError: {rule}", wrong
    for text in ("user", "service"):
        got = said(Subject, **{**subject, "kind": text})
        assert got == "DefinitionError: subject.kind: must be an ActorKind", text
        # During a call, the verifier's claims: the refusal.
        world.claims["kind"] = text
        assert answered(desk) == "REFUSED", text
        world.claims["kind"] = ActorKind.USER
    assert answered(desk) == "actor"
    # During a call, a list for a tuple: the paper's row for the directory's answer.
    good = pair(1, withdrawn=False)
    for wrong_answer in ([good], (list(good),), [], None):
        world.pairs = wrong_answer  # type: ignore[assignment]
        got = said(desk.actor, "badge")
        assert got == DIRECTORY, wrong_answer is None


def test_a_wrong_part_in_a_stored_row_ends_the_call() -> None:
    """A row made inside ``find`` raises there: the directory gave no answer."""

    class Rows(World):
        wrong: tuple[str, object] = ("active", True)

        @override
        def find(self, issuer: str, outside_id: str) -> Any:
            identity = whole_identity(id=ADA)
            subject: dict[str, object] = {
                "id": ADA,
                "kind": ActorKind.USER,
                "active": True,
            }
            name, value = self.wrong
            (identity if name in identity else subject)[name] = value
            return ((Identity(**identity), Subject(**subject)),)  # type: ignore[arg-type]

    world = Rows()
    desk = entry_of(world)
    assert answered(desk) == "actor"
    for wrong in (("active", "false"), ("withdrawn", "false"), ("kind", "user")):
        world.wrong = wrong
        got = said(desk.actor, "badge")
        assert got == "EntryError: directory: gave no answer", wrong
