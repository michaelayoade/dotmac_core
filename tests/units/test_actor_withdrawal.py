"""K11a: old proof under a new identity, and evidence that was ended (DEC-037).

The lines S4, S4a, R4, R5a, R6a and R6b of the design of withdrawal, and the order
of every reason against every other. What the host promises of a new proof, an
exchange and a key can't be shown by a test of the core.
"""

from datetime import UTC, date, datetime, timedelta, timezone
from functools import cache
from itertools import product
from typing import Any, Final, override
from uuid import UUID
from zoneinfo import ZoneInfo

from fixed import gives, read, refuses, said
from hostile import HELD, RAISED, Hostile, kept_nothing, shown
from lets_in_access import LATER, NOW, whole_claims, whole_identity
from promise_parts import EPOCH, FIRST, LAST, TICK

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    EntryError,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

ADA: Final = UUID(int=11)
BEN: Final = UUID(int=12)
HOUR: Final = timedelta(hours=1)
#: The design's example: the identity in use states 08:00, a withdrawn one 10:30.
EIGHT: Final = NOW.replace(hour=0) - 16 * HOUR
NINE: Final = EIGHT + HOUR
HALF_PAST_TEN: Final = EIGHT + timedelta(hours=2, minutes=30)

NOT_A_BOOL: Final = "DefinitionError: directory: must answer ended with a bool"
NOT_A_MOMENT: Final = (
    "DefinitionError: identity.needs_proof_after: must be a datetime in UTC, or None"
)
NO_ANSWER: Final = "EntryError: directory: gave no answer"


class World(Verifier[str], Directory):
    """One verifier, directory and clock that say what the test has set."""

    def __init__(self) -> None:
        self.claims: dict[str, object] = {**whole_claims(), "proved_since": NINE}
        self.pairs: tuple[tuple[Identity, Subject], ...] = (pair(1),)
        #: What the directory answers when asked, by issuer and evidence ID.
        self.over: dict[tuple[str, str], object] = {}
        self.fails: BaseException | None = None
        self.asked: list[tuple[str, ...]] = []

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        if evidence == "forged":
            return Rejected((ValueError(),))
        return record_from(Verified, self.claims)

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        self.asked.append(("find",))
        return self.pairs

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.asked.append(("ended", issuer, evidence_id))
        if self.fails is not None:
            raise self.fails
        return self.over.get((issuer, evidence_id), False)  # type: ignore[return-value]


@cache
def pair(
    number: int,
    after: datetime | None = None,
    *,
    withdrawn: bool = False,
    subject: UUID = ADA,
    active: bool = True,
) -> tuple[Identity, Subject]:
    parts = whole_identity(
        id=UUID(int=number),
        subject_id=subject,
        withdrawn=withdrawn,
        needs_proof_after=after,
    )
    return (
        gives(Identity, **parts),
        gives(Subject, id=subject, kind=ActorKind.USER, active=active),
    )


def gone(number: int, after: datetime | None = None) -> tuple[Identity, Subject]:
    return pair(number, after, withdrawn=True)


def answered(world: World, evidence: str | None = "badge") -> str:
    """Sign in at a new entry: ``actor``, or the reason."""
    desk = gives(Entry, world, world, lambda: NOW)
    answer = gives(desk.actor, evidence)
    if gives(type, answer) is Accepted:
        return "actor"
    errors = read(answer, "errors")
    (one,) = errors  # type: ignore[misc]
    return str(read(read(one, "reason"), "name"))


def test_proof_after_the_moment_signs_in_under_the_new_identity() -> None:
    """S4: one microsecond after; also when the withdrawn identity states none."""
    world = World()
    for old in (None, EIGHT - HOUR):
        world.claims["proved_since"] = EIGHT + TICK
        world.pairs = (gone(1, old), pair(2, EIGHT))
        desk = gives(Entry, world, world, lambda: NOW)
        answer = gives(desk.actor, "badge")
        actor = read(answer, "value")
        got = (read(actor, "subject_id"), read(actor, "identity_id"))
        assert got == (ADA, UUID(int=2)), old


