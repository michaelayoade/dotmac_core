"""K11b: the small worlds W07 and W10 to W17 of a gate, each judged by the paper.

Every answer is compared whole: the very actor and delegation, and ``made`` by the
right gate. W10 to W14 are lists of calls, run alone, each right after each at the
same gate, and each while the host is asked for another (W13 changes what is
stored, so not the last). The rest are single calls.
"""

import copy
import dataclasses
import types
from collections.abc import Callable, Iterator, Mapping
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
    B8,
    C1,
    C2,
    C8,
    C9,
    E1,
    E2,
    END,
    F1,
    F2,
    F3,
    HIGH,
    HOUR,
    NOW,
    T71,
    T72,
    TICK,
    Answer,
    Call,
    Frame,
    Host,
    Like,
    Parts,
    Scene,
    Stage,
    Stored,
    Vault,
    alone,
    claims,
    context,
    delegated_is,
    every_way,
    held,
    line,
    not_delegated,
    own_is,
    pair,
    uid,
)

from dotmac_core.actor import Actor, ActorKind, Entry, Subject
from dotmac_core.context import Context, Delegation, Gate, Line, Reach
from dotmac_core.fields import Accepted

LAGOS: Final = ZoneInfo("Africa/Lagos")
LONG: Final = NOW + 5 * HOUR
NOT_MADE: Final = "DefinitionError: actor: must be made by an entry of this gate"


class Desk:
    """An entry of the gate, and the people and programs that it signs in."""

    def __init__(self, stage: Stage, number: int) -> None:
        self.host = Host(stage, number)
        self.entry = gives(Entry, self.host, self.host, self.host.clock)

    def sign(
        self,
        subject: int | object = A1,
        *,
        identity: object = B1,
        program: bool = False,
        until: object = END,
    ) -> Actor:
        """Sign somebody in, an hour before now, so that the evidence may end now."""
        kind = ActorKind.SERVICE if program else ActorKind.USER
        self.host.scene = Scene(
            now=NOW - HOUR,
            claims=claims(kind, valid_until=until),
            pairs=(pair(kind, number=identity, names=subject),),  # type: ignore[arg-type]
        )
        answer = gives(self.entry.actor, "badge")
        kind_of = gives(type, answer)
        assert kind_of is Accepted
        actor = read(answer, "value")
        made_of = gives(type, actor)
        assert made_of is Actor
        return actor  # type: ignore[return-value]

    def person(self, until: object = END) -> Actor:
        return self.sign(A1, until=until)

    def program(self, until: object = END) -> Actor:
        return self.sign(C1, identity=B8, program=True, until=until)


class World:
    """One storage and clock, one gate, and the entries it may have."""

    def __init__(self) -> None:
        self.stage = Stage()
        self.desks = [Desk(self.stage, number) for number in (1, 2, 3, 4)]
        self.vault = Vault(self.stage, 1)
        self.gate = self.gate_of(self.desks[0])

    def gate_of(
        self, *desks: Desk, vault: Vault | None = None, clock: Vault | None = None
    ) -> Gate:
        stored = self.vault if vault is None else vault
        timer = self.vault if clock is None else clock
        entries = tuple(one.entry for one in desks)
        return gives(Gate, entries, stored, timer.clock)


@dataclasses.dataclass(frozen=True)
class How:
    """How a call at a gate is made, and what storage holds while it runs."""

    flow: object = E1
    number: object = F1
    #: Another object than the storage that keeps the time.
    clock: Vault | None = None
    scene: Stored | None = None
    asks: int | None = None


def at_gate(
    name: str, vault: Vault, right: Answer, how: How, ask: Callable[[Frame], Answer]
) -> Call:
    stored = vault.scene if how.scene is None else how.scene
    timer = vault if how.clock is None else how.clock
    holds: tuple[tuple[Vault, Stored], ...] = ((vault, stored),)
    if timer is not vault:
        holds = (*holds, (timer, dataclasses.replace(timer.scene, now=stored.now)))
    asked: tuple[Answer, ...] = (
        ("gate now", timer.number),
        ("delegation", vault.number, how.number),
    )
    return Call(name, holds, ask, right, asked)


