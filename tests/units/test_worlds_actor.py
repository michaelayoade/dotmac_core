"""K11a: the small worlds W01 to W09 of an entry, each judged by the paper.

Every answer is compared whole. W01 to W05 are lists of calls, run alone, each
right after each at the same entry, and each while the host is asked for another
(W05 changes what is stored, so not the last). The rest are single calls.
"""

import copy
import dataclasses
import sys
import types
from collections.abc import Callable, Iterator
from functools import partial
from itertools import combinations
from typing import Final
from zoneinfo import ZoneInfo

import pytest
from fixed import gives, read, said
from pickled import assert_not_pickled
from walk import (
    A1,
    A2,
    B1,
    B2,
    B7,
    B9,
    END,
    HIGH,
    HOUR,
    ISSUER,
    MOMENT,
    NOW,
    OUTSIDE,
    PROOF,
    QUESTIONS,
    START,
    TICK,
    Answer,
    Call,
    Host,
    Like,
    Parts,
    Scene,
    Spec,
    Stage,
    actor_is,
    alone,
    claims,
    every_way,
    no,
    pair,
    sign_in,
    signed,
    uid,
)

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Entry,
    Identity,
    Subject,
    Verified,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

LAGOS: Final = ZoneInfo("Africa/Lagos")
#: Each world is run for a person and for a program.
KINDS: Final = ("USER", "SERVICE")


class World:
    """One host with one entry, for a person or for a program."""

    def __init__(self, name: str, **scene: object) -> None:
        self.kind = ActorKind[name]
        people = (ActorKind.USER, ActorKind.SERVICE)
        self.other = next(one for one in people if one is not self.kind)
        self.stage = Stage()
        self.host = Host(self.stage)
        self.host.scene = Scene(
            claims=claims(self.kind),
            pairs=(pair(self.kind),),
            **scene,  # type: ignore[arg-type]
        )
        self.desk = gives(Entry, self.host, self.host, self.host.clock)

    def claims(self, **other: object) -> dict[str, object]:
        return {**claims(self.kind), **other}

    def pair(self, **other: object) -> Spec:
        return pair(self.kind, **other)  # type: ignore[arg-type]

    def right(self, **other: object) -> Answer:
        return actor_is(kind=self.kind, **other)  # type: ignore[arg-type]

    def call(self, name: str, right: Answer, **changes: object) -> Call:
        return sign_in(name, self.host, self.desk, right, **changes)  # type: ignore[arg-type]


def times(world: World) -> list[Call]:
    """W01: only a time in the evidence, or the clock, differs."""

    def at(name: str, right: Answer, now: object = NOW, **other: object) -> Call:
        return world.call(
            name, right, now=now, claims=world.claims(**other), evidence=name
        )

    good = world.right()
    early, expired, old = no("NOT_YET_VALID"), no("EXPIRED"), no("TOO_OLD")
    soon = MOMENT + TICK
    later = START + HOUR
    calls = [
        at("all right", good),
        at("begins now", good, valid_from=NOW),
        at("proved now", good, proved_since=NOW),
        at("a tick after its moment", good, proved_since=soon),
        at("a tick before the end", good, END - TICK, proved_since=soon),
        at("clock at the start", good, START, proved_since=soon),
        at("clock at the proof", good, later, proved_since=later),
        at("ends in a tick", world.right(until=NOW + TICK), valid_until=NOW + TICK),
        at("ends now", expired, valid_until=NOW),
        at("clock at the end", expired, END, proved_since=soon),
        at("begins a tick later", early, valid_from=NOW + TICK),
        at("proved a tick later", early, proved_since=NOW + TICK),
        at("a tick before the start", early, START - TICK, proved_since=soon),
        at("clock between", early, START + HOUR / 2, proved_since=later),
        at("proved before its moment", old, proved_since=MOMENT - TICK),
        at("proved at its moment", old, proved_since=MOMENT),
    ]
    badge = world.claims(proved_since=later)
    moments = (
        ("good moment", NOW, good),
        ("at the end", END, expired),
        ("before the start", START - TICK, early),
        ("before the proof", later - TICK, early),
    )
    calls += [
        world.call(f"one badge, {name}", right, now=now, claims=badge, evidence="one")
        for name, now, right in moments
    ]
    return calls


@pytest.mark.parametrize("name", KINDS)
def test_w01_times_at_an_entry(name: str) -> None:
    world = World(name)
    every_way(world.stage, times(world))


def composed_otherwise(text: str) -> str:
    return text.replace("\u00e9", "e\u0301")