def test_without_a_moment_proof_may_be_old() -> None:
    """S4a."""
    world = World()
    for since in (FIRST, FIRST + TICK, NOW - 10_000 * HOUR, NOW):
        world.claims["proved_since"] = since
        got = answered(world)
        assert got == "actor", since


def test_a_late_moment_of_a_withdrawn_identity_counts_for_nothing() -> None:
    """Only the identity in use is compared, and that must stay so.

    A moment can be written too far ahead by mistake, by a mistyped margin or a
    jump of a clock. A withdrawn identity never changes, so comparing with it
    too would shut out its pair for good: a second replacement, which repairs
    such a moment, would no longer help.
    """
    world = World()
    world.claims["proved_since"] = NINE
    for moment in (HALF_PAST_TEN, NOW + 1000 * HOUR, LAST):
        withdrawn, in_use = gone(1, moment), pair(2, EIGHT)
        for pairs in ((withdrawn, in_use), (in_use, withdrawn)):
            world.pairs = pairs
            got = answered(world)
            assert got == "actor", moment


def test_proof_later_than_now_is_not_yet_valid() -> None:
    """R4: the directory isn't asked; proof of exactly now is accepted."""
    world = World()
    for since in (NOW + TICK, NOW + HOUR, LAST):
        world.claims["proved_since"] = since
        got = answered(world)
        assert got == "NOT_YET_VALID", since
    assert world.asked == []
    world.claims["proved_since"] = NOW
    got = answered(world)
    assert got == "actor"
    # Before the end is asked about: proof in the future of expired evidence.
    world.claims.update(proved_since=NOW + TICK, valid_until=NOW)
    got = answered(world)
    assert got == "NOT_YET_VALID"


def test_a_second_subject_stays_unknown_whatever_the_moments() -> None:
    """R5a."""
    world = World()
    moments = (None, FIRST, EIGHT, NINE, LAST)
    for first, second, live in product(moments, moments, (True, False)):
        world.pairs = (
            pair(1, first, withdrawn=True),
            pair(2, second, withdrawn=not live, subject=BEN),
        )
        got = answered(world)
        assert got == "UNKNOWN", (first, second, live)


def test_proof_from_before_the_moment_is_too_old() -> None:
    """R6a: each way in which old proof comes back."""
    withdrawn_at, made_at = EIGHT, NINE
    cases: dict[str, tuple[datetime, datetime, tuple[object, ...]]] = {
        "before the withdrawal": (withdrawn_at - HOUR, made_at, (gone(1),)),
        "between it and the making": (made_at - TICK, made_at, (gone(1),)),
        "exactly at the moment": (made_at, made_at, (gone(1),)),
        "history left out": (withdrawn_at - HOUR, made_at, ()),
        "first link of another pair": (made_at - HOUR, made_at, ()),
        "moment at the last": (NOW, LAST, ()),
    }
    world = World()
    for name, (since, moment, history) in cases.items():
        world.claims["proved_since"] = since
        world.pairs = (*history, pair(2, moment))  # type: ignore[assignment]
        got = answered(world)
        assert got == "TOO_OLD", name
    # Renewed since: the interval is new, and the proof is the old one.
    world.claims.update(proved_since=NINE - TICK, valid_from=NOW)
    world.pairs = (gone(1), pair(2, NINE))
    got = answered(world)
    assert got == "TOO_OLD"
    # One microsecond later it counts, at both ends of time too.
    for since, moment in (
        (NINE + TICK, NINE),
        (FIRST + TICK, FIRST),
        (NOW, NOW - TICK),
    ):
        world.claims.update(proved_since=since, valid_from=FIRST)
        world.pairs = (pair(2, moment),)
        got = answered(world)
        assert got == "actor", since
    assert ("ended", "badges", "session") in world.asked