def own(
    name: str, gate: Gate, vault: Vault, actor: object, right: Answer, **given: object
) -> Call:
    how = How(**given)  # type: ignore[arg-type]

    def ask(frame: Frame) -> Answer:
        call = partial(gate.own, actor, how.flow)  # type: ignore[arg-type]
        return context(gate, actor, call, frame)

    call = at_gate(name, vault, right, how, ask)
    asks = 1 if how.asks is None else how.asks
    return dataclasses.replace(call, asked=call.asked[:asks])


def by_delegation(
    name: str, gate: Gate, vault: Vault, actor: object, right: Answer, **given: object
) -> Call:
    how = How(**given)  # type: ignore[arg-type]

    def ask(frame: Frame) -> Answer:
        call = partial(gate.delegated, actor, how.flow, how.number)  # type: ignore[arg-type]
        return context(gate, actor, call, frame)

    call = at_gate(name, vault, right, how, ask)
    asks = 2 if how.asks is None else how.asks
    return dataclasses.replace(call, asked=call.asked[:asks])


def expired() -> Answer:
    return ("no", "NotSignedIn", "EXPIRED")


def himself(world: World, name: str, actors: tuple[Actor, Actor]) -> list[Call]:
    """W10 for the actor himself: one whose evidence ends later, one ending now."""
    actor, ended = actors
    rows = {
        "for himself": (actor, own_is(), NOW),
        "a tick before its end": (actor, own_is(), END - TICK),
        "evidence ends now": (ended, expired(), NOW),
        "clock at the end": (actor, expired(), END),
    }
    return [
        own(
            f"{name} {what}",
            world.gate,
            world.vault,
            who,
            right,
            scene=Stored(now=now, held=held()),
        )
        for what, (who, right, now) in rows.items()
    ]


def times(world: World) -> list[Call]:
    """W10: only the clock, the end of the evidence or of the delegation differs."""
    desk = world.desks[0]
    gate, vault = world.gate, world.vault
    stored = Stored(held=held())
    person, robot = desk.person(), desk.program()
    ended_person, ended_robot = desk.person(NOW), desk.program(NOW)
    longer = desk.program(LONG)
    calls = []
    for name, actors in {
        "person": (person, ended_person),
        "program": (robot, ended_robot),
    }.items():
        calls += himself(world, name, actors)
    soon = Stored(held=held(valid_until=NOW + HOUR))
    long = Stored(held=held(id=F3, valid_until=LONG))
    rows: tuple[tuple[str, Actor, Answer, Stored, object, int], ...] = (
        ("all right", robot, delegated_is(), stored, F1, 2),
        (
            "a tick before the end of its evidence",
            robot,
            delegated_is(),
            dataclasses.replace(stored, now=END - TICK),
            F1,
            2,
        ),
        (
            "a tick before its end",
            robot,
            delegated_is(),
            Stored(held=held(valid_until=NOW + TICK)),
            F1,
            2,
        ),
        ("with longer evidence", longer, delegated_is(), stored, F1, 2),
        ("a long delegation", robot, delegated_is(number=F3), long, F3, 2),
        (
            "clock at its end",
            robot,
            not_delegated("EXPIRED"),
            dataclasses.replace(soon, now=NOW + HOUR),
            F1,
            2,
        ),
        (
            "it ends now",
            robot,
            not_delegated("EXPIRED"),
            Stored(held=held(valid_until=NOW)),
            F1,
            2,
        ),
        ("evidence ends now", ended_robot, expired(), stored, F1, 1),
        (
            "clock at the end of the evidence",
            robot,
            expired(),
            dataclasses.replace(stored, now=END),
            F1,
            1,
        ),
        (
            "long delegation, clock at the end of the evidence",
            robot,
            expired(),
            dataclasses.replace(long, now=END),
            F3,
            1,
        ),
    )
    calls += [
        by_delegation(
            f"by delegation, {name}",
            gate,
            vault,
            actor,
            right,
            scene=scene,
            number=number,
            asks=asks,
        )
        for name, actor, right, scene, number, asks in rows
    ]
    return calls


def test_w10_times_at_a_gate() -> None:
    world = World()
    every_way(world.stage, times(world))