def near(text: str) -> dict[str, str]:
    return {
        "in capitals": text.upper(),
        "with a blank": text + " ",
        "longer": text + "x",
        "shorter": text[:-1],
        "spelled with other characters": composed_otherwise(text),
    }


def names(world: World, *, same_to_all: bool) -> list[Call]:
    """W02: near and equal texts; each pair is known under its own issuer.

    ``same_to_all``: the directory gives Ada's pair to every question instead.
    """
    ada = world.pair()

    def at(
        name: str,
        right: Answer,
        *,
        known: tuple[Spec, ...] = (),
        ended: bool = False,
        **other: object,
    ) -> Call:
        pairs = (ada,) if same_to_all else known
        return world.call(
            name,
            right,
            claims=world.claims(**other),
            pairs=pairs,
            ended=ended,
            evidence=name,
        )

    unknown, wrong = no("UNKNOWN"), no("WRONG_ISSUER")
    calls = [
        at("Ada", world.right(), known=(ada,)),
        at("unknown name", unknown, outside_id="eve"),
        at(
            "the other kind",
            no("OTHER_KIND"),
            known=(ada,),
            kind=world.other,
        ),
        at(
            "another session",
            world.right(evidence_id="s-2"),
            known=(ada,),
            evidence_id="s-2",
        ),
        at(
            "an ended session",
            no("ENDED"),
            known=(ada,),
            ended=True,
            evidence_id="s-3",
        ),
        at(
            "same outside ID of another issuer",
            wrong,
            known=(world.pair(issuer="bank", number=B2, names=A2),),
            issuer="bank",
        ),
        at("outside ID like the issuer", wrong, issuer="bank", outside_id=ISSUER),
        at("evidence ID like the issuer", wrong, issuer="bank", evidence_id=ISSUER),
        at("outside ID the same text", wrong, issuer="bank", outside_id="bank"),
        at("evidence ID the same text", wrong, issuer="bank", evidence_id="bank"),
    ]
    calls += [
        at(f"Ada {how}", unknown, outside_id=text)
        for how, text in near(OUTSIDE).items()
    ]
    calls += [
        at(f"issuer {how}", wrong, issuer=text) for how, text in near(ISSUER).items()
    ]
    if not same_to_all:
        ben = world.pair(outside_id="ben", number=B2, names=A2)
        answer = world.right(subject=A2, identity=B2)
        calls.append(at("Ben", answer, known=(ben,), outside_id="ben"))
    return calls


@pytest.mark.parametrize("name", KINDS)
@pytest.mark.parametrize("same_to_all", [False, True], ids=["own", "same to all"])
def test_w02_names_at_an_entry(name: str, same_to_all: bool) -> None:  # noqa: FBT001
    world = World(name)
    every_way(world.stage, names(world, same_to_all=same_to_all))


@dataclasses.dataclass(frozen=True)
class Two:
    calls: list[Call]
    one: Entry[str]
    two: Entry[str]


def two_issuers(world: World) -> Two:
    """W03: two entries on one directory; only the issuer tells the badges apart."""
    first, second = world.host, Host(world.stage, 2, "bank", world.host.scene)
    directory = Host(world.stage, 3, ISSUER, world.host.scene)
    one = gives(Entry, first, directory, first.clock)
    two = gives(Entry, second, directory, second.clock)
    mine = (world.pair(),)
    theirs = (world.pair(issuer="bank", number=B2, names=A2),)

    def at_one(name: str, right: Answer, **changes: object) -> Call:
        return sign_in(
            f"{name}: one",
            first,
            one,
            right,
            parts=(first, directory, first),
            evidence=name,
            claims=world.claims(),
            **changes,
        )

    def at_two(
        name: str, right: Answer, issuer: str = "bank", **changes: object
    ) -> Call:
        return sign_in(
            f"{name}: two",
            second,
            two,
            right,
            parts=(second, directory, second),
            evidence=name,
            claims=world.claims(issuer=issuer),
            **changes,
        )

    good = world.right()
    of_two = world.right(subject=A2, identity=B2)
    calls = [
        at_one("two subjects", good, pairs=mine, ended=False),
        at_two("two subjects", of_two, pairs=theirs, ended=False),
        at_one("ended at one", good, pairs=mine, ended=False),
        at_two("ended at one", no("ENDED"), pairs=theirs, ended=True),
        at_one("one answer to both", good, pairs=mine, ended=False),
        at_two("one answer to both", no("UNKNOWN"), pairs=mine, ended=False),
        at_one("first issuer at both", good, pairs=mine, ended=False),
        at_two(
            "first issuer at both",
            no("WRONG_ISSUER"),
            ISSUER,
            pairs=mine,
            ended=False,
        ),
    ]
    return Two(calls, one, two)


