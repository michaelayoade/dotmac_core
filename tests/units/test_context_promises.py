"""K11b: each access promise, with the things that decide it crossed in pairs."""

from datetime import datetime, timedelta
from itertools import product
from typing import Any, Final, override
from uuid import UUID

from fixed import gives, namesake, read, said
from lets_in_access import ADA, BOB, NOW, ROBOT, entry, signed_in
from promise_parts import EPOCH, FIRST, LAST, TICK, not_utc
from test_context_texts import line_parts, outcome, stored_parts

from dotmac_core.actor import Actor, ActorKind, Entry, Subject
from dotmac_core.context import Delegation, Delegations, Gate, Line, Reach

FLOW: Final = UUID(int=400)
GRANT: Final = UUID(int=300)
#: The evidence of every actor here starts at ``NOW`` and ends an hour later.
ENDS: Final = NOW + timedelta(hours=1)
ENTRIES: Final = "DefinitionError: entries: must be a tuple of Entry, not empty"
NOT_OURS: Final = "DefinitionError: actor: must be made by an entry of this gate"
UTC_CLOCK: Final = "DefinitionError: clock: must give a datetime in UTC"


class World(Delegations):
    """Storage and clock that say what the test has set."""

    def __init__(self) -> None:
        self.answer: object = None
        self.now: object = NOW

    @override
    def find(self, delegation_id: UUID) -> Any:
        return self.answer

    def clock(self) -> datetime:
        return self.now  # type: ignore[return-value]


def lines_of(reaches: tuple[Reach, ...], fields: frozenset[str]) -> tuple[Line, ...]:
    return tuple(gives(Line, **line_parts(reach=one, fields=fields)) for one in reaches)


def shapes() -> list[tuple[Line, ...]]:
    """Give lines of each reach and mix, one and many, with fields and without."""
    own, every = Reach.OWN, Reach.ALL
    reaches = ((own,), (every,), (own, every), (every,) * 3, (own,) * 6, (every,) * 6)
    fields = (frozenset[str](), frozenset({"title"}))
    return [lines_of(one, two) for one, two in product(reaches, fields)]


def subject(*, active: bool = True, kind: ActorKind = ActorKind.USER) -> Subject:
    return gives(Subject, id=BOB, kind=kind, active=active)


def test_each_state_end_reach_giver_and_actor_together() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    ada = gives(signed_in, desk, "ada")
    now_of = {"before": ENDS - TICK, "at": ENDS, "after": ENDS + TICK}
    moments = (NOW + timedelta(seconds=1, microseconds=7), now_of["before"])
    ends = (-timedelta(days=1), -TICK, timedelta(0), TICK, timedelta(days=1))
    services = (ROBOT, ADA, UUID(int=14))
    count = 0
    for lines, service, withdrawn, by, active, kind, tenant in product(
        shapes(),
        services,
        (False, True),
        ends,
        (False, True),
        ActorKind,
        (101, 102),
    ):
        giver = subject(active=active, kind=kind)
        for now, actor in product(moments, (robot, ada)):
            world.now = now
            stored = gives(
                Delegation,
                **stored_parts(
                    id=GRANT,
                    lines=lines,
                    service_id=service,
                    withdrawn=withdrawn,
                    valid_until=now + by,
                    tenant_id=UUID(int=tenant),
                ),
            )
            world.answer = stored, giver
            if actor is not robot or service != ROBOT:
                expected = "OTHER_SERVICE"
            elif withdrawn:
                expected = "WITHDRAWN"
            elif by <= timedelta(0):
                expected = "EXPIRED"
            elif not (active and kind is ActorKind.USER):
                expected = "GIVER"
            else:
                expected = "context"
            answer = gives(gate.delegated, actor, FLOW, GRANT)
            got, value = outcome(answer)
            if expected == "context":
                assert got == "context", (service, withdrawn, by, active, kind)
                held = read(value, "delegation")
                assert held is stored
            else:
                same = (got, value) == ("refused", expected)
                assert same, (expected, withdrawn, by, active, kind, len(lines))
            count += 1
    assert count == 12 * 3 * 2 * 5 * 2 * 2 * 2 * 4