def askers(world: World) -> list[Call]:
    """W11: only the actor differs; the fourth entry isn't the gate's."""
    first, second, last, outside = world.desks
    gate = world.gate_of(first, second, last)
    vault = world.vault
    robot, giver = first.program(), first.person()
    calls = []

    def both(
        name: str, actor: object, himself: Answer, acting: Answer, asks: int = 2
    ) -> None:
        calls.append(
            own(
                f"{name} for himself",
                gate,
                vault,
                actor,
                himself,
                asks=1 if himself[0] != NOT_MADE else 0,
            )
        )
        calls.append(
            by_delegation(
                f"{name} by delegation", gate, vault, actor, acting, asks=asks
            )
        )

    for name, actor in {
        "robot": robot,
        "robot of the second entry": second.program(),
        "robot of the last entry": last.program(),
    }.items():
        both(name, actor, own_is(), delegated_is())
    subject = gives(Subject, id=C1, kind=ActorKind.SERVICE, active=True)
    strangers: dict[str, object] = {
        "equal robot of a foreign entry": outside.program(),
        "equal giver of a foreign entry": outside.person(),
        "no actor": None,
        "a subject": subject,
        "an ID": C1,
    }
    for name, actor in strangers.items():
        both(name, actor, (NOT_MADE,), (NOT_MADE,), asks=0)
    refused = not_delegated("OTHER_SERVICE")
    for name, actor in {
        "another program": first.sign(C2, identity=B2, program=True),
        "identity with the program's ID": first.sign(C9, identity=C1, program=True),
        "identity with its own ID": first.sign(C8, identity=C8, program=True),
        "the giver": giver,
        "another person": first.sign(A2, identity=B7),
        "a person with the program's ID": first.sign(C1, identity=B2),
    }.items():
        both(name, actor, own_is(), refused)
    return calls


def test_w11_who_asks_a_gate() -> None:
    world = World()
    every_way(world.stage, askers(world))


def two_gates(world: World) -> tuple[list[Call], list[tuple[Gate, Gate, Call, Call]]]:
    """W12: gates that differ in one part; one delegation ID, another state in each."""
    first, second = world.desks[0], world.desks[1]
    one, other_storage = world.vault, Vault(world.stage, 2)
    gates = {
        "first": world.gate,
        "storage": world.gate_of(first, vault=other_storage, clock=one),
        "clock": world.gate_of(first, clock=other_storage),
        "entries": world.gate_of(second),
        "same": world.gate_of(first),
    }
    robot, person, theirs = first.program(), first.person(), second.program()
    stored = Stored(held=held())
    calls = [
        own("first, own", gates["first"], one, robot, own_is(), scene=stored),
        by_delegation(
            "first, by delegation",
            gates["first"],
            one,
            robot,
            delegated_is(),
            scene=stored,
        ),
    ]
    variants: tuple[tuple[str, Stored, Answer], ...] = (
        (
            "withdrawn there",
            Stored(held=held(withdrawn=True)),
            not_delegated("WITHDRAWN"),
        ),
        (
            "another giver and tenant there",
            Stored(held=held(giver_id=A2, tenant_id=T72, giver={"id": A2})),
            delegated_is(giver=A2, tenant=T72),
        ),
        ("empty", Stored(held=None), not_delegated("UNKNOWN")),
    )
    for name, scene, right in variants:
        gate = gates["storage"]
        calls.append(
            own(
                f"{name}, own",
                gate,
                other_storage,
                robot,
                own_is(),
                scene=scene,
                clock=one,
            )
        )
        calls.append(
            by_delegation(
                f"{name}, by delegation",
                gate,
                other_storage,
                robot,
                right,
                scene=scene,
                clock=one,
            )
        )
    for name, (gate, actor) in {
        "other entries, its own actor": (gates["entries"], theirs),
        "no part differs": (gates["same"], robot),
    }.items():
        calls.append(own(f"{name}, own", gate, one, actor, own_is(), scene=stored))
        calls.append(
            by_delegation(
                f"{name}, by delegation",
                gate,
                one,
                actor,
                delegated_is(),
                scene=stored,
            )
        )
    calls += [
        own(
            "other entries, own",
            gates["entries"],
            one,
            robot,
            (NOT_MADE,),
            scene=stored,
            asks=0,
        ),
        by_delegation(
            "other entries, by delegation",
            gates["entries"],
            one,
            robot,
            (NOT_MADE,),
            scene=stored,
            asks=0,
        ),
    ]
    late = Stored(now=END, held=held())
    for call in (
        own(
            "other clock, own",
            gates["clock"],
            one,
            robot,
            expired(),
            scene=late,
            clock=other_storage,
        ),
        by_delegation(
            "other clock, by delegation",
            gates["clock"],
            one,
            robot,
            expired(),
            scene=late,
            clock=other_storage,
            asks=1,
        ),
    ):
        # The first gate's clock stays at now; only the other one is after the end.
        (vault, _), (timer, after) = call.holds
        calls.append(dataclasses.replace(call, holds=((vault, stored), (timer, after))))
    two = (gates["first"], gates["same"])
    made = [
        (
            *two,
            own("adé", two[0], one, person, own_is(), scene=stored),
            own("adé", two[1], one, person, own_is(), scene=stored),
        ),
        (
            *two,
            own("robot", two[0], one, robot, own_is(), scene=stored),
            own("robot", two[1], one, robot, own_is(), scene=stored),
        ),
        (
            *two,
            by_delegation(
                "delegated", two[0], one, robot, delegated_is(), scene=stored
            ),
            by_delegation(
                "delegated", two[1], one, robot, delegated_is(), scene=stored
            ),
        ),
    ]
    return calls, made