def actor_at(desk: Entry[str], evidence: str) -> Actor:
    answer = gives(desk.actor, evidence)
    kind = gives(type, answer)
    assert kind is Accepted
    actor = read(answer, "value")
    made_of = gives(type, actor)
    assert made_of is Actor
    return actor  # type: ignore[return-value]


@pytest.mark.parametrize("name", KINDS)
def test_w03_two_issuers(name: str) -> None:
    world = World(name)
    built = two_issuers(world)
    every_way(world.stage, built.calls)
    made_by_its_own(built.calls[0], built.one, built.two)
    made_by_its_own(built.calls[1], built.two, built.one)


def made_by_its_own(call: Call, own: Entry[str], other: Entry[str]) -> None:
    for host, scene in call.holds:
        host.scene = scene
    actor = actor_at(own, "two subjects")
    mine = gives(own.made, actor)
    assert mine is True
    theirs = gives(other.made, actor)
    assert theirs is False


type Variant = tuple[str, tuple[Host, Host, Host], Answer, dict[str, object]]


def one_issuer(world: World) -> list[Call]:
    """W04: two entries of one issuer that differ in one part, or in none."""
    first = world.host
    second = Host(world.stage, 2, ISSUER, first.scene)
    ben = world.pair(number=B2, names=A2)
    of_second = world.right(subject=A2, identity=B2)
    other_session = {"claims": world.claims(evidence_id="s-2")}
    variants: tuple[Variant, ...] = (
        ("no part differs", (first, first, first), world.right(), {}),
        ("other subject", (first, second, first), of_second, {"pairs": (ben,)}),
        ("empty directory", (first, second, first), no("UNKNOWN"), {"pairs": ()}),
        ("ended there", (first, second, first), no("ENDED"), {"ended": True}),
        ("verifier refuses", (second, first, first), no("REFUSED"), {"claims": None}),
        (
            "other session",
            (second, first, first),
            world.right(evidence_id="s-2"),
            other_session,
        ),
        ("after the end", (first, first, second), no("EXPIRED"), {"now": END}),
    )
    calls = [world.call("the first", world.right())]
    calls += [of_two(first, second, variant) for variant in variants]
    return calls


def of_two(first: Host, second: Host, variant: Variant) -> Call:
    """One sign-in at an entry of these parts; ``second`` holds what differs."""
    name, parts, right, changes = variant
    verifier, directory, clock = parts
    evidence = name if changes else "badge"
    mine = dataclasses.replace(first.scene, evidence=evidence)
    theirs = dataclasses.replace(mine, **changes)  # type: ignore[arg-type]
    holds = ((first, mine), (second, theirs))
    said_by = dict(holds)
    found = said_by[verifier].claims or {}
    verifier.badges.setdefault(evidence, said_by[verifier].claims)
    issuer = found.get("issuer")
    questions: tuple[Answer, ...] = (
        ("now", clock.number),
        ("verify", verifier.number, evidence, said_by[clock].now),
        ("find", directory.number, issuer, found.get("outside_id")),
        ("ended", directory.number, issuer, found.get("evidence_id")),
    )
    asks = 4 if right[0] == "actor" else QUESTIONS[str(right[2])]
    desk = gives(Entry, verifier, directory, clock.clock)
    ask = partial(signed, desk, evidence)
    return Call(name, holds, ask, right, questions[:asks])


@pytest.mark.parametrize("name", KINDS)
def test_w04_two_entries_of_one_issuer(name: str) -> None:
    world = World(name)
    every_way(world.stage, one_issuer(world))
    first = gives(Entry, world.host, world.host, world.host.clock)
    second = gives(Entry, world.host, world.host, world.host.clock)
    one, other = actor_at(first, "badge"), actor_at(second, "badge")
    equal = gives(lambda: one == other)
    assert equal
    for _ in range(2):
        first_own = gives(first.made, one)
        second_own = gives(second.made, other)
        assert first_own is True
        assert second_own is True
        first_other = gives(first.made, other)
        second_other = gives(second.made, one)
        assert first_other is False
        assert second_other is False


