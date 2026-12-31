"""The small world of K11b: every context in it, worked out again from the paper.

``docs/K11b-context.md``, "The small world". The reckoning here reads only what the
test wrote down about each delegation, giver and clock, never the program's parts.
An expected answer is plain things only; the program's answer is taken apart.
"""

from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from functools import cache, partial
from itertools import permutations, product
from operator import getitem
from typing import Any, NamedTuple, override
from uuid import UUID

from fixed import gives, read, said, told_apart
from lets_in_access import whole_claims, whole_identity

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
#: When the evidence of most actors ends.
END = NOW + timedelta(hours=1)
USER, SERVICE = ActorKind.USER, ActorKind.SERVICE
ADA, BOT, BOB, EVE = UUID(int=1), UUID(int=2), UUID(int=3), UUID(int=4)
#: ``#2`` is a second session of the same person.
PEOPLE = {
    "ada": (ADA, USER),
    "ada#2": (ADA, USER),
    "bot": (BOT, SERVICE),
    "bot#2": (BOT, SERVICE),
    "bob": (BOB, SERVICE),
}
END_OF = {
    "ada": END,
    "ada#2": END + timedelta(minutes=20),
    "bot": END,
    "bot#2": END - timedelta(minutes=20),
    "bob": END + timedelta(minutes=40),
}
TENANT, OTHER_TENANT = UUID(int=9), UUID(int=10)
#: The three delegations that are stored, and an ID of none.
FIRST, SECOND_ID, THIRD, NONE = (UUID(int=number) for number in (21, 22, 24, 23))
#: The first ends before all evidence does, the second after it.
ENDS = {
    FIRST: NOW + timedelta(minutes=30),
    SECOND_ID: NOW + timedelta(hours=2),
    THIRD: NOW + timedelta(minutes=50),
}
LINE_COUNTS = {FIRST: 1, SECOND_ID: 2, THIRD: 4}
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
                **whole_claims(),
                "issuer": self.name,
                "outside_id": evidence.partition("#")[0],
                "kind": PEOPLE[evidence][1],
                "evidence_id": f"session of {evidence}",
                "valid_from": NOW - timedelta(hours=1),
                "valid_until": END_OF[evidence],
            },
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        # A second session is of the same identity.
        one, kind = PEOPLE[outside_id]
        identity = Identity(
            **whole_identity(
                id=UUID(int=100 + one.int),
                issuer=issuer,
                outside_id=outside_id,
                subject_id=one,
                withdrawn=False,
            )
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
    return gives(
        Line,
        doctype=f"sample.node{number}",
        action="change",
        reach=reach,
        fields=frozenset({f"name{number}"}),
    )


@cache
def lines_stored() -> tuple[Line, ...]:
    """Make the four lines once, inside the test that asks."""
    return (line(0), line(1), line(2), line(3))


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
    tenant: UUID = TENANT


def delegation(one: Stored) -> Delegation:
    return gives(
        Delegation,
        id=anew(one.id),
        giver_id=anew(one.giver_id),
        service_id=anew(one.service_id),
        tenant_id=anew(one.tenant),
        lines=gives(
            getitem, lines_stored(), slice(None, LINE_COUNTS.get(one.id, 1), None)
        ),
        valid_until=one.until,
        withdrawn=one.withdrawn,
    )


#: Who gave which to whom.
STORED = {
    FIRST: Stored(FIRST, ADA, BOT, ADA, until=ENDS[FIRST]),
    SECOND_ID: Stored(SECOND_ID, EVE, BOB, EVE, until=ENDS[SECOND_ID]),
    # The same service acts in another tenant, for another giver.
    THIRD: Stored(THIRD, EVE, BOT, EVE, until=ENDS[THIRD], tenant=OTHER_TENANT),
}


def typed(value: object) -> tuple[type, object]:
    return (type(value), value)


def moment(value: datetime) -> tuple[type, datetime, bool]:
    return (type(value), value, value.tzinfo is UTC)


def refusal(of: str, reason: str) -> tuple[str, str, str]:
    return ("Rejected", of, reason)


def grant_of(one: Stored) -> tuple[object, ...]:
    """What the test stored, in plain things."""
    lines = tuple(
        (
            typed(f"sample.node{number}"),
            typed("change"),
            "ALL" if number % 2 else "OWN",
            typed(frozenset({f"name{number}"})),
        )
        for number in range(LINE_COUNTS.get(one.id, 1))
    )
    return (
        typed(one.id),
        typed(one.giver_id),
        typed(one.service_id),
        typed(one.tenant),
        lines,
        moment(one.until),
        typed(one.withdrawn),
    )


def grant_apart(grant: object) -> object:
    """A delegation of the program in plain things: everything of it."""
    if grant is None:
        return None
    if type(grant) is not Delegation or type(grant.lines) is not tuple:
        return gives(repr, grant)
    lines: list[object] = []
    for one in grant.lines:
        if type(one) is not Line or type(one.reach) is not Reach:
            return gives(repr, grant)
        lines.append(
            (
                typed(one.doctype),
                typed(one.action),
                one.reach.name,
                typed(read(one, "fields")),
            )
        )
    return (
        typed(grant.id),
        typed(grant.giver_id),
        typed(grant.service_id),
        typed(grant.tenant_id),
        tuple(lines),
        moment(grant.valid_until),
        typed(grant.withdrawn),
    )


def refused_apart(answer: object) -> object:
    """A refusal of the program in plain things, each class exactly."""
    if type(answer) is Rejected:
        errors: object = answer.errors
        if type(errors) is tuple and len(errors) == 1:
            one: object = errors[0]
            if type(one) is NotSignedIn and type(one.reason) is Reason:
                return refusal("NotSignedIn", one.reason.name)
            if type(one) is NotDelegated and type(one.reason) is DelegationReason:
                return refusal("NotDelegated", one.reason.name)
    return gives(repr, answer)


class Host(Delegations):
    """Storage and clock of one gate: they say what they are set to say now."""

    def __init__(self) -> None:
        self.now: datetime = NOW
        #: ``None``: nothing is there under any ID.
        self.answers: dict[UUID, object] | None = {}
        self.fails = ""
        self.asked: list[object] = []
        #: What happens while the host is asked at ``point``, before it answers.
        self.meanwhile: Callable[[], None] | None = None
        self.point = ""

    def interrupt(self, point: str) -> None:
        if self.meanwhile is None or point != self.point:
            return
        meanwhile, self.meanwhile = self.meanwhile, None
        saved = (self.now, self.answers, self.fails, self.asked)
        self.asked = []
        meanwhile()
        self.now, self.answers, self.fails, self.asked = saved

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        self.asked.append(("find", delegation_id))
        self.interrupt("find")
        if self.fails == "find":
            raise RuntimeError
        if self.answers is None:
            return None
        return self.answers.get(delegation_id)  # type: ignore[return-value]

    def clock(self) -> datetime:
        self.asked.append("clock")
        self.interrupt("clock")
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


def expected(call: Call, told: Said, *, trusted: bool) -> Right:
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
    if told.now >= END_OF[call.name]:
        return refusal("NotSignedIn", "EXPIRED"), ["clock"]
    if call.delegation is None:
        return ("Context", None), ["clock"]
    asked: list[object] = ["clock", ("find", call.delegation)]
    return delegated(call, told), asked


def delegated(call: Call, told: Said) -> object:
    if told.fails == "find":
        return "EntryError: delegations: gave no answer"
    stored = (told.stored or {}).get(call.delegation or NONE)
    if stored is None or contradicts(call, stored):
        return refusal("NotDelegated", "UNKNOWN")
    why = refused(call, told.now, stored)
    if why is not None:
        return refusal("NotDelegated", why)
    return ("Context", stored)


def contradicts(call: Call, one: Stored) -> bool:
    """Another delegation than asked for, or givers and service that can't be."""
    other = one.id != call.delegation or one.subject != one.giver_id
    return other or one.subject == one.service_id


def refused(call: Call, now: datetime, one: Stored) -> str | None:
    who, kind = PEOPLE[call.name]
    named = kind is SERVICE and who == one.service_id
    rules = (
        (not named, "OTHER_SERVICE"),
        (one.withdrawn, "WITHDRAWN"),
        (now >= one.until, "EXPIRED"),
        (not one.active or one.kind is not USER, "GIVER"),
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
        # Gates take the first four; the fifth is nobody's.
        self.doors = tuple(door(f"names{n}.example") for n in range(5))
        self.pairs: dict[Stored, tuple[Delegation, Subject]] = {}
        self.wrong: list[object] = []
        self.count = 0

    def pair(self, one: Stored) -> tuple[Delegation, Subject]:
        if one not in self.pairs:
            subject = gives(
                Subject, id=anew(one.subject), kind=one.kind, active=one.active
            )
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
        right, asked = expected(call, told, trusted=call.door in entries)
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
            if type(seen) is Accepted:
                grant = right[1] if right[0] == "Context" else None
                stored = None if grant is None else self.pair(grant)[0]
                made, seen = self.shown(gate, actor, flow, stored, seen.value)
            else:
                seen = refused_apart(seen)
        if isinstance(right, tuple) and right[0] == "Context":
            one = right[1]
            right = ("Context", None if one is None else grant_of(one))
        if (seen, host.asked) != (right, asked):
            self.wrong.append((call, told, seen, host.asked, right, asked))
        return made

    def shown(
        self,
        gate: Gate,
        actor: Actor,
        flow: UUID,
        stored: Delegation | None,
        context: object,
    ) -> tuple[Context | None, object]:
        if type(context) is not Context or type(context.origin) is not object:
            return None, gives(repr, context)
        if gives(gate.made, context) is not True:
            return None, "not made by its gate"
        if context.actor is not actor or context.correlation_id is not flow:
            return None, "another actor or correlation"
        if stored is not None and context.delegation is not stored:
            return None, "not the delegation that storage gave"
        return context, ("Context", grant_apart(context.delegation))


def entry_cases(world: World) -> None:
    """One to three entries in every order, and four: each one's actor, no other."""
    several = [
        entries for length in (1, 2, 3) for entries in permutations((0, 1, 2), length)
    ]
    for entries in (*several, (0, 1, 2, 3), (3, 2, 1, 0)):
        side = world.side(entries)
        for at, name in product((0, 1, 2, 3, 4), ("ada", "bot", "bob")):
            told = Said(stored=STORED)
            for wanted in (None, FIRST):
                world.compare(side, Call(at, name, wanted), told)


def wrong_entry_cases(world: World) -> None:
    """What is no entry, first, in the middle and last."""
    good = tuple(world.doors[n].entry for n in (0, 1, 2, 3))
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
    for length, one in product((1, 2, 3, 4), bad):
        # Of four, the bad one is last.
        for at in range(length) if length < 4 else (3,):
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
        for wanted, name in product((FIRST, SECOND_ID), ("ada", "bot", "bob")):
            told = Said(stored={wanted: one})
            world.compare(side, Call(0, name, wanted), told)


def time_cases(world: World) -> None:
    """Each end a tick before, at it and after it, with everything behind it."""
    side = world.side()
    ends = (NOW - TICK, NOW, NOW + TICK)
    for place, until, withdrawn, (active, kind), name in product(
        range(4), (*ends, END, ENDS[SECOND_ID]), (False, True), STATES, PEOPLE
    ):
        end = END_OF[name]
        now = (NOW, end - TICK, end, end + TICK)[place]
        one = Stored(FIRST, ADA, BOT, ADA, active, kind, withdrawn, until)
        told = Said(now, {FIRST: one})
        world.compare(side, Call(0, name, FIRST), told)
        world.compare(side, Call(0, name), told)
    for name, now in product(PEOPLE, (NOW, END - TICK, END, END + TICK)):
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
        (0, 4), (FLOWS[0], None), (FIRST, None), ("", "clock", "naive"), (False, True)
    ):
        actor = world.doors[at].actors["bot"]
        rule = ""
        if at == 4:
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
    built = gives(
        OwnLine,
        doctype="sample.node",
        action="change",
        reach=Reach.OWN,
        fields=frozenset(),
    )
    bad: tuple[object, ...] = (
        None,
        "line",
        Reach.OWN,
        {},
        (gives(getitem, lines_stored(), 0),),
        built,
    )
    for length, one in product((1, 2, 3, 4), bad):
        # Of four, the bad one is last.
        for at in range(length) if length < 4 else (3,):
            world.count += 1
            lines: Any = (
                *gives(getitem, lines_stored(), slice(None, at, None)),
                one,
                *gives(getitem, lines_stored(), slice(at + 1, length, None)),
            )
            seen = said(Delegation, **parts, lines=lines)
            if seen != f"DefinitionError: {LINES_RULE}":
                world.wrong.append(("lines", at, length, one, seen))
    for none in ((), list(lines_stored()), None, gives(getitem, lines_stored(), 0)):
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


def moments() -> Iterable[Said]:
    """A tick before and at each end, with everything stored."""
    yield Said(stored=STORED)
    for end in (ENDS[FIRST], END_OF["bot#2"], END):
        yield Said(end - TICK, STORED)
        yield Said(end, STORED)


def states() -> Iterable[Said]:
    """What may hold at one of two calls; the givers are those of all three."""
    for (active, kind), withdrawn in product(
        ((True, USER), (False, USER), (True, SERVICE)), (False, True)
    ):
        stored = {
            key: one._replace(active=active, kind=kind, withdrawn=withdrawn)
            for key, one in STORED.items()
        }
        yield Said(stored=stored)
    yield from tuple(moments())[1:]
    yield Said()
    yield Said(stored=STORED, fails="find")
    yield Said(stored=STORED, fails="clock")


#: Calls with a right answer while everything is in order: of different people,
#: sessions and tenants.
RIGHT = (
    Call(0, "ada"),
    Call(1, "ada#2"),
    Call(0, "bot"),
    Call(0, "bot#2"),
    Call(0, "bot", FIRST),
    Call(0, "bot#2", FIRST),
    Call(0, "bot", THIRD),
    Call(2, "bob", SECOND_ID),
)
CALLS = (*RIGHT, Call(0, "bot", SECOND_ID), Call(0, "bot", NONE))
#: Those that go through every pair of states.
FEW = (
    Call(0, "ada"),
    Call(0, "bot", FIRST),
    Call(0, "bot", THIRD),
    Call(2, "bob", SECOND_ID),
)


def two_call_cases(world: World) -> None:
    """One gate, two calls.

    The cut: four calls through every pair of states, and every call through
    every pair of moments.
    """
    side = world.side()
    for some_states, some_calls in ((states, FEW), (moments, CALLS)):
        every = tuple(product(tuple(some_states()), some_calls))
        for (told, call), (then, other) in product(every, repeat=2):
            world.compare(side, call, told)
            world.compare(side, other, then, FLOWS[1])


#: When each of ``RIGHT`` is made: moments far apart, each right for its call.
AT = dict(
    zip(
        RIGHT,
        (NOW + timedelta(minutes=minutes) for minutes in (0, 70, 1, 2, 3, 4, 40, 90)),
        strict=True,
    )
)


def overlap_cases(world: World) -> None:
    """A second call, of somebody else, while the host answers the first."""
    for (outer, inner), point, same in product(
        permutations(RIGHT, 2), ("clock", "find"), (True, False)
    ):
        if point == "find" and outer.delegation is None:
            continue
        one = world.side()
        other = one if same else world.side()

        def meanwhile(side: Side = other, call: Call = inner) -> None:
            world.compare(side, call, Said(AT[call], STORED), FLOWS[1])

        one.host.meanwhile, one.host.point = meanwhile, point
        context = world.compare(one, outer, Said(AT[outer], STORED))
        assert one.host.meanwhile is None
        if not same and context is not None:
            got = gives(other.gate.made, context)
            assert got is False


#: Two IDs can differ only at their end, or only at their start.
HIGH = 2**120


def twins(one: UUID) -> tuple[UUID, UUID]:
    return (UUID(int=one.int + 64), UUID(int=one.int + HIGH))


def twin_cases(world: World) -> None:
    """Each ID of a right answer replaced by one that differs at one end."""
    side = world.side()
    right = STORED[FIRST]
    call = Call(0, "bot", FIRST)
    for part, value in (
        ("id", right.id),
        ("giver_id", right.giver_id),
        ("service_id", right.service_id),
        ("subject", right.subject),
    ):
        for twin in twins(value):
            one = right._replace(**{part: twin})
            world.compare(side, call, Said(stored={FIRST: one}))
    for twin in twins(FIRST):
        # Asked for one that only looks like the stored one.
        world.compare(side, Call(0, "bot", twin), Said(stored=STORED))


def kept(make: Callable[..., object], *parts: dict[str, object]) -> None:
    """Equal when every part is; each later one differs from the first in one."""
    base = parts[0]
    changed = [base, *({**base, **other} for other in parts[1:])]
    told_apart(*((gives(make, **one), gives(make, **one)) for one in changed))


def line_values() -> dict[str, object]:
    return {
        "doctype": "crm.node",
        "action": "change",
        "reach": Reach.OWN,
        "fields": frozenset({"name"}),
    }


def delegation_values() -> dict[str, object]:
    return {
        "id": FIRST,
        "giver_id": ADA,
        "service_id": BOT,
        "tenant_id": TENANT,
        "lines": gives(getitem, lines_stored(), slice(None, 2, None)),
        "valid_until": END,
        "withdrawn": False,
    }


def equality(world: World) -> None:
    """Every class of the row, two that differ in exactly one part."""
    # Names and keys that begin or end alike.
    doctypes = ("crmplus.node", "xcrm.node", "crm.nodes", "crm.xnode", "cr.node")
    fields = ({"names"}, {"xname"}, {"nam"}, {"name", "size"}, set[str]())
    kept(
        Line,
        line_values(),
        *({"doctype": doctype} for doctype in doctypes),
        *({"action": action} for action in ("changed", "xchange", "chang")),
        *({"fields": frozenset(one)} for one in fields),
        {"reach": Reach.ALL},
    )
    stored = delegation_values()
    ids: list[dict[str, object]] = []
    for part in ("id", "giver_id", "service_id", "tenant_id"):
        value: Any = stored[part]
        ids += [{part: twin} for twin in twins(value)]
    some = (
        gives(getitem, lines_stored(), slice(None, 1, None)),
        gives(getitem, lines_stored(), slice(None, 3, None)),
        gives(getitem, lines_stored(), slice(1, None, -1)),
        (gives(getitem, lines_stored(), 0), gives(getitem, lines_stored(), 2)),
    )
    kept(
        Delegation,
        stored,
        *ids,
        *({"lines": lines} for lines in some),
        {"valid_until": END + TICK},
        {"withdrawn": True},
    )
    told_apart(
        *(
            (gives(NotDelegated, one), gives(NotDelegated, one))
            for one in DelegationReason
        )
    )
    # A context and a gate are equal only to themselves.
    side, again = world.side(), world.side()
    actor = world.doors[0].actors["ada"]
    contexts = [gives(side.gate.own, actor, FLOWS[0]) for _ in range(2)]
    one, twin = (answer.value for answer in contexts if type(answer) is Accepted)
    told_apart((one, one), (twin, twin))
    told_apart((side.gate, side.gate), (again.gate, again.gate))


def refusals(world: World) -> None:
    """A refused call: twice, then after a good one, twice again."""
    good = Said(stored=STORED)
    for call in (Call(0, "bot", FIRST), Call(0, "ada")):
        for told in states():
            side = world.side()
            right = expected(call, told, trusted=True)[0]
            if right == expected(call, good, trusted=True)[0]:
                continue
            for then in (told, told, good, told, told):
                world.compare(side, call, then)
    side = world.side()
    gate = side.gate
    actor, foreign = world.doors[0].actors["bot"], world.doors[4].actors["bot"]
    context = gives(gate.own, actor, FLOWS[0])
    assert isinstance(context, Accepted)
    host = Host()
    entries = (world.doors[0].entry,)
    nothing: Any = None
    lines, stored = line_values(), delegation_values()
    refused: list[tuple[Callable[[], object], str]] = [
        (
            partial(gate.own, foreign, FLOWS[0]),
            "actor: must be made by an entry of this gate",
        ),
        (
            partial(gate.delegated, foreign, FLOWS[0], FIRST),
            "actor: must be made by an entry of this gate",
        ),
        (partial(gate.own, actor, nothing), "correlation_id: must be a UUID"),
        (
            partial(gate.delegated, actor, nothing, FIRST),
            "correlation_id: must be a UUID",
        ),
        (
            partial(gate.delegated, actor, FLOWS[0], nothing),
            "delegation_id: must be a UUID",
        ),
        (partial(Gate, nothing, host, host.clock), ENTRIES_RULE),
        (
            partial(Gate, entries, nothing, host.clock),
            "delegations: must be a Delegations",
        ),
        (partial(Gate, entries, host, nothing), "clock: must be a function"),
        (partial(Context, nothing), "context: must be made by a Gate"),
    ]
    refused += [
        (partial(Line, **{**lines, part: nothing}), f"line.{part}: {rule}")
        for part, rule in (
            ("doctype", "must be the key of a DocType"),
            ("action", "must be a name"),
            ("reach", "must be a Reach"),
            ("fields", "must be a frozenset of names"),
        )
    ]
    refused += [
        (partial(Delegation, **{**stored, part: nothing}), f"delegation.{part}: {rule}")
        for part, rule in (
            ("id", "must be a UUID"),
            ("giver_id", "must be a UUID"),
            ("service_id", "must be a UUID"),
            ("tenant_id", "must be a UUID"),
            ("lines", "must be a tuple of Line, not empty"),
            ("valid_until", "must be a datetime in UTC"),
            ("withdrawn", "must be a bool"),
        )
    ]
    for ask, rule in refused:
        world.count += 1
        right = f"DefinitionError: {rule}"
        seen = [said(ask), said(ask)]
        gives(gate.own, actor, FLOWS[0])
        gives(Gate, entries, host, host.clock)
        gives(Line, **lines)
        gives(Delegation, **stored)
        seen += [said(ask), said(ask)]
        if seen != [right] * 4:
            world.wrong.append((ask, seen))
    # ``made`` says no, says no again, and says no after it said yes.
    other = world.side().gate
    one = context.value
    answers = [gives(gate_.made, one) for gate_ in (other, other, gate, other)]
    if answers != [False, False, True, False]:
        world.wrong.append(("made", answers))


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
                got = gives(stranger.gate.made, context)
                assert got is False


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
    overlap_cases(world)
    two_gate_cases(world)
    twin_cases(world)
    equality(world)
    refusals(world)
    assert world.wrong[:3] == []
    assert world.count == 25636
