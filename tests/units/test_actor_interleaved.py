"""K11a: calls that overlap at one entry, or at two, never take from each other."""

from collections.abc import Callable
from datetime import timedelta
from functools import partial
from itertools import permutations, product
from typing import Any, Final, override
from uuid import UUID

import pytest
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
    # A second person and a second program, so that two of a kind are not one.
    "eve": (UUID(int=23), ActorKind.USER, 45),
    "bat": (UUID(int=24), ActorKind.SERVICE, 15),
}
RIGHT: Final = ("ada", "eve", "bot", "bat")


class World(Verifier[str], Directory):
    """Each evidence names somebody of its own, whose case the name says.

    What it finds is built once and handed out again, so that a call costs what the
    program does and little else.
    """

    def __init__(self) -> None:
        self.verified: dict[str, object] = {}
        self.found: dict[str, object] = {}

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: object) -> Any:
        if evidence == "forged":
            return Rejected((ValueError(),))
        if evidence in self.verified:
            return self.verified[evidence]
        _, kind, minutes = WHO[evidence]
        made = self.verified[evidence] = record_from(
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
        return made

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return (issuer, evidence_id) == ("badges", "session of over")

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        if outside_id == "broken":
            raise RuntimeError
        if outside_id == "stranger":
            return ()
        if outside_id in self.found:
            return self.found[outside_id]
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
        known = Subject(id=subject, kind=kind, active=outside_id != "off")
        made = self.found[outside_id] = ((identity, known),)
        return made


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
        name: (partial(signed, desk, name), right(name)) for name in RIGHT
    }
    for name, reason in refusals.items():
        made[name] = (partial(signed, desk, name), ("refused", reason))
    made["nothing"] = (partial(signed, desk, None), ("refused", "MISSING"))
    failed = "EntryError: directory: gave no answer"
    made["broken"] = (partial(said, desk.actor, "broken"), failed)
    return made


#: Two right calls, and the entry of the second: "one" is the first one's. Every pair
#: of a person and a program, in each order, at one entry and at two; and two persons,
#: two programs and one person twice.
FINE: Final = (
    *product(("ada", "bot"), ("ada", "bot"), ("one", "two")),
    ("ada", "eve", "one"),
    ("bot", "bat", "one"),
)


@pytest.mark.parametrize(("first", "second", "entry_of_the_second"), FINE)
def test_a_right_sign_in_between_any_two_instructions(
    first: str, second: str, entry_of_the_second: str
) -> None:
    world = World()
    desk = gives(Entry, world, world, lambda: NOW)
    beside = gives(Entry, world, world, lambda: NOW)
    at_first = cases(desk)
    at_second = cases(beside if entry_of_the_second == "two" else desk)
    # Fewer would mean that the steps inside weren't met.
    assert every(at_first[first], at_second[second]) > 200


def test_a_right_person_between_any_two_instructions_of_each_wrong_one() -> None:
    """What only a check reads from a shared place, stored and read in one line."""
    world = World()
    at_one = cases(gives(Entry, world, world, lambda: NOW))
    wrong = [name for name in at_one if name not in RIGHT]
    for name in wrong:
        assert every(at_one[name], at_one["ada"]) > 2, name
    assert len(wrong) == len(at_one) - len(RIGHT)


@pytest.mark.parametrize("entry_of_the_second", ["one", "two"])
def test_right_sign_ins_between_any_two_lines(entry_of_the_second: str) -> None:
    """Each right one beside each, but for the pairs met between any two instructions.

    A place between two lines is one between two instructions, so those are done.
    """
    world = World()
    desk = gives(Entry, world, world, lambda: NOW)
    beside = gives(Entry, world, world, lambda: NOW)
    at_first = cases(desk)
    at_second = cases(beside if entry_of_the_second == "two" else desk)
    for first, second in product(RIGHT, repeat=2):
        if (first, second, entry_of_the_second) not in FINE:
            count = every(at_first[first], at_second[second], fine=False)
            assert count > 2, (first, second)


@pytest.mark.parametrize(
    ("good", "inside"),
    [
        ("ada", "the wrong one"),
        ("bot", "the wrong one"),
        # With ``ada`` inside, every instruction of the wrong one is met above.
        ("bot", "the right one"),
    ],
)
def test_a_right_sign_in_between_any_two_lines_of_each_other_one(
    good: str, inside: str
) -> None:
    """A wrong one between the lines of a right one, and the other way round."""
    world = World()
    at_one = cases(gives(Entry, world, world, lambda: NOW))
    wrong = [name for name in at_one if name not in RIGHT]
    for name in wrong:
        first, second = at_one[good], at_one[name]
        if inside == "the right one":
            first, second = second, first
        assert every(first, second, fine=False) > 2, name
    assert len(wrong) == len(at_one) - len(RIGHT)


def test_a_wrong_sign_in_between_any_two_lines_of_another() -> None:
    """Two that are refused: neither is given the reason of the other."""
    world = World()
    at_one = cases(gives(Entry, world, world, lambda: NOW))
    wrong = [name for name in at_one if name not in RIGHT]
    for first, second in permutations(wrong, 2):
        count = every(at_one[first], at_one[second], fine=False)
        assert count > 2, (first, second)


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