def stored(world: World) -> list[tuple[str, Answer, dict[str, object]]]:
    """W05: the same entry, evidence and moment; only what is stored differs."""
    good = world.right()
    unknown, old, gone = no("UNKNOWN"), no("TOO_OLD"), no("WITHDRAWN")
    one = world.pair
    live = one()
    left = one(number=B2, withdrawn=True)
    late = NOW - HOUR

    def of(*pairs: Spec) -> dict[str, object]:
        return {"pairs": pairs}

    rows: list[tuple[str, Answer, dict[str, object]]] = [
        ("one right pair", good, of(live)),
        (
            "IDs differ only at the start",
            good,
            of(one(number=uid(B1.int + HIGH), withdrawn=True), live),
        ),
        ("no moment, alone", good, of(one(needs_proof_after=None))),
        ("withdrawn, then in use", good, of(left, live)),
        ("in use, then withdrawn", good, of(live, left)),
        (
            "withdrawn with a later moment, then in use",
            good,
            of(one(number=B2, withdrawn=True, needs_proof_after=NOW + HOUR), live),
        ),
        (
            "in use, then withdrawn with a later moment",
            good,
            of(live, one(number=B2, withdrawn=True, needs_proof_after=NOW + HOUR)),
        ),
        (
            "three, in use in the middle",
            good,
            of(left, live, one(number=B9, withdrawn=True)),
        ),
        ("knows nobody", unknown, of()),
    ]
    texts = [
        ("pair of another issuer", {"issuer": "bank"}),
        ("pair of another outside ID", {"outside_id": "ben"}),
        ("issuer in capitals", {"issuer": ISSUER.upper()}),
        ("outside ID in capitals", {"outside_id": OUTSIDE.upper()}),
        ("outside ID with a blank", {"outside_id": OUTSIDE + " "}),
        ("issuer with a blank", {"issuer": ISSUER + " "}),
        ("issuer longer", {"issuer": ISSUER + "x"}),
        ("issuer shorter", {"issuer": ISSUER[:-1]}),
        ("issuer composed otherwise", {"issuer": composed_otherwise(ISSUER)}),
        ("outside ID longer", {"outside_id": OUTSIDE + "x"}),
        ("outside ID shorter", {"outside_id": OUTSIDE[:-1]}),
        ("outside ID composed otherwise", {"outside_id": composed_otherwise(OUTSIDE)}),
        (
            "split elsewhere",
            {"issuer": ISSUER + OUTSIDE[:1], "outside_id": OUTSIDE[1:]},
        ),
        ("changed round", {"issuer": OUTSIDE, "outside_id": ISSUER}),
        ("stored issuer is the outside ID", {"issuer": OUTSIDE}),
        ("stored issuer is the evidence ID", {"issuer": "s-1"}),
        ("stored outside ID is the issuer", {"outside_id": ISSUER}),
        ("stored outside ID is the evidence ID", {"outside_id": "s-1"}),
    ]
    rows += [(name, unknown, of(one(**parts))) for name, parts in texts]
    second = one(number=B2, names=A2, withdrawn=True)
    second_live = one(number=B2, names=A2)
    first_left = one(withdrawn=True)
    bare = one(needs_proof_after=None)
    wrong = (
        ("names a subject that differs at the start", (one(told=uid(A1.int + HIGH)),)),
        ("identity names another subject", (one(names=A2, told=A1),)),
        ("another subject beside it", (one(told=A2),)),
        ("identity has the subject's ID", (one(number=A1, names=A2, told=A1),)),
        ("identity names its own ID", (one(names=B1, told=A1),)),
        ("withdrawn, then without a moment", (left, bare)),
        ("without a moment, then withdrawn", (bare, left)),
        ("two in use", (live, one(number=B2))),
        ("three, two in use", (live, one(number=B9, withdrawn=True), one(number=B2))),
        ("one identity twice", (live, live)),
        ("one identity, withdrawn and in use", (first_left, live)),
        ("one identity, in use and withdrawn", (live, first_left)),
        ("one identity twice, withdrawn", (first_left, first_left)),
        ("second subject withdrawn first", (second, live)),
        ("second subject withdrawn last", (live, second)),
        ("second subject in use first", (second_live, first_left)),
        ("second subject in use last", (first_left, second_live)),
        ("told inactive first", (one(number=B2, withdrawn=True, active=False), live)),
        ("told inactive last", (live, one(number=B2, withdrawn=True, active=False))),
        ("told of both kinds", (other_kind(world), live)),
        ("told of both kinds last", (live, other_kind(world))),
        ("withdrawn of another issuer first", (far(world, issuer="bank"), live)),
        ("withdrawn of another issuer last", (live, far(world, issuer="bank"))),
        ("withdrawn of another outside ID first", (far(world, outside_id="ben"), live)),
        ("withdrawn of another outside ID last", (live, far(world, outside_id="ben"))),
        ("withdrawn naming another first", (far(world, subject_id=A2), live)),
        ("withdrawn naming another last", (live, far(world, subject_id=A2))),
    )
    rows += [(name, unknown, of(*pairs)) for name, pairs in wrong]

    def left_at(moment: object) -> Spec:
        return one(number=B2, withdrawn=True, needs_proof_after=moment)

    rows += [
        (
            "early moment withdrawn, late in use",
            old,
            of(left_at(PROOF - HOUR), one(needs_proof_after=late)),
        ),
        (
            "late in use, early moment withdrawn",
            old,
            of(one(needs_proof_after=late), left_at(PROOF - HOUR)),
        ),
        ("moment after the proof", old, of(one(needs_proof_after=PROOF + TICK))),
        ("moment at the proof", old, of(one(needs_proof_after=PROOF))),
        ("moment after the start", old, of(one(needs_proof_after=START + TICK))),
        (
            "withdrawn, then a late moment",
            old,
            of(left_at(MOMENT), one(needs_proof_after=late)),
        ),
        (
            "late moment, then withdrawn",
            old,
            of(one(needs_proof_after=late), left_at(MOMENT)),
        ),
        ("another subject, named so", world.right(subject=A2), of(one(names=A2))),
        ("linked again", world.right(identity=B7), of(one(number=B7))),
        ("subject ID as identity ID", world.right(identity=A1), of(one(number=A1))),
        ("inactive", no("INACTIVE"), of(one(active=False))),
        (
            "subject of the other kind",
            no("OTHER_KIND"),
            of(other_kind(world, number=B1, withdrawn=False)),
        ),
        ("withdrawn", gone, of(first_left)),
        ("withdrawn and inactive", gone, of(one(withdrawn=True, active=False))),
        ("withdrawn twice over", gone, of(first_left, left)),
        ("ended", no("ENDED"), {"ended": True}),
        (
            "ended and inactive",
            no("ENDED"),
            {"pairs": (one(active=False),), "ended": True},
        ),
        ("refused now", no("REFUSED"), {"claims": None}),
        (
            "of the other kind now",
            actor_is(kind=world.other),
            {"claims": claims(world.other), "pairs": (pair(world.other),)},
        ),
    ]
    one_text: dict[str, object] = {"outside_id": ISSUER, "evidence_id": ISSUER}
    all_one = world.claims(**one_text)
    rows += [
        (
            "all one text",
            world.right(evidence_id=ISSUER),
            {"claims": all_one, "pairs": (one(outside_id=ISSUER),)},
        ),
        (
            "all one text, another issuer stored",
            unknown,
            {"claims": all_one, "pairs": (one(issuer="bank", outside_id=ISSUER),)},
        ),
        (
            "all one text, another outside ID stored",
            unknown,
            {"claims": all_one, "pairs": (one(outside_id="ben"),)},
        ),
        (
            "outside and evidence ID one text",
            unknown,
            {
                "claims": world.claims(outside_id="x-1", evidence_id="x-1"),
                "pairs": (one(outside_id="ben"),),
            },
        ),
    ]
    return rows