def test_the_end_of_the_evidence_comes_first() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    ada = gives(signed_in, desk, "ada")
    half = timedelta(milliseconds=500)
    for lines, by, withdrawn in product(
        shapes(), (-TICK, timedelta(0), TICK, half), (False, True)
    ):
        world.now = ENDS + by
        ends = ENDS + by + timedelta(days=1)
        stored = gives(
            Delegation,
            **stored_parts(
                id=GRANT, lines=lines, valid_until=ends, withdrawn=withdrawn
            ),
        )
        world.answer = stored, subject()
        for actor in (ada, robot):
            got = outcome(gives(gate.own, actor, FLOW))
            if by < timedelta(0):
                assert got[0] == "context", by
            else:
                assert got == ("refused", "EXPIRED"), by
        got = outcome(gives(gate.delegated, robot, FLOW, GRANT))
        if by >= timedelta(0):
            assert got == ("refused", "EXPIRED"), by
        elif withdrawn:
            assert got == ("refused", "WITHDRAWN"), by
        else:
            assert got[0] == "context", by


def test_an_end_long_past_or_far_ahead_whatever_the_reach() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    for lines, end in product(shapes(), (FIRST, EPOCH, LAST)):
        stored = gives(
            Delegation, **stored_parts(id=GRANT, lines=lines, valid_until=end)
        )
        world.answer = stored, subject()
        got = outcome(gives(gate.delegated, robot, FLOW, GRANT))
        if end is LAST:
            assert got[0] == "context", end
        else:
            assert got == ("refused", "EXPIRED"), end


def test_an_end_or_a_clock_that_is_not_a_datetime_in_utc() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    words = "DefinitionError: delegation.valid_until: must be a datetime in UTC"
    stored = gives(Delegation, **stored_parts(id=GRANT))
    world.answer = stored, subject()
    for name, moment in not_utc(NOW + timedelta(seconds=1)).items():
        for reach, withdrawn in product(Reach, (False, True)):
            lines = lines_of((reach,), frozenset())
            parts = stored_parts(lines=lines, withdrawn=withdrawn, valid_until=moment)
            got = said(Delegation, **parts)
            assert got == words, name
        world.now = moment
        got = said(gate.own, robot, FLOW)
        assert got == UTC_CLOCK, name
        got = said(gate.delegated, robot, FLOW, GRANT)
        assert got == UTC_CLOCK, name


def test_however_many_entries_each_is_judged_and_none_else_is_taken() -> None:
    world = World()
    stranger = gives(entry)
    for size in range(1, 10):
        desks: list[object] = [gives(entry) for _ in range(size)]
        for bad, at in product((None, namesake(Entry), world), range(size)):
            wrong = list(desks)
            wrong[at] = bad
            got = said(Gate, tuple(wrong), world, world.clock)
            assert got == ENTRIES, (size, at)
        gate = gives(Gate, tuple(desks), world, world.clock)  # type: ignore[arg-type]
        for at, name in product(range(size), ("ada", "robot")):
            actor = gives(signed_in, desks[at], name)  # type: ignore[arg-type]
            got = outcome(gives(gate.own, actor, FLOW))
            assert got[0] == "context", (size, at)
        for name in ("ada", "robot"):
            foreign: Actor = gives(signed_in, stranger, name)
            stored = gives(Delegation, **stored_parts(id=GRANT))
            world.answer = stored, subject()
            got_own = said(gate.own, foreign, FLOW)
            assert got_own == NOT_OURS, (size, name)
            got_other = said(gate.delegated, foreign, FLOW, GRANT)
            assert got_other == NOT_OURS, (size, name)


def test_however_many_lines_and_names_each_is_judged() -> None:
    lines = "DefinitionError: delegation.lines: must be a tuple of Line, not empty"
    fields = "DefinitionError: line.fields: must be a frozenset of names"
    good = gives(Line, **line_parts())
    for size in range(1, 10):
        for bad, at in product((None, namesake(Line), "line"), range(size)):
            wrong: list[object] = [good for _ in range(size)]
            wrong[at] = bad
            got = said(Delegation, **stored_parts(lines=tuple(wrong)))
            assert got == lines, (size, at)
        for bad in ("", "a-b", 1):
            names = [f"name{number}" for number in range(size - 1)]
            parts = line_parts(fields=frozenset([*names, bad]))
            got = said(Line, **parts)
            assert got == fields, (size, bad)