def context_of(gate: Gate, actor: Actor, number: object = None) -> Context:
    call = (
        partial(gate.own, actor, E1)
        if number is None
        else partial(gate.delegated, actor, E1, number)  # type: ignore[arg-type]
    )
    answer = gives(call)
    kind = gives(type, answer)
    assert kind is Accepted
    made = read(answer, "value")
    made_of = gives(type, made)
    assert made_of is Context
    return made  # type: ignore[return-value]


def test_w12_two_gates() -> None:
    world = World()
    calls, _ = two_gates(world)
    every_way(world.stage, calls)
    first = world.desks[0]
    one, other = world.gate, world.gate_of(first)
    for actor, number in (
        (first.person(), None),
        (first.program(), None),
        (first.program(), F1),
    ):
        mine, theirs = context_of(one, actor, number), context_of(other, actor, number)
        for _ in range(2):
            one_own = gives(one.made, mine)
            other_own = gives(other.made, theirs)
            assert one_own is True, number
            assert other_own is True, number
            one_crossed = gives(one.made, theirs)
            other_crossed = gives(other.made, mine)
            assert one_crossed is False, number
            assert other_crossed is False, number


#: What storage keeps, and what the program and the giver are answered.
type Change = tuple[str, dict[str, object], Answer | None]


def changes() -> Iterator[Change]:
    """W13: ``None`` for the program's answer: UNKNOWN, for the giver too."""
    stranger = uid(A1.int + HIGH)
    other_lines = (gives(Line, **line(action="view", reach=Reach.OWN)),)
    good = delegated_is()
    yield "all right", {}, good
    yield "other lines", {"lines": other_lines}, good
    yield "ends a tick later", {"valid_until": NOW + TICK}, good
    yield "ends after the evidence", {"valid_until": LONG}, good
    unknown: tuple[tuple[str, dict[str, object]], ...] = (
        ("another delegation than asked", {"id": F2}),
        ("its ID is the correlation ID", {"id": E1}),
        ("another delegation, differs at the start", {"id": uid(F1.int + HIGH)}),
        ("another giver, differs at the start", {"giver": {"id": stranger}}),
        ("another giver beside it", {"giver": {"id": A2}}),
        ("names another giver than beside it", {"giver_id": A2}),
        ("its ID is that of the program", {"id": C1}),
        ("its ID is that of the program's identity", {"id": B8}),
        ("the giver beside it has the tenant's ID", {"giver": {"id": T71}}),
        ("the giver beside it has the delegation's ID", {"giver": {"id": F1}}),
        ("names itself as giver", {"giver_id": F1}),
        ("names its service as giver, a person beside", {"giver_id": C1}),
        ("the subject of the service as giver", {"giver": {"id": C1}}),
        ("giver and service the same, a person", {"giver_id": C1, "giver": {"id": C1}}),
        ("its giver ID is its tenant", {"giver_id": T71}),
    )
    yield "nothing stored", {"nothing": True}, None
    for name, parts in unknown:
        yield name, parts, None
    near = uid(C1.int + HIGH)
    yield (
        "giver and service differ at the start",
        {"giver_id": near, "giver": {"id": near}},
        delegated_is(giver=near),
    )
    refused = not_delegated("OTHER_SERVICE")
    for name, parts in (
        ("for a service that differs at the start", {"service_id": near}),
        ("another service, the giver has the asker's ID", _named(C1)),
        (
            "another service, the tenant has the asker's ID",
            {"tenant_id": C1, "service_id": C2},
        ),
        ("for another service", {"service_id": C2}),
        ("for the identity of the service", {"service_id": B8}),
        ("service ID of the delegation", {"service_id": F1}),
        ("service ID of the tenant", {"service_id": T71}),
    ):
        yield name, parts, refused
    yield "another giver, and named so", _giver(A2), delegated_is(giver=A2)
    yield "tenant ID of the service", {"tenant_id": C1}, delegated_is(tenant=C1)
    yield "tenant ID of the giver", {"tenant_id": A1}, delegated_is(tenant=A1)
    yield "tenant ID of the delegation", {"tenant_id": F1}, delegated_is(tenant=F1)
    yield "giver ID of the delegation", _giver(F1), delegated_is(giver=F1)
    yield "another tenant", {"tenant_id": T72}, delegated_is(tenant=T72)
    yield "withdrawn", {"withdrawn": True}, not_delegated("WITHDRAWN")
    yield "ends now", {"valid_until": NOW}, not_delegated("EXPIRED")
    giver = not_delegated("GIVER")
    yield "giver inactive", {"giver": {"active": False}}, giver
    yield "giver a program", {"giver": {"kind": ActorKind.SERVICE}}, giver
    yield (
        "giver an inactive program",
        {"giver": {"kind": ActorKind.SERVICE, "active": False}},
        giver,
    )