def test_no_moment_beside_a_withdrawn_identity_is_unknown() -> None:
    """R6a: what contradicts itself, wherever and however many stand beside."""
    world = World()
    for since in (FIRST, NINE, NOW):
        world.claims["proved_since"] = since
        for old in (None, FIRST, LAST):
            for pairs in (
                (gone(1, old), pair(2)),
                (pair(2), gone(1, old)),
                (gone(1, old), pair(2), gone(3, EIGHT)),
            ):
                world.pairs = pairs
                got = answered(world)
                assert got == "UNKNOWN", (since, old)
    assert [one for one in world.asked if one[0] == "ended"] == []


def test_ended_evidence_signs_nobody_in() -> None:
    """R6b: of this issuer and this ID, and no other."""
    world = World()
    world.over[("badges", "session")] = True
    got = answered(world)
    assert got == "ENDED"
    assert world.asked == [("find",), ("ended", "badges", "session")]
    others = (
        ("badge", "session"),
        ("Badges", "session"),
        ("badges", "session "),
        ("badges", "Session"),
        ("other", "session"),
        ("session", "badges"),
    )
    for other in others:
        world.over = {other: True}
        got = answered(world)
        assert got == "actor", other


def test_an_answer_about_ending_is_a_bool() -> None:
    """R6b: nothing is read as a yes or a no."""
    world = World()
    for wrong in (None, 0, 1, "", "false", "true", "no", (), [], (False,), 0.0):
        world.over[("badges", "session")] = wrong
        desk = gives(Entry, world, world, lambda: NOW)
        got = said(desk.actor, "badge")
        assert got == NOT_A_BOOL, wrong


def test_a_directory_that_raises_about_ending_gives_no_actor() -> None:
    world = World()
    desk = gives(Entry, world, world, lambda: NOW)
    for name, raised in RAISED.items():
        world.fails = raised()
        got = said(desk.actor, "badge")
        assert got == NO_ANSWER, name


def test_nothing_of_the_evidence_is_kept_when_asking_about_ending() -> None:
    world = World()
    world.claims["evidence_id"] = HELD
    desk = gives(Entry, world, world, lambda: NOW)
    world.fails = ValueError(HELD)
    error = refuses(EntryError, desk.actor, "badge")
    kept_nothing(error, "directory")
    leaked = HELD in shown(error)
    assert not leaked
    world.fails = None
    world.over[("badges", HELD)] = HELD
    error = refuses(Exception, desk.actor, "badge")
    leaked = HELD in shown(error)
    assert not leaked
    world.over[("badges", HELD)] = True
    answer = gives(desk.actor, "badge")
    text = gives(repr, answer)
    leaked = HELD in text  # type: ignore[operator]
    assert not leaked


def not_moments() -> tuple[object, ...]:
    return (
        NOW.replace(tzinfo=None),
        NOW.astimezone(timezone(HOUR)),
        NOW.astimezone(timezone(timedelta(microseconds=1))),
        date(2026, 1, 1),
        NOW.isoformat(),
        0,
        1.5,
        True,
        (),
    )


def test_a_wrong_moment_of_an_identity_is_refused() -> None:
    for wrong in not_moments():
        got = said(Identity, **whole_identity(needs_proof_after=wrong))
        assert got == NOT_A_MOMENT, wrong
    for right in (None, FIRST, NOW, LAST, NOW.astimezone(UTC)):
        got = said(Identity, **whole_identity(needs_proof_after=right))
        assert got == "made", right
    got = said(Identity, **whole_identity(needs_proof_after=None, id="1"))
    assert got == "DefinitionError: identity.id: must be a UUID"


def test_a_wrong_moment_of_proof_is_the_verifiers_refusal() -> None:
    world = World()
    for wrong in (*not_moments(), None):
        claims = {**whole_claims(), "proved_since": wrong}
        answer = gives(record_from, Verified, claims)
        kind = gives(type, answer)
        assert kind is Rejected, wrong
        world.claims = claims
        got = answered(world)
        assert got == "REFUSED", wrong
    claims = whole_claims()
    del claims["proved_since"]
    world.claims = claims
    got = answered(world)
    assert got == "REFUSED"


#: Every reason there is.
REASONS: Final = frozenset(
    (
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
    )
)