def other_kind(world: World, *, number: object = B2, withdrawn: bool = True) -> Spec:
    """A pair whose subject is told with the other kind."""
    return pair(world.other, number=number, withdrawn=withdrawn)  # type: ignore[arg-type]


def far(world: World, **other: object) -> Spec:
    """A withdrawn pair beside the right one that says something else."""
    identity, subject = world.pair(number=B2, withdrawn=True)
    return {**identity, **other}, subject


@pytest.mark.parametrize("name", KINDS)
def test_w05_what_is_stored_and_changes(name: str) -> None:
    world = World(name)
    # The same evidence throughout: only what it is read as in a row may differ.
    calls = [
        world.call(
            what,
            right,
            evidence="badge" if "claims" not in changes else str(changes["claims"]),
            **changes,
        )
        for what, right, changes in stored(world)
    ]
    every_way(world.stage, calls, changing=True)


def good_then(world: World, failing: Call) -> None:
    """Run the failing call alone, and after a good one, and a good one after."""
    good = world.call("good", world.right())
    alone(world.stage, [failing, good, failing, good])


def wrong_host(world: World) -> Iterator[Call]:
    """W06: each part raises, answers in a wrong form, or with a look-alike."""

    def fails(name: str, words: str, asks: int, **changes: object) -> Call:
        return world.call(name, (words,), asks=asks, **changes)

    rule = "must answer with pairs of an Identity and a Subject"
    for form in (
        "kind of Identity",
        "kind of Subject",
        "like an Identity",
        "like a Subject",
        "list",
        "kind of tuple",
        "none",
        "a pair bare",
        "then none",
        "none first",
        "of three",
        "as a list",
        "turned",
        "of one",
        "no identity",
        "no subject",
    ):
        words = f"DefinitionError: directory: {rule}"
        yield fails(f"find: {form}", words, 3, found=form)
    for value in ("false", "True", 0, 1, None):
        words = "DefinitionError: directory: must answer ended with a bool"
        yield fails(f"ended: {value!r}", words, 4, ended=value)
    for form in (
        "bare",
        "text",
        "none",
        "true",
        "accepted text",
        "accepted like",
        "kind of accepted",
        "accepted none",
    ):
        words = "DefinitionError: verifier: must answer with a Verified"
        yield fails(f"verify: {form}", words, 2, verified=form)
    for now in (NOW.replace(tzinfo=None), NOW.astimezone(LAGOS), "now", None):
        words = "DefinitionError: clock: must give a datetime in UTC"
        yield fails(f"clock: {now!r}", words, 1, now=now)
    for part, method, asks in (
        ("clock", "now", 1),
        ("verifier", "verify", 2),
        ("directory", "find", 3),
        ("directory", "ended", 4),
    ):
        words = f"EntryError: {part}: gave no answer"
        yield fails(f"{method} raises", words, asks, raising=method)