def _giver(number: object) -> dict[str, object]:
    return {"giver_id": number, "giver": {"id": number}}


def _named(number: object) -> dict[str, object]:
    return {**_giver(number), "service_id": C2}


def kept(parts: Mapping[str, object]) -> Stored:
    if "nothing" in parts:
        return Stored(held=None)
    return Stored(held=held(**parts))  # type: ignore[arg-type]


def changing(world: World, *, program: bool) -> list[Call]:
    desk = world.desks[0]
    actor = desk.program() if program else desk.person()
    calls = []
    for name, parts, right in changes():
        if right is None:
            answer = not_delegated("UNKNOWN")
        else:
            answer = right if program else not_delegated("OTHER_SERVICE")
        calls.append(
            by_delegation(
                name, world.gate, world.vault, actor, answer, scene=kept(parts)
            )
        )
    return calls


@pytest.mark.parametrize("program", [True, False], ids=["program", "giver"])
def test_w13_a_delegation_that_changes(program: bool) -> None:  # noqa: FBT001
    world = World()
    every_way(world.stage, changing(world, program=program), changing=True)


def side_by_side(world: World) -> list[Call]:
    """W14: two of everything; what is handed on is the right one of two."""
    first, second = world.desks[0], world.desks[1]
    gate, vault = world.gate_of(first, second), world.vault
    robot, equal = first.program(), second.program()
    others = held(id=C1, service_id=C2)
    stored = Stored(
        by_id={F1: held(), F2: held(id=F2, tenant_id=T72), C1: others},
    )
    one = Stored(held=held())
    calls = [
        by_delegation(name, gate, vault, actor, right, scene=stored, **more)
        for name, actor, right, more in (
            ("first delegation", robot, delegated_is(), {}),
            ("equal robot, first delegation", equal, delegated_is(), {}),
            (
                "second delegation",
                robot,
                delegated_is(number=F2, tenant=T72),
                {"number": F2},
            ),
            ("other correlation", robot, delegated_is(flow=E2), {"flow": E2}),
            (
                "a delegation with the program's ID, for another",
                robot,
                not_delegated("OTHER_SERVICE"),
                {"number": C1},
            ),
            ("unknown delegation", robot, not_delegated("UNKNOWN"), {"number": F3}),
        )
    ]
    calls += [
        own(name, gate, vault, actor, right, scene=stored, **more)
        for name, actor, right, more in (
            ("robot for himself", robot, own_is(), {}),
            ("equal robot for himself", equal, own_is(), {}),
            ("robot, other correlation", robot, own_is(E2), {"flow": E2}),
            ("the giver", first.person(), own_is(), {}),
            ("another person", first.sign(A2, identity=B2), own_is(), {}),
        )
    ]
    calls += [
        by_delegation(
            f"one answer to every ID, {name}",
            gate,
            vault,
            robot,
            right,
            number=number,
            scene=one,
        )
        for name, number, right in (
            ("the right one", F1, delegated_is()),
            ("another", F2, not_delegated("UNKNOWN")),
            ("the giver's", A1, not_delegated("UNKNOWN")),
            ("the service's", C1, not_delegated("UNKNOWN")),
            ("the tenant's", T71, not_delegated("UNKNOWN")),
        )
    ]
    return calls


