"""The small world of K11b: every context in it, worked out again from the paper.

``docs/K11b-context.md``, "The small world". The reckoning here reads only what the
test wrote down about each delegation, giver and clock, never the program's parts.
"""

from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from itertools import permutations, product
from typing import Any, NamedTuple, override
from uuid import UUID

from fixed import gives, said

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
from dotmac_core.context import (
    Context,
    Delegation,
    DelegationReason,
    Delegations,
    Gate,
    Given,
    Line,
    NotDelegated,
    Reach,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
TICK = timedelta(microseconds=1)
#: When the evidence of every actor ends.
END = NOW + timedelta(hours=1)
USER, SERVICE = ActorKind.USER, ActorKind.SERVICE
ADA, BOT, BOB, EVE = UUID(int=1), UUID(int=2), UUID(int=3), UUID(int=4)
PEOPLE = {"ada": (ADA, USER), "bot": (BOT, SERVICE), "bob": (BOB, SERVICE)}
TENANT = UUID(int=9)
#: The two delegations that are stored, and an ID of none.
FIRST, SECOND_ID, NONE = UUID(int=21), UUID(int=22), UUID(int=23)
#: The first ends before the evidence does, the second after it.
ENDS = {FIRST: NOW + timedelta(minutes=30), SECOND_ID: NOW + 2 * timedelta(hours=1)}
FLOWS = (UUID(int=31), UUID(int=32))

LINES_RULE = "delegation.lines: must be a tuple of Line, not empty"
PAIR_RULE = "delegations: must answer with a Delegation and the Subject of its giver"
ENTRIES_RULE = "entries: must be a tuple of Entry, not empty"


def anew(one: UUID) -> UUID:
    return UUID(int=one.int)


class Names(Verifier[str], Directory):
    """Made up: the evidence is a name, and each name is known."""

    def __init__(self, issuer: str) -> None:
        self.name = issuer

    @property
    @override
    def issuer(self) -> str:
        return self.name

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return record_from(
            Verified,
            {
                "issuer": self.name,
                "outside_id": evidence,
                "kind": PEOPLE[evidence][1],
                "evidence_id": f"session of {evidence}",
                "valid_from": NOW - timedelta(hours=1),
                "valid_until": END,
            },
        )

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        one, kind = PEOPLE[outside_id]
        identity = Identity(
            id=UUID(int=100 + one.int),
            issuer=issuer,
            outside_id=outside_id,
            subject_id=one,
            withdrawn=False,
        )
        return ((identity, Subject(id=one, kind=kind, active=True)),)


def early() -> datetime:
    return NOW - timedelta(minutes=30)


class Door(NamedTuple):
    """One entry, and the actors that it made."""

    entry: Entry[str]
    actors: dict[str, Actor]


def door(issuer: str) -> Door:
    host = Names(issuer)
    entry: Entry[str] = gives(Entry, host, host, early)
    actors: dict[str, Actor] = {}
    for name in PEOPLE:
        answer = gives(entry.actor, name)
        assert isinstance(answer, Accepted), answer
        actors[name] = answer.value
    return Door(entry, actors)


def line(number: int) -> Line:
    reach = Reach.ALL if number % 2 else Reach.OWN
    return Line(
        doctype=f"sample.node{number}",
        action="change",
        reach=reach,
        fields=frozenset({f"name{number}"}),
    )


LINES = (line(0), line(1), line(2))


class Stored(NamedTuple):
    """One answer of storage as the test wrote it down."""

    id: UUID
    giver_id: UUID
    service_id: UUID
    #: The subject that is handed over with it.
    subject: UUID
    active: bool = True
    kind: ActorKind = USER
    withdrawn: bool = False
    until: datetime = ENDS[FIRST]


def delegation(one: Stored) -> Delegation:
    return Delegation(
        id=anew(one.id),
        giver_id=anew(one.giver_id),
        service_id=anew(one.service_id),
        tenant_id=TENANT,
        lines=LINES[: 1 + (one.id == SECOND_ID)],
        valid_until=one.until,
        withdrawn=one.withdrawn,
    )


#: Who gave which to whom.
STORED = {
    FIRST: Stored(FIRST, ADA, BOT, ADA, until=ENDS[FIRST]),
    SECOND_ID: Stored(SECOND_ID, EVE, BOB, EVE, until=ENDS[SECOND_ID]),
}


class Host(Delegations):
    """Storage and clock of one gate: they say what they are set to say now."""

    def __init__(self) -> None:
        self.now: datetime = NOW
        #: ``None``: nothing is there under any ID.
        self.answers: dict[UUID, object] | None = {}
        self.fails = ""
        self.asked: list[object] = []

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        self.asked.append(("find", delegation_id))
        if self.fails == "find":
            raise RuntimeError
        if self.answers is None:
            return None
        return self.answers.get(delegation_id)  # type: ignore[return-value]

    def clock(self) -> datetime:
        self.asked.append("clock")
        if self.fails == "clock":
            raise RuntimeError
        return self.now.replace(tzinfo=None) if self.fails == "naive" else self.now


class Call(NamedTuple):
    """``own`` without a delegation ID, else ``delegated``."""

    door: int
    name: str
    delegation: UUID | None = None


class Said(NamedTuple):
    """What the host of a gate says at one call."""

    now: datetime = NOW
    #: ``None``: storage holds nothing.
    stored: dict[UUID, Stored] | None = None
    fails: str = ""


#: What a call should give, and what the gate asks its host, in order.
type Right = tuple[object, list[object]]


def expected(call: Call, told: Said, *, trusted: bool, flow: UUID) -> Right:
    """The rules of "How a context is made", in the order of the paper."""
    if not trusted:
        rule = "actor: must be made by an entry of this gate"
        return f"DefinitionError: {rule}", []
    if told.fails in ("clock", "naive"):
        said_by_clock = {
            "clock": "EntryError: clock: gave no answer",
            "naive": "DefinitionError: clock: must give a datetime in UTC",
        }
        return said_by_clock[told.fails], ["clock"]
    if told.now >= END:
        return Rejected((NotSignedIn(Reason.EXPIRED),)), ["clock"]
    if call.delegation is None:
        return ("context", flow, None), ["clock"]
    asked: list[object] = ["clock", ("find", call.delegation)]
    return delegated(call, told, flow), asked


def delegated(call: Call, told: Said, flow: UUID) -> object:
    if told.fails == "find":
        return "EntryError: delegations: gave no answer"
    stored = (told.stored or {}).get(call.delegation or NONE)
    if stored is None or contradicts(call, stored):
        return Rejected((NotDelegated(DelegationReason.UNKNOWN),))
    why = refused(call, told.now, stored)
    if why is not None:
        return Rejected((NotDelegated(why),))
    return ("context", flow, stored)


def contradicts(call: Call, one: Stored) -> bool:
    """Another delegation than asked for, or givers and service that can't be."""
    other = one.id != call.delegation or one.subject != one.giver_id
    return other or one.subject == one.service_id


def refused(call: Call, now: datetime, one: Stored) -> DelegationReason | None:
    who, kind = PEOPLE[call.name]
    named = kind is SERVICE and who == one.service_id
    rules = (
        (not named, DelegationReason.OTHER_SERVICE),
        (one.withdrawn, DelegationReason.WITHDRAWN),
        (now >= one.until, DelegationReason.EXPIRED),
        (not one.active or one.kind is not USER, DelegationReason.GIVER),
    )
    return next((reason for wrong, reason in rules if wrong), None)


class Side(NamedTuple):
    """One gate with its host, and which entries it was given."""

    gate: Gate
    host: Host
    entries: tuple[int, ...]


class World:
    """The doors, the answers made before, and every comparison."""

    def __init__(self) -> None:
        self.doors = tuple(door(f"names{n}.example") for n in range(4))
        self.pairs: dict[Stored, tuple[Delegation, Subject]] = {}
        self.wrong: list[object] = []
        self.count = 0

    def pair(self, one: Stored) -> tuple[Delegation, Subject]:
        if one not in self.pairs:
            subject = Subject(id=anew(one.subject), kind=one.kind, active=one.active)
            self.pairs[one] = (delegation(one), subject)
        return self.pairs[one]

    def side(self, entries: tuple[int, ...] = (0, 1, 2)) -> Side:
        host = Host()
        ways = tuple(self.doors[n].entry for n in entries)
        return Side(gives(Gate, ways, host, host.clock), host, entries)

    def answers(self, told: Said) -> dict[UUID, object] | None:
        if told.stored is None:
            return None
        return {asked: self.pair(one) for asked, one in told.stored.items()}

    def compare(
        self, side: Side, call: Call, told: Said, flow: UUID = FLOWS[0]
    ) -> Context | None:
        self.count += 1
        gate, host, entries = side
        right, asked = expected(call, told, trusted=call.door in entries, flow=flow)
        host.now, host.fails = told.now, told.fails
        host.answers = self.answers(told)
        host.asked.clear()
        actor = self.doors[call.door].actors[call.name]
        ask: Callable[..., object]
        arguments: tuple[object, ...]
        if call.delegation is None:
            ask, arguments = gate.own, (actor, flow)
        else:
            ask, arguments = gate.delegated, (actor, flow, anew(call.delegation))
        made: Context | None = None
        seen: object
        if isinstance(right, str):
            seen = said(ask, *arguments)
        else:
            seen = gives(ask, *arguments)
            if isinstance(seen, Accepted):
                made, seen = self.shown(gate, actor, seen.value)
        if isinstance(right, tuple):
            word, flowed, one = right
            stored = None if one is None else self.pair(one)[0]
            right = (word, flowed, stored)
        if (seen, host.asked) != (right, asked):
            self.wrong.append((call, told, seen, host.asked, right, asked))
        return made

    def shown(
        self, gate: Gate, actor: Actor, context: object
    ) -> tuple[Context | None, object]:
        if type(context) is not Context or not gives(gate.made, context):
            return None, repr(context)
        if context.actor is not actor:
            return None, "another actor"
        return context, ("context", context.correlation_id, context.delegation)


def entry_cases(world: World) -> None:
    """One to three entries in every order: each one's actor, and no other."""
    for length in (1, 2, 3):
        for entries in permutations((0, 1, 2), length):
            side = world.side(entries)
            for at, name in product((0, 1, 2, 3), PEOPLE):
                told = Said(stored=STORED)
                for wanted in (None, FIRST):
                    call = Call(at, name, wanted)
                    world.compare(side, call, told)


def wrong_entry_cases(world: World) -> None:
    """What is no entry, first, in the middle and last."""
    good = tuple(world.doors[n].entry for n in (0, 1, 2))
    host = Host()
    other = world.side().gate
    bad: tuple[object, ...] = (
        None,
        object(),
        Entry,
        "entry",
        host,
        other,
        world.doors[0].actors["ada"],
        good,
    )
    for length, one in product((1, 2, 3), bad):
        for at in range(length):
            world.count += 1
            entries: Any = (*good[:at], one, *good[at + 1 : length])
            seen = said(Gate, entries, host, host.clock)
            if seen != f"DefinitionError: {ENTRIES_RULE}":
                world.wrong.append(("entries", at, length, one, seen))
    not_tuples: tuple[Any, ...] = ((), list(good), None, good[0])
    for entries in not_tuples:
        world.count += 1
        seen = said(Gate, entries, host, host.clock)
        if seen != f"DefinitionError: {ENTRIES_RULE}":
            world.wrong.append(("entries", entries, seen))


#: The IDs that storage may mix up: each of these, in every place.
IDS = tuple(
    product((FIRST, SECOND_ID), (ADA, BOT, EVE), (BOT, BOB, ADA), (ADA, BOT, EVE))
)
STATES = tuple(product((True, False), (USER, SERVICE)))


def answer_cases(world: World) -> None:
    """Every answer that contradicts itself, with every later fault behind it."""
    side = world.side()
    for (ident, giver, service, subject), withdrawn, until, (active, kind) in product(
        IDS, (False, True), (ENDS[FIRST], NOW), STATES
    ):
        one = Stored(ident, giver, service, subject, active, kind, withdrawn, until)
        for wanted, name in product((FIRST, SECOND_ID), PEOPLE):
            told = Said(stored={wanted: one})
            world.compare(side, Call(0, name, wanted), told)


def time_cases(world: World) -> None:
    """Each end a tick before, at it and after it, with everything behind it."""
    side = world.side()
    ends = (NOW - TICK, NOW, NOW + TICK)
    moments = (NOW, END - TICK, END, END + TICK)
    for now, until, withdrawn, (active, kind), name in product(
        moments, (*ends, END, ENDS[SECOND_ID]), (False, True), STATES, PEOPLE
    ):
        one = Stored(FIRST, ADA, BOT, ADA, active, kind, withdrawn, until)
        told = Said(now, {FIRST: one})
        world.compare(side, Call(0, name, FIRST), told)
        world.compare(side, Call(0, name), told)
    for name, now in product(PEOPLE, moments):
        for stored in (None, {}):
            world.compare(side, Call(0, name, FIRST), Said(now, stored))


def no_pair_cases(world: World) -> None:
    """What storage may not answer with."""
    gate, host, _ = world.side()
    one, giver = world.pair(STORED[FIRST])
    wrong: tuple[object, ...] = (
        [one, giver],
        (one,),
        (one, giver, giver),
        (giver, one),
        (None, giver),
        (one, None),
        one,
        "pair",
    )
    for answer in wrong:
        world.count += 1
        host.answers = {FIRST: answer}
        actor = world.doors[0].actors["bot"]
        seen = said(gate.delegated, actor, FLOWS[0], FIRST)
        if seen != f"DefinitionError: {PAIR_RULE}":
            world.wrong.append(("answer", answer, seen))


def order_cases(world: World) -> None:
    """Actor, correlation ID, delegation ID, clock: the first fault is the one."""
    gate, host, _ = world.side()
    for at, flow, wanted, fails, delegated in product(
        (0, 3), (FLOWS[0], None), (FIRST, None), ("", "clock", "naive"), (False, True)
    ):
        actor = world.doors[at].actors["bot"]
        rule = ""
        if at == 3:
            rule = "DefinitionError: actor: must be made by an entry of this gate"
        elif flow is None:
            rule = "DefinitionError: correlation_id: must be a UUID"
        elif delegated and wanted is None:
            rule = "DefinitionError: delegation_id: must be a UUID"
        elif fails == "clock":
            rule = "EntryError: clock: gave no answer"
        elif fails == "naive":
            rule = "DefinitionError: clock: must give a datetime in UTC"
        if not rule:
            continue
        world.count += 1
        host.fails, host.now, host.answers = fails, NOW, None
        host.asked.clear()
        wrong_flow: Any = flow
        wrong_id: Any = wanted
        if delegated:
            seen = said(gate.delegated, actor, wrong_flow, wrong_id)
        else:
            seen = said(gate.own, actor, wrong_flow)
        asked = ["clock"] if "clock" in rule else []
        if (seen, host.asked) != (rule, asked):
            world.wrong.append(("order", at, flow, wanted, fails, seen, host.asked))


class OwnLine(Line):
    """A class on a line is no line."""

    __slots__ = ()


def line_cases(world: World) -> None:
    """Lines of one to three, the one that is none first, in the middle and last."""
    parts: dict[str, Any] = {
        "id": FIRST,
        "giver_id": ADA,
        "service_id": BOT,
        "tenant_id": TENANT,
        "valid_until": ENDS[FIRST],
        "withdrawn": False,
    }
    built = OwnLine(
        doctype="sample.node", action="change", reach=Reach.OWN, fields=frozenset()
    )
    bad: tuple[object, ...] = (None, "line", Reach.OWN, {}, (LINES[0],), built)
    for length, one in product((1, 2, 3), bad):
        for at in range(length):
            world.count += 1
            lines: Any = (*LINES[:at], one, *LINES[at + 1 : length])
            seen = said(Delegation, **parts, lines=lines)
            if seen != f"DefinitionError: {LINES_RULE}":
                world.wrong.append(("lines", at, length, one, seen))
    for none in ((), list(LINES), None, LINES[0]):
        world.count += 1
        lines = none
        seen = said(Delegation, **parts, lines=lines)
        if seen != f"DefinitionError: {LINES_RULE}":
            world.wrong.append(("lines", none, seen))
    good = ("name", "size")
    names: tuple[object, ...] = ("", "_a", "a.b", "a b", "1a", "*", "né", 1, None)
    for count, name in product((0, 1, 2), names):
        world.count += 1
        fields: Any = frozenset({*good[:count], name})
        seen = said(
            Line, doctype="sample.node", action="see", reach=Reach.ALL, fields=fields
        )
        if seen != "DefinitionError: line.fields: must be a frozenset of names":
            world.wrong.append(("fields", count, name, seen))


def states() -> Iterable[Said]:
    """What may hold at one of two calls; the givers are those of both."""
    for (active, kind), withdrawn in product(
        ((True, USER), (False, USER), (True, SERVICE)), (False, True)
    ):
        stored = {
            key: one._replace(active=active, kind=kind, withdrawn=withdrawn)
            for key, one in STORED.items()
        }
        yield Said(stored=stored)
    for now in (ENDS[FIRST] - TICK, ENDS[FIRST], END - TICK, END):
        yield Said(now, STORED)
    yield Said()
    yield Said(stored=STORED, fails="find")
    yield Said(stored=STORED, fails="clock")


CALLS = (
    Call(0, "ada"),
    Call(1, "bot"),
    Call(0, "bot", FIRST),
    Call(0, "bot", SECOND_ID),
    Call(2, "bob", SECOND_ID),
    Call(0, "bot", NONE),
)


def two_call_cases(world: World) -> None:
    """One gate, two calls: every state and call before every state and call."""
    side = world.side()
    every = tuple(product(tuple(states()), CALLS))
    for (told, call), (then, other) in product(every, repeat=2):
        world.compare(side, call, told)
        world.compare(side, other, then, FLOWS[1])


def two_gate_cases(world: World) -> None:
    """Two gates of the same entries, each with its own storage and clock."""
    one, other = world.side(), world.side()
    call = Call(0, "bot", FIRST)
    for told, then in product(tuple(states()), repeat=2):
        first = world.compare(one, call, told)
        second = world.compare(other, call, then, FLOWS[1])
        again = world.compare(one, call, told)
        for context, stranger in ((first, other), (second, one), (again, other)):
            if context is not None:
                assert gives(stranger.gate.made, context) is False


def test_every_context_of_the_small_world() -> None:
    world = World()
    entry_cases(world)
    wrong_entry_cases(world)
    answer_cases(world)
    time_cases(world)
    no_pair_cases(world)
    order_cases(world)
    line_cases(world)
    two_call_cases(world)
    two_gate_cases(world)
    assert world.wrong[:3] == []
    assert world.count == 19375