#: The claims that each fault of the evidence changes.
CLAIMED: Final = (
    ("other kind", "kind", ActorKind.SERVICE),
    ("issuer", "issuer", "other"),
    ("early", "valid_from", NOW + TICK),
    ("proved later", "proved_since", NOW + TICK),
    ("expired", "valid_until", NOW),
)


def faulty(faults: frozenset[str]) -> tuple[World, str | None, str]:
    """Build a world with these faults together, and say what must be answered."""
    world = World()
    moment = None
    if "too old" in faults:
        moment = NINE
    elif "no moment beside" not in faults:
        moment = EIGHT - HOUR
    active = "inactive" not in faults
    rows = [pair(1, withdrawn=True, active=active)]
    if "no live" not in faults:
        rows.append(pair(2, moment, active=active))
    if "two live" in faults:
        rows.append(pair(3, moment, active=active))
    if "second subject" in faults:
        rows.append(pair(4, withdrawn=True, subject=BEN))
    world.pairs = tuple(rows)
    if "ended" in faults:
        world.over[("badges", "session")] = True
    for fault, claim, value in CLAIMED:
        if fault in faults:
            world.claims[claim] = value
    evidence = "forged" if "forged" in faults else "badge"
    if "missing" in faults:
        return world, None, "MISSING"
    return world, evidence, first_of(faults, moment)


def first_of(faults: frozenset[str], moment: datetime | None) -> str:
    """Give the first that holds, in the order of the paper."""
    holds = (
        ("forged" in faults, "REFUSED"),
        ("issuer" in faults, "WRONG_ISSUER"),
        ("early" in faults or "proved later" in faults, "NOT_YET_VALID"),
        ("expired" in faults, "EXPIRED"),
        ("second subject" in faults, "UNKNOWN"),
        ("no live" in faults, "WITHDRAWN"),
        ("two live" in faults, "UNKNOWN"),
        # A withdrawn identity stands beside in every one of these worlds.
        (moment is None, "UNKNOWN"),
        (moment == NINE, "TOO_OLD"),
        ("ended" in faults, "ENDED"),
        ("inactive" in faults, "INACTIVE"),
        ("other kind" in faults, "OTHER_KIND"),
    )
    return next((reason for held, reason in holds if held), "actor")


FAULTS: Final = (
    "missing",
    "forged",
    "issuer",
    "early",
    "proved later",
    "expired",
    "second subject",
    "no live",
    "two live",
    "no moment beside",
    "too old",
    "ended",
    "inactive",
    "other kind",
)


def test_the_first_reason_is_the_one_whatever_else_is_wrong() -> None:
    seen: set[str] = set()
    for chosen in product((False, True), repeat=len(FAULTS)):
        faults = frozenset(one for one, on in zip(FAULTS, chosen, strict=True) if on)
        # The one in use can't be left out and doubled at once.
        if {"no live", "two live"} <= faults:
            continue
        world, evidence, first = faulty(faults)
        got = answered(world, evidence)
        assert got == first, sorted(faults)
        seen.add(got)
        asked = first in ("ENDED", "INACTIVE", "OTHER_KIND", "actor")
        was_asked = [one for one in world.asked if one[0] == "ended"] != []
        assert was_asked is asked, sorted(faults)
    assert seen == {*REASONS, "actor"}


def test_the_moment_is_asked_of_each_call_and_the_ending_each_time() -> None:
    world = World()
    moments = [LATER - TICK, NOW]
    desk = gives(Entry, world, world, moments.pop)
    world.claims.update(proved_since=NOW + TICK, valid_until=LATER)
    first = gives(desk.actor, "badge")
    second = gives(desk.actor, "badge")
    got = (gives(type, first), gives(type, second))
    assert got == (Rejected, Accepted)
    world.over[("badges", "session")] = True
    moments.append(NOW + HOUR / 2)
    third = gives(desk.actor, "badge")
    got_3 = gives(type, third)
    assert got_3 is Rejected