def test_w14_two_works_side_by_side() -> None:
    world = World()
    every_way(world.stage, side_by_side(world))


def good_then(world: World, good: Call, failing: Call) -> None:
    alone(world.stage, [failing, good, failing, good])


def failing_storage() -> Iterator[tuple[str, Stored, tuple[str, ...], int]]:
    """W15: what storage answers, what is raised, and the questions asked."""
    rule = "must answer with a Delegation and the Subject of its giver"
    for form in (
        "list",
        "kind of tuple",
        "alone",
        "turned",
        "three",
        "one",
        "false",
        "empty",
        "no giver",
        "like a Delegation",
        "like a Subject",
        "kind of Delegation",
        "kind of Subject",
    ):
        words = (f"DefinitionError: delegations: {rule}",)
        yield form, Stored(held=held(), found=form), words, 2
    words = ("EntryError: delegations: gave no answer",)
    yield "find raises", Stored(held=held(), raising="find"), words, 2


@pytest.mark.parametrize("who", ["person", "program", "delegation"])
def test_w15_a_gate_whose_host_fails(who: str) -> None:
    world = World()
    desk, gate, vault = world.desks[0], world.gate, world.vault
    actor = desk.person() if who == "person" else desk.program()
    ended = desk.person(NOW) if who == "person" else desk.program(NOW)
    foreign = world.desks[3].person()
    make = by_delegation if who == "delegation" else own
    right = delegated_is() if who == "delegation" else own_is()
    stored = Stored(held=held())
    good = make("good", gate, vault, actor, right, scene=stored)
    for now in (NOW.replace(tzinfo=None), NOW.astimezone(LAGOS), "now", None):
        words = ("DefinitionError: clock: must give a datetime in UTC",)
        scene = dataclasses.replace(stored, now=now)
        bad = make(f"clock: {now!r}", gate, vault, actor, words, scene=scene, asks=1)
        good_then(world, good, bad)
    broken = dataclasses.replace(stored, raising="now")
    words = ("EntryError: clock: gave no answer",)
    bad = make("clock raises", gate, vault, actor, words, scene=broken, asks=1)
    good_then(world, good, bad)
    for flow in (None, str(E1), 5):
        words = ("DefinitionError: correlation_id: must be a UUID",)
        bad = make(f"{flow!r}", gate, vault, actor, words, flow=flow, asks=0)
        good_then(world, good, bad)
    extra = {"number": None} if who == "delegation" else {}
    wrong = make(
        "foreign actor, wrong IDs and no clock",
        gate,
        vault,
        foreign,
        (NOT_MADE,),
        flow=None,
        scene=broken,
        asks=0,
        **extra,
    )
    good_then(world, good, wrong)
    silent = Stored(held=held(), raising="find")
    gone = make(
        "evidence ends now, storage raises",
        gate,
        vault,
        ended,
        expired(),
        scene=silent,
        asks=1,
    )
    good_then(world, good, gone)
    if who == "delegation":
        for name, scene, words, count in failing_storage():
            bad = by_delegation(
                name, gate, vault, actor, words, scene=scene, asks=count
            )
            good_then(world, good, bad)
        for number in (None, str(F1), 5):
            words = ("DefinitionError: delegation_id: must be a UUID",)
            bad = by_delegation(
                f"{number!r}", gate, vault, actor, words, number=number, asks=0
            )
            good_then(world, good, bad)