def test_no_part_of_a_line_or_delegation_may_be_left_out() -> None:
    count = 0
    for one, parts in ((Line, line_parts()), (Delegation, stored_parts())):
        got = said(one, **parts)
        assert got == "made"
        for left_out in parts:
            rest = {name: value for name, value in parts.items() if name != left_out}
            got = said(one, **rest)
            refused = got.startswith("TypeError: ") and f"'{left_out}'" in got
            assert refused, (left_out, got)
            count += 1
    assert count == 4 + 7


def test_gates_that_share_their_parts_take_only_their_own_contexts() -> None:
    one, two = World(), World()
    desk, other = gives(entry), gives(entry)
    shared: dict[str, tuple[Any, World, Any]] = {
        "nothing": ((other,), two, two.clock),
        "the entries": ((desk,), two, two.clock),
        "the storage": ((other,), one, two.clock),
        "the clock": ((other,), two, one.clock),
        "all": ((desk,), one, one.clock),
    }
    for name, parts in shared.items():
        first = gives(Gate, (desk,), one, one.clock)
        second = gives(Gate, *parts)
        ada = gives(signed_in, desk, "ada")
        beside = gives(signed_in, parts[0][0], "ada")
        mine = outcome(gives(first.own, ada, FLOW))[1]
        theirs = outcome(gives(second.own, beside, FLOW))[1]
        got = (
            gives(first.made, mine),
            gives(first.made, theirs),
            gives(second.made, mine),
            gives(second.made, theirs),
        )
        a, b, c, d = got
        assert a is True, name
        assert b is False, name
        assert c is False, name
        assert d is True, name


def test_a_correlation_id_of_any_value_changes_no_answer() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    ada = gives(signed_in, desk, "ada")
    tenant = UUID(int=101)
    #: Every ID that stands in the question, and the ends of the range.
    values = [UUID(int=0), UUID(int=2**128 - 1), GRANT, tenant, BOB, ROBOT, ADA]
    values += [gives(read, robot, "identity_id"), FLOW]  # type: ignore[list-item]
    states: dict[str, tuple[dict[str, object], bool]] = {
        "context": ({}, True),
        "WITHDRAWN": ({"withdrawn": True}, True),
        "EXPIRED": ({"valid_until": NOW}, True),
        "OTHER_SERVICE": ({"service_id": ADA}, True),
        "GIVER": ({}, False),
        "UNKNOWN": ({"id": UUID(int=301)}, True),
    }
    for (name, (parts, active)), flow in product(states.items(), values):
        stored = gives(
            Delegation, **stored_parts(**{"id": GRANT, "tenant_id": tenant, **parts})
        )
        world.answer = stored, subject(active=active)
        got, value = outcome(gives(gate.delegated, robot, flow, GRANT))
        if name == "context":
            assert got == "context", flow
            held = read(value, "correlation_id")
            assert held is flow
        else:
            same = (got, value) == ("refused", name)
            assert same, (name, flow)
    for actor, flow in product((ada, robot), values):
        got, value = outcome(gives(gate.own, actor, flow))
        assert got == "context", flow
        held = read(value, "correlation_id")
        assert held is flow


#: One of each of the 128 bits of an ID, so that no part of one can go unread.
BITS: Final = tuple(1 << place for place in range(128))


def flipped(one: UUID, bit: int) -> UUID:
    return UUID(int=one.int ^ bit)


def test_every_part_of_an_id_counts() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    for bit in BITS:
        wrong: tuple[tuple[dict[str, object], UUID, str], ...] = (
            ({"id": flipped(GRANT, bit)}, BOB, "UNKNOWN"),
            ({"giver_id": flipped(BOB, bit)}, BOB, "UNKNOWN"),
            ({}, flipped(BOB, bit), "UNKNOWN"),
            ({"service_id": flipped(ROBOT, bit)}, BOB, "OTHER_SERVICE"),
        )
        for parts, giver, reason in wrong:
            stored = gives(Delegation, **stored_parts(**{"id": GRANT, **parts}))
            world.answer = (
                stored,
                gives(Subject, id=giver, kind=ActorKind.USER, active=True),
            )
            got = outcome(gives(gate.delegated, robot, FLOW, GRANT))
            # A flipped bit may make the giver and the service one.
            assert got in (("refused", reason), ("refused", "UNKNOWN")), (bit, parts)