#: A moment with something in every unit, so that no coarser one can stand for it.
MOMENT: Final = NOW - 3 * HOUR + timedelta(minutes=17, seconds=41, microseconds=500_003)
DAY: Final = timedelta(days=1)


def test_every_limit_holds_to_the_microsecond() -> None:
    """Moment against proof, proof and start against now, and the end.

    The moments are the reviewer's, those where a unit of time turns, and the
    ones that a program could take for "no moment": the first there is, the year
    1970 and its epoch, the last one.
    """
    moments = (
        FIRST,
        FIRST + TICK,
        EPOCH - TICK,
        EPOCH,
        EPOCH + 200 * DAY,
        MOMENT,
        MOMENT.replace(microsecond=0),
        MOMENT.replace(second=0, microsecond=0),
        MOMENT.replace(minute=0, second=0, microsecond=0),
        NOW - DAY,
        NOW - TICK,
        NOW,
    )
    steps = (
        TICK,
        timedelta(milliseconds=400),
        timedelta(seconds=1),
        timedelta(seconds=20),
        timedelta(seconds=41),
        timedelta(minutes=4),
        HOUR,
        DAY,
    )
    world = World()
    world.claims.update(valid_from=FIRST, valid_until=LATER)
    for moment, step in product(moments, (timedelta(0), *steps)):
        world.pairs = (gone(1), pair(2, moment))
        near = [by for by in (-step, step) if FIRST - moment <= by <= LAST - moment]
        for since in (moment + by for by in near):
            world.claims["proved_since"] = since
            right = "NOT_YET_VALID" if since > NOW else "actor"
            if right == "actor" and since <= moment:
                right = "TOO_OLD"
            got = answered(world)
            assert got == right, (moment, since)
    world.pairs = (pair(2),)
    for claim, at, right in (
        ("proved_since", NOW + TICK, "NOT_YET_VALID"),
        ("proved_since", NOW, "actor"),
        ("valid_from", NOW + TICK, "NOT_YET_VALID"),
        ("valid_from", NOW, "actor"),
        ("valid_until", NOW, "EXPIRED"),
        ("valid_until", NOW + TICK, "actor"),
    ):
        world.claims.update(proved_since=FIRST, valid_from=FIRST, valid_until=LATER)
        world.claims[claim] = at
        got = answered(world)
        assert got == right, (claim, at)
    for moment in (LAST - TICK, LAST):
        world.claims.update(proved_since=NOW, valid_from=FIRST, valid_until=LATER)
        world.pairs = (pair(2, moment),)
        got = answered(world)
        assert got == "TOO_OLD", moment


def test_only_the_identity_in_use_is_judged_however_long_the_history() -> None:
    """Every number of withdrawn ones, the live one in every place among them.

    A withdrawn one states nothing, a moment long before the live one's or long
    after it: none of the three may change an answer.
    """
    world = World()
    states = (None, FIRST, MOMENT - 9 * DAY, MOMENT + 9 * DAY, LAST)
    cases = (
        (MOMENT, MOMENT - DAY, "TOO_OLD"),
        (MOMENT, MOMENT - TICK, "TOO_OLD"),
        (MOMENT, MOMENT, "TOO_OLD"),
        (MOMENT, MOMENT + TICK, "actor"),
        (None, MOMENT, "UNKNOWN"),
    )
    for size, old in product((*range(10), 16, 33), states):
        history = [gone(10 + number, old) for number in range(size)]
        for place, (after, since, right) in product(range(size + 1), cases):
            world.pairs = (*history[:place], pair(2, after), *history[place:])
            world.claims["proved_since"] = since
            expected = "actor" if right == "UNKNOWN" and not size else right
            got = answered(world)
            assert got == expected, (size, old, place, after, since)
    # Moments that differ from one withdrawn identity to the next.
    mixed = tuple(
        gone(10 + at, one) for at, one in enumerate((None, *states[1:], MOMENT))
    )
    for since, right in ((MOMENT - 9 * DAY, "TOO_OLD"), (MOMENT + TICK, "actor")):
        world.claims["proved_since"] = since
        for pairs in (
            (pair(2, MOMENT), *mixed),
            (*mixed, pair(2, MOMENT)),
            (*mixed[::2], pair(2, MOMENT), *mixed[1::2]),
        ):
            world.pairs = pairs
            got = answered(world)
            assert got == right, since