@pytest.mark.parametrize(
    ("part", "words"),
    [
        ("no entries", "entries: must be a tuple of Entry, not empty"),
        ("a list of entries", "entries: must be a tuple of Entry, not empty"),
        ("an entry and None", "entries: must be a tuple of Entry, not empty"),
        ("None and an entry", "entries: must be a tuple of Entry, not empty"),
        ("storage", "delegations: must be a Delegations"),
        ("clock", "clock: must be a function"),
    ],
)
def test_w15_a_gate_from_wrong_parts(part: str, words: str) -> None:
    world = World()
    entry = world.desks[0].entry
    wrong: dict[str, object] = {
        "no entries": (),
        "a list of entries": [entry],
        "an entry and None": (entry, None),
        "None and an entry": (None, entry),
    }
    entries: object = wrong.get(part, (entry,))
    storage: object = Like(world.vault) if part == "storage" else world.vault
    clock: object = NOW if part == "clock" else world.vault.clock
    got = said(lambda: Gate(entries, storage, clock))  # type: ignore[arg-type]
    assert got == f"DefinitionError: {words}"


#: In the order in which the paper judges them: the first of two is the reason.
FAULTS: Final[tuple[tuple[str, str, Parts], ...]] = (
    ("another delegation", "UNKNOWN", {"id": F2}),
    ("another giver beside it", "UNKNOWN", {"giver": {"id": A2}}),
    ("another service", "OTHER_SERVICE", {"service_id": C2}),
    ("withdrawn", "WITHDRAWN", {"withdrawn": True}),
    ("ends now", "EXPIRED", {"valid_until": NOW}),
    ("giver inactive", "GIVER", {"giver": {"active": False}}),
    ("giver a program", "GIVER", {"giver": {"kind": ActorKind.SERVICE}}),
)


def test_w16_two_faults_of_a_delegation() -> None:
    world = World()
    desk = world.desks[0]
    robot = desk.program()
    for first, second in combinations(FAULTS, 2):
        parts = {**first[2], **second[2]}
        if "giver" in first[2] and "giver" in second[2]:
            parts["giver"] = {**first[2]["giver"], **second[2]["giver"]}  # type: ignore[dict-item]
        name = f"{first[0]}, {second[0]}"
        call = by_delegation(
            name,
            world.gate,
            world.vault,
            robot,
            not_delegated(first[1]),
            scene=kept(parts),
        )
        alone(world.stage, [call])
    soon = NOW + TICK
    stored = held()
    ends_soon = held(valid_until=soon)
    for name, actor, kept_as, right in (
        ("the delegation ends while asked", robot, ends_soon, delegated_is()),
        ("the evidence ends while asked", desk.program(soon), stored, delegated_is()),
        (
            "a person, and another delegation",
            desk.person(),
            held(id=F2),
            not_delegated("UNKNOWN"),
        ),
    ):
        scene = Stored(held=kept_as, later=[soon])
        call = by_delegation(name, world.gate, world.vault, actor, right, scene=scene)
        alone(world.stage, [call])


def wrong_kept() -> Iterator[tuple[str, type, Parts, str]]:
    """W07 at a gate: one wrong value in one place of Line and Delegation."""
    no_id = (None, "00000000-0000-0000-0000-000000000005", 5)
    one = gives(Line, **line())

    class Below(Line):  # type: ignore[misc]
        pass

    below = gives(Below, **line())
    lines = "must be a tuple of Line, not empty"
    places: tuple[tuple[type, str, tuple[object, ...], str], ...] = (
        (Line, "doctype", ("*", "node", None), "must be the key of a DocType"),
        (Line, "action", ("*", "", None), "must be a name"),
        (Line, "reach", ("all", None), "must be a Reach"),
        (
            Line,
            "fields",
            ("all", {"name"}, None, frozenset({"*"}), frozenset({"name", "*"})),
            "must be a frozenset of names",
        ),
        (Delegation, "id", no_id, "must be a UUID"),
        (Delegation, "giver_id", no_id, "must be a UUID"),
        (Delegation, "service_id", no_id, "must be a UUID"),
        (Delegation, "tenant_id", no_id, "must be a UUID"),
        (
            Delegation,
            "lines",
            ((), [one], None, "all", (one, "all"), ("all", one), (below,)),
            lines,
        ),
        (
            Delegation,
            "valid_until",
            (NOW.replace(tzinfo=None), None, "x"),
            "must be a datetime in UTC",
        ),
        (Delegation, "withdrawn", ("false", 0, None), "must be a bool"),
    )
    for kind, part, values, rule in places:
        whole = line() if kind is Line else {**held()[0], "lines": (one,)}
        for value in values:
            setting = f"{kind.__name__.lower()}.{part}"
            words = f"DefinitionError: {setting}: {rule}"
            yield f"{setting} = {value!r}", kind, {**whole, part: value}, words