@pytest.mark.parametrize("name", KINDS)
def test_w06_a_host_that_fails(name: str) -> None:
    world = World(name)
    for failing in wrong_host(world):
        good_then(world, failing)


@pytest.mark.parametrize("name", KINDS)
def test_w06_what_the_host_may_do(name: str) -> None:
    world = World(name)
    none = world.call("no evidence", no("MISSING"), evidence=None)
    empty = world.call("empty evidence", world.right(), evidence="")
    alone(world.stage, [none, empty, none])
    world.host.name = "bank"
    alone(world.stage, [world.call("verifier renamed", world.right())])
    renamed = world.call(
        "evidence renamed too",
        no("WRONG_ISSUER"),
        claims=world.claims(issuer="bank"),
        evidence="renamed",
    )
    alone(world.stage, [renamed])


@pytest.mark.parametrize(
    ("part", "words"),
    [
        ("verifier", "verifier: must be a Verifier"),
        ("directory", "directory: must be a Directory"),
        ("clock", "clock: must be a function"),
        ("", ""),
        ("two lines", ""),
        ("none", ""),
        ("too long", ""),
    ],
)
def test_w06_an_entry_from_wrong_parts(part: str, words: str) -> None:
    host = Host(Stage())
    issuers = {"": "", "two lines": "a\nb", "none": None, "too long": "x" * 513}
    if part in issuers:
        host.name = issuers[part]
        words = "verifier.issuer: must be one line of at most 512 characters"
    parts: dict[str, object] = {
        "verifier": host,
        "directory": host,
        "clock": host.clock,
    }
    if part in parts:
        parts[part] = Like(parts[part])
    got = said(lambda: Entry(**parts))  # type: ignore[arg-type]
    assert got == f"DefinitionError: {words}"


def identity_parts(**other: object) -> dict[str, object]:
    return {**pair()[0], **other}


def subject_parts(**other: object) -> dict[str, object]:
    return {**pair()[1], **other}


def wrong_stored() -> Iterator[tuple[str, type, Parts, str]]:
    """W07: one wrong value in one place of what storage gives."""
    no_id = (None, "00000000-0000-0000-0000-000000000005", 5)
    line_text = "must be one line of at most 512 characters"
    moment = "must be a datetime in UTC, or None"
    places: tuple[tuple[type, str, tuple[object, ...], str], ...] = (
        (Subject, "id", no_id, "must be a UUID"),
        (Subject, "kind", ("user", None), "must be an ActorKind"),
        (Subject, "active", ("false", 1, None), "must be a bool"),
        (Identity, "id", no_id, "must be a UUID"),
        (Identity, "issuer", ("", None, "a\nb"), line_text),
        (Identity, "outside_id", ("", None, "a\nb"), line_text),
        (Identity, "subject_id", no_id, "must be a UUID"),
        (
            Identity,
            "needs_proof_after",
            (NOW.replace(tzinfo=None), "x", False, 0),
            moment,
        ),
        (Identity, "withdrawn", ("false", 0, None), "must be a bool"),
    )
    for kind, part, values, rule in places:
        whole = subject_parts if kind is Subject else identity_parts
        for value in values:
            setting = f"{kind.__name__.lower()}.{part}"
            words = f"DefinitionError: {setting}: {rule}"
            yield f"{setting} = {value!r}", kind, whole(**{part: value}), words