def test_no_other_id_of_the_question_stands_for_one() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    identity = gives(read, robot, "identity_id")
    tenant, asked_flow = UUID(int=101), UUID(int=302)
    others = [identity, GRANT, tenant, asked_flow, UUID(int=0), UUID(int=2**128 - 1)]

    def refused(flow: UUID, parts: dict[str, object], giver: object) -> object:
        stored = gives(
            Delegation,
            **stored_parts(**{"id": GRANT, "tenant_id": tenant, **parts}),
        )
        world.answer = (
            stored,
            gives(Subject, id=giver, kind=ActorKind.USER, active=True),
        )
        return outcome(gives(gate.delegated, robot, flow, GRANT))[1]

    for other in (*others, BOB, ADA):
        got = refused(asked_flow, {"service_id": other}, BOB)
        assert got == ("UNKNOWN" if other == BOB else "OTHER_SERVICE"), other
    for other in (*others, ADA, ROBOT):
        if other != GRANT:
            # Also where the correlation ID is the ID that storage answers with.
            got = refused(other, {"id": other}, BOB)  # type: ignore[arg-type]
            assert got == "UNKNOWN", other
        got = refused(asked_flow, {}, other)
        assert got == "UNKNOWN", other
        got = refused(asked_flow, {"giver_id": other}, BOB)
        assert got == "UNKNOWN", other


#: More than any number of lines or names that the other tests use.
MANY: Final = (*range(1, 13), 16, 32, 64)


def many_lines(lines: int, names: int, reach: Reach) -> tuple[Line, ...]:
    """Give lines that differ in kind and action, each with its fields."""
    fields = frozenset(f"field_{number}" for number in range(names))
    return tuple(
        gives(
            Line,
            **line_parts(
                doctype=f"sample.kind_{number}",
                action=f"act_{number}",
                reach=reach,
                fields=fields,
            ),
        )
        for number in range(lines)
    )


def test_every_state_counts_however_many_lines_and_names() -> None:
    world = World()
    desk = gives(entry)
    gate = gives(Gate, (desk,), world, world.clock)
    robot = gives(signed_in, desk, "robot")
    states: dict[str, tuple[dict[str, object], bool, ActorKind]] = {
        "WITHDRAWN": ({"withdrawn": True}, True, ActorKind.USER),
        "EXPIRED": ({"valid_until": NOW}, True, ActorKind.USER),
        "OTHER_SERVICE": ({"service_id": ADA}, True, ActorKind.USER),
        "GIVER": ({}, False, ActorKind.USER),
        "context": ({}, True, ActorKind.USER),
    }
    service_giver: tuple[dict[str, object], bool, ActorKind]
    service_giver = ({}, True, ActorKind.SERVICE)
    for lines, names, reach in product(MANY, (0, 1, 2, 3, 7, 13, 64), Reach):
        made = many_lines(lines, names, reach)
        for reason, (parts, active, kind) in (
            *states.items(),
            ("GIVER", service_giver),
        ):
            stored = gives(
                Delegation, **stored_parts(**{"id": GRANT, "lines": made, **parts})
            )
            world.answer = stored, subject(active=active, kind=kind)
            got, value = outcome(gives(gate.delegated, robot, FLOW, GRANT))
            if reason == "context":
                assert got == "context", (lines, names, reach)
                held = read(value, "delegation")
                assert held is stored
            else:
                same = (got, value) == ("refused", reason)
                assert same, (reason, lines, names, reach)


def test_a_line_keeps_its_reach_and_its_names() -> None:
    for names, reach in product((0, 1, 2, 3, 7, 13, 64), Reach):
        fields = frozenset(f"field_{number}" for number in range(names))
        for action in ("read", "write", "delete"):
            parts = line_parts(action=action, reach=reach, fields=fields)
            made = gives(Line, **parts)
            kept = read(made, "reach")
            assert kept is reach, (names, action)
            held = read(made, "fields")
            assert held is fields