def test_w07_wrong_forms_of_what_is_kept() -> None:
    for name, kind, parts, words in wrong_kept():
        got = said(partial(kind, **parts))
        assert got == words, name


class Beside:
    """Says nothing about its subclasses, so their refusal is never reached."""

    def __init_subclass__(cls, **_: object) -> None:
        pass


def filled(base: type, source: object) -> object:
    """An object of a kind of ``base`` that carries every part of ``source``."""
    one = object.__new__(types.new_class("Other", (Beside, base), {}))
    for part in dataclasses.fields(source):  # type: ignore[arg-type]
        object.__setattr__(one, part.name, getattr(source, part.name))
    return one


def refusal(call: Callable[[], object]) -> str:
    return said(call).split(":")[0]


def test_w17_roads_to_the_mark_of_a_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    world = World()
    trusted = world.gate
    other = world.gate_of(world.desks[0])
    actor = world.desks[0].program()
    own_one = context_of(trusted, actor, F1)
    foreign = context_of(other, actor, F1)
    mark = own_one.origin
    for one in (own_one, trusted):
        got = (gives(copy.copy, one), gives(copy.deepcopy, one))
        assert got[0] is one
        assert got[1] is one
    for source in (foreign, other):
        deep = gives(copy.deepcopy, source, {id(foreign.origin): mark})
        assert deep is source
    made = gives(trusted.made, foreign)
    assert made is False
    assert_not_pickled("context", foreign, foreign.origin, mark, monkeypatch)
    assert_not_pickled("gate", other, foreign.origin, mark, monkeypatch)
    _built_and_assigned(world, own_one)
    _not_made(trusted, own_one, actor)
    _made_no_other_way(own_one, trusted, other, context_of(trusted, actor, F1))


def _built_and_assigned(world: World, own_one: Context) -> None:
    for base in (Context, Gate):
        got = refusal(partial(type, "Other", (base,), {}))
        assert got == "DefinitionError", base
    trusted = world.gate
    delegation = gives(Delegation, **{**held()[0], "lines": (gives(Line, **line()),)})
    one_line = gives(Line, **line())
    for one, part in (
        (own_one, "actor"),
        (trusted, "_clock"),
        (delegation, "withdrawn"),
        (one_line, "reach"),
    ):
        got = refusal(partial(setattr, one, part, None))
        assert got == "FrozenInstanceError", part


def _not_made(trusted: Gate, own_one: Context, actor: Actor) -> None:
    kind_of_context = filled(Context, own_one)
    for one in (None, actor, own_one.origin, kind_of_context):
        got = gives(trusted.made, one)
        assert got is False
    kind_of_gate = filled(Gate, trusted)
    got_words = refusal(partial(Gate.made, kind_of_gate, own_one))
    assert got_words == "DefinitionError"
    for call in (
        partial(Gate.own, kind_of_gate, actor, E1),
        partial(Gate.delegated, kind_of_gate, actor, E1, F1),
    ):
        words = said(call)
        assert words == "DefinitionError: gate: must be a Gate"


def _made_no_other_way(
    own_one: Context, trusted: Gate, other: Gate, equal: Context
) -> None:
    parts = {
        "actor": own_one.actor,
        "correlation_id": own_one.correlation_id,
        "delegation": own_one.delegation,
        "origin": own_one.origin,
    }
    got = [
        said(Context),
        said(lambda: Context(own_one)),  # type: ignore[arg-type]
        said(lambda: Context(**parts)),  # type: ignore[call-arg, arg-type]
        said(lambda: dataclasses.replace(own_one)),
    ]
    assert "made" not in got
    same_context = gives(lambda: own_one == equal)
    assert same_context is False
    same_gate = gives(lambda: trusted == other)
    assert same_gate is False