def test_w07_wrong_forms_from_storage() -> None:
    for name, kind, parts, words in wrong_stored():
        got = said(partial(kind, **parts))
        assert got == words, name


@pytest.mark.parametrize("name", KINDS)
def test_w07_wrong_forms_of_what_is_verified(name: str) -> None:
    world = World(name)
    naive = NOW.replace(tzinfo=None)
    wrong: tuple[tuple[str, tuple[object, ...]], ...] = (
        ("issuer", (None, "", 5)),
        ("outside_id", (None, "")),
        ("kind", ("user", None)),
        ("evidence_id", (None, "")),
        ("proved_since", (None, naive)),
        ("valid_from", (None, naive)),
        ("valid_until", (None, naive)),
    )
    for part, values in wrong:
        for number, value in enumerate(values):
            parts = world.claims(**{part: value})
            answer = gives(record_from, Verified, parts)
            kind = gives(type, answer)
            assert kind is Rejected, (part, value)
            call = world.call(
                f"{part} = {value!r}",
                no("REFUSED"),
                claims=parts,
                evidence=f"{part} {number}",
                asks=2,
            )
            call = dataclasses.replace(call, asked=call.asked[:2])
            alone(world.stage, [call])


type Fault = tuple[str, str, Callable[[World, dict[str, object]], None]]


def claim(**other: object) -> Callable[[World, dict[str, object]], None]:
    def put(world: World, changes: dict[str, object]) -> None:
        del world
        if changes["claims"] is not None:
            changes["claims"] = {**changes["claims"], **other}  # type: ignore[dict-item]

    return put


def identity(**other: object) -> Callable[[World, dict[str, object]], None]:
    def put(world: World, changes: dict[str, object]) -> None:
        del world
        changes["identity"] = {**changes["identity"], **other}  # type: ignore[dict-item]

    return put


def other_subject(world: World, changes: dict[str, object]) -> None:
    del world
    changes["identity"] = {**changes["identity"], "subject_id": A2}  # type: ignore[dict-item]


def refused(world: World, changes: dict[str, object]) -> None:
    del world
    changes["claims"] = None


def ended(world: World, changes: dict[str, object]) -> None:
    del world
    changes["ended"] = True


def inactive(world: World, changes: dict[str, object]) -> None:
    del world
    changes["subject"] = {**changes["subject"], "active": False}  # type: ignore[dict-item]


def kind_changed(world: World, changes: dict[str, object]) -> None:
    changes["subject"] = {**changes["subject"], "kind": world.other}  # type: ignore[dict-item]


#: In the order in which the paper judges them: the first of two is the reason.
FAULTS: Final[tuple[Fault, ...]] = (
    ("refuses", "REFUSED", refused),
    ("another issuer", "WRONG_ISSUER", claim(issuer="bank")),
    ("begins later", "NOT_YET_VALID", claim(valid_from=NOW + TICK)),
    ("proved later", "NOT_YET_VALID", claim(proved_since=NOW + TICK)),
    ("ends now", "EXPIRED", claim(valid_until=NOW)),
    ("stored outside ID", "UNKNOWN", identity(outside_id="ben")),
    ("stored issuer", "UNKNOWN", identity(issuer="bank")),
    ("another subject named", "UNKNOWN", other_subject),
    ("withdrawn", "WITHDRAWN", identity(withdrawn=True)),
    ("moment", "TOO_OLD", identity(needs_proof_after=NOW - TICK)),
    ("ended", "ENDED", ended),
    ("inactive", "INACTIVE", inactive),
    ("other kind", "OTHER_KIND", kind_changed),
)


@pytest.mark.parametrize("name", KINDS)
def test_w08_two_faults_of_evidence(name: str) -> None:
    world = World(name)
    for first, second in combinations(FAULTS, 2):
        identity_, subject = world.pair()
        changes: dict[str, object] = {
            "claims": world.claims(),
            "identity": identity_,
            "subject": subject,
            "ended": False,
        }
        first[2](world, changes)
        second[2](world, changes)
        what = f"{first[0]}, {second[0]}"
        stored_pair = (changes.pop("identity"), changes.pop("subject"))
        call = world.call(
            what,
            no(first[1]),
            pairs=(stored_pair,),
            evidence=what,
            **changes,
        )
        alone(world.stage, [call])