def test_the_evidence_id_is_asked_about_exactly_as_it_was_found() -> None:
    """Every length up to the longest, and every sort of last character.

    What is asked is what the verifier found, not a part or another form of it;
    an ID that differs only in the last character is another ID.
    """
    world = World()
    ends = ("a", "b", "/", ".", "=", "-", "0", " x", "\u00e9", "e\u0301", "A", ":")
    for size in range(1, 513):
        for end in ends if size in (32, 64, 65, 255, 256, 511, 512) else ("a", "/"):
            mine = ("s" * size + end)[-size:]
            world.claims["evidence_id"] = mine
            world.over = {("badges", mine): True}
            world.asked.clear()
            got = answered(world)
            assert got == "ENDED", (size, end)
            assert world.asked == [("find",), ("ended", "badges", mine)], (size, end)
    for mine in ("s" * 512, "session/", "Session ", " session", "e\u0301", "a&b"):
        world.claims["evidence_id"] = mine
        neighbours = {
            mine[:-1],
            f"{mine}a",
            f"{mine[:-1]}b",
            mine[1:],
            mine[:64],
            mine[:255],
            mine.strip(),
            mine.lower(),
            mine.rstrip("/"),
        } - {mine}
        world.over = {("badges", other): True for other in neighbours}
        got = answered(world)
        assert got == "actor", mine


def test_evidence_that_is_ended_is_out_whatever_its_id_and_however_long_it_runs() -> (
    None
):
    world = World()
    # IDs that are also other things of the sign-in.
    for mine in ("session", "ada", "badges", "user", str(ADA), str(UUID(int=2))):
        world.claims["evidence_id"] = mine
        world.over = {("badges", mine): True}
        got = answered(world)
        assert got == "ENDED", mine
    world.claims["evidence_id"] = "session"
    world.over = {("badges", "session"): True}
    begun = (FIRST, NOW - 4000 * DAY, NOW - 30 * DAY, NOW - DAY, NOW - TICK, NOW)
    ends = (
        NOW + TICK,
        NOW + HOUR,
        NOW + DAY,
        NOW + 30 * DAY,
        NOW + 4000 * DAY,
        LAST,
    )
    for start, end, moment, kind in product(
        begun, ends, (None, MOMENT), tuple(ActorKind)
    ):
        world.claims.update(
            kind=kind, proved_since=NOW, valid_from=start, valid_until=end
        )
        world.pairs = (pair(1, moment),)
        got = answered(world)
        assert got == "ENDED", (start, end, moment, kind)


def test_a_moment_of_another_zone_is_refused_live_or_withdrawn() -> None:
    """Also a zone that is at UTC all the year and isn't UTC."""
    world = World()
    zones = (
        None,
        timezone(timedelta(0), "Z"),
        ZoneInfo("UTC"),
        ZoneInfo("Africa/Abidjan"),
        timezone(HOUR),
    )
    for zone, withdrawn in product(zones, (True, False)):
        moment = MOMENT.replace(tzinfo=zone)
        got = said(
            Identity,
            **whole_identity(needs_proof_after=moment, withdrawn=withdrawn),
        )
        assert got == NOT_A_MOMENT, (zone, withdrawn)
        claims = {**whole_claims(), "proved_since": moment}
        world.claims = claims
        got = answered(world)
        assert got == "REFUSED", zone
    for wrong in not_moments():
        got = said(Identity, **whole_identity(needs_proof_after=wrong, withdrawn=True))
        assert got == NOT_A_MOMENT, wrong


def test_an_answer_about_ending_that_is_no_bool_is_not_looked_into() -> None:
    world = World()
    world.over[("badges", "session")] = Hostile()
    desk = gives(Entry, world, world, lambda: NOW)
    got = said(desk.actor, "badge")
    assert got == NOT_A_BOOL