@pytest.mark.parametrize("name", KINDS)
def test_w08_a_clock_that_goes_on(name: str) -> None:
    world = World(name)
    soon = NOW + TICK
    ends_soon = world.claims(valid_until=soon)
    # Read once: what the clock says later is never used.
    call = world.call(
        "it ends while the host is asked",
        world.right(until=soon),
        claims=ends_soon,
        later=[soon],
        evidence="soon",
    )
    alone(world.stage, [call])
    early = world.claims(valid_until=START - HOUR)
    backwards = world.call(
        "an end before its start", no("EXPIRED"), claims=early, evidence="backwards"
    )
    alone(world.stage, [backwards])


class Beside:
    """Says nothing about its subclasses, so their refusal is never reached."""

    def __init_subclass__(cls, **_: object) -> None:
        pass


def a_kind_of(base: type) -> type:
    return types.new_class("Other", (Beside, base), {})


def filled(base: type, source: object) -> object:
    """An object of a kind of ``base`` that carries every part of ``source``."""
    one = object.__new__(a_kind_of(base))
    for part in dataclasses.fields(source):  # type: ignore[arg-type]
        object.__setattr__(one, part.name, getattr(source, part.name))
    return one


def refusal(call: Callable[[], object]) -> str:
    return said(call).split(":")[0]


@pytest.mark.parametrize("name", KINDS)
def test_w09_roads_to_the_mark_of_an_entry(
    name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = World(name)
    trusted, other = world.desk, gives(Entry, world.host, world.host, world.host.clock)
    own, foreign = actor_at(trusted, "badge"), actor_at(other, "badge")
    mark = own.origin
    for one in (own, trusted):
        got = (gives(copy.copy, one), gives(copy.deepcopy, one))
        assert got[0] is one
        assert got[1] is one
    for source, carried in ((foreign, foreign.origin), (other, foreign.origin)):
        deep = gives(copy.deepcopy, source, {id(carried): mark})
        assert deep is source
        made = gives(trusted.made, deep)
        assert made is False
    assert_not_pickled("actor", foreign, foreign.origin, mark, monkeypatch)
    assert_not_pickled("entry", other, foreign.origin, mark, monkeypatch)
    _built_and_assigned(world, own)
    _not_made(world, own)
    _made_no_other_way(own, trusted, other)


def _built_and_assigned(world: World, own: Actor) -> None:
    for base in (Actor, Entry):
        got = refusal(partial(type, "Other", (base,), {}))
        assert got == "DefinitionError", base
    trusted = world.desk
    subject = gives(Subject, **subject_parts())
    stored_identity = gives(Identity, **identity_parts())
    for one, part in (
        (own, "kind"),
        (trusted, "issuer"),
        (subject, "active"),
        (stored_identity, "withdrawn"),
    ):
        got = refusal(partial(setattr, one, part, None))
        assert got == "FrozenInstanceError", part


def _not_made(world: World, own: Actor) -> None:
    trusted = world.desk
    mark = own.origin
    kind_of_actor = filled(Actor, own)
    subject = gives(Subject, **subject_parts())
    for one in (None, subject, mark, own.identity_id, kind_of_actor):
        got = gives(trusted.made, one)
        assert got is False
    kind_of_entry = filled(Entry, trusted)
    got_words = refusal(partial(Entry.made, kind_of_entry, own))
    assert got_words == "DefinitionError"
    asked = len(world.stage.frames[-1].asked)
    words = said(partial(Entry.actor, kind_of_entry, "badge"))
    assert words == "DefinitionError: entry: must be an Entry"
    assert len(world.stage.frames[-1].asked) == asked


def _made_no_other_way(own: Actor, trusted: Entry[str], other: Entry[str]) -> None:
    parts = {
        "subject_id": own.subject_id,
        "kind": own.kind,
        "identity_id": own.identity_id,
        "evidence_id": own.evidence_id,
        "valid_until": own.valid_until,
        "origin": own.origin,
    }
    got = [
        said(Actor),
        said(lambda: Actor(own)),  # type: ignore[arg-type]
        said(lambda: Actor(**parts)),  # type: ignore[call-arg, arg-type]
        said(lambda: dataclasses.replace(own)),
    ]
    if sys.version_info >= (3, 13):
        got.append(said(lambda: copy.replace(own)))  # type: ignore[attr-defined]
    assert "made" not in got
    equal = gives(lambda: trusted == other)
    assert equal is False
