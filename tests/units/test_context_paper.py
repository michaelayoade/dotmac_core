"""Promises of ``docs/K11b-context.md``, one by one, where the other tests had a gap.

Every call that should succeed is made with ``gives`` and every call that should
be refused with ``said``, so that a broken promise fails by an assertion.
"""

import copy
import dataclasses
import pickle
import sys
import threading
from contextvars import ContextVar
from datetime import UTC, date, datetime, timedelta, timezone
from functools import partial
from operator import eq
from typing import Any, NamedTuple, override
from uuid import UUID

from fixed import assert_fixed, gives, read, refuses, said
from lets_in_access import whole_claims, whole_identity

from dotmac_core import context as context_module
from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    EntryError,
    EvidenceFault,
    Identity,
    Known,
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
HOUR = timedelta(hours=1)
ADA, BOT, TENANT = UUID(int=1), UUID(int=2), UUID(int=9)
GRANT, FLOW = UUID(int=21), UUID(int=31)
NO_ACTOR = "DefinitionError: actor: must be made by an entry of this gate"
NO_PAIR = (
    "DefinitionError: delegations: must answer with a Delegation and the Subject "
    "of its giver"
)
NO_LINES = "DefinitionError: delegation.lines: must be a tuple of Line, not empty"
NO_ENTRIES = "DefinitionError: entries: must be a tuple of Entry, not empty"


class Names(Verifier[str], Directory):
    """Made up: ``ada`` is a person, ``bot`` a service."""

    @property
    @override
    def issuer(self) -> str:
        return "names.example"

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return record_from(
            Verified,
            {
                **whole_claims(),
                "issuer": self.issuer,
                "outside_id": evidence,
                "kind": ActorKind.SERVICE if evidence == "bot" else ActorKind.USER,
                "evidence_id": "n-1",
                "valid_from": NOW - HOUR,
                "valid_until": NOW + HOUR,
            },
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        number = BOT if outside_id == "bot" else ADA
        kind = ActorKind.SERVICE if outside_id == "bot" else ActorKind.USER
        identity = Identity(
            **whole_identity(
                id=UUID(int=10 + number.int),
                issuer=issuer,
                outside_id=outside_id,
                subject_id=number,
                withdrawn=False,
            )
        )
        return ((identity, Subject(id=number, kind=kind, active=True)),)


def line_parts(**other: object) -> dict[str, Any]:
    parts: dict[str, object] = {
        "doctype": "sample.node",
        "action": "change",
        "reach": Reach.OWN,
        "fields": frozenset({"name"}),
    }
    return {**parts, **other}


def line(**other: object) -> Line:
    return gives(Line, **line_parts(**other))


def delegation(**other: object) -> Delegation:
    parts: dict[str, Any] = {
        "id": GRANT,
        "giver_id": ADA,
        "service_id": BOT,
        "tenant_id": TENANT,
        "lines": (line(),),
        "valid_until": NOW + HOUR,
        "withdrawn": False,
    }
    return Delegation(**{**parts, **other})


def giver() -> Subject:
    return gives(Subject, id=ADA, kind=ActorKind.USER, active=True)


class Store(Delegations):
    def __init__(self) -> None:
        self.answer: object = (gives(delegation), gives(giver))
        self.now: object = NOW
        self.raises: tuple[str, BaseException] | None = None
        self.asked = 0

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        self.asked += 1
        if self.raises and self.raises[0] == "delegations":
            raise self.raises[1]
        answer: Any = self.answer
        return answer

    def clock(self) -> datetime:
        if self.raises and self.raises[0] == "clock":
            raise self.raises[1]
        now: Any = self.now
        return now


def early() -> datetime:
    return NOW


class Desk:
    def __init__(self) -> None:
        names = Names()
        self.entry: Entry[str] = gives(Entry, names, names, early)
        self.store = Store()
        self.gate = gives(Gate, (self.entry,), self.store, self.store.clock)

    def actor(self, name: str) -> Actor:
        answer = gives(self.entry.actor, name)
        assert isinstance(answer, Accepted), answer
        return answer.value

    def own(self) -> Context:
        answer = gives(self.gate.own, self.actor("ada"), FLOW)
        assert isinstance(answer, Accepted), answer
        return answer.value

    def given(self) -> Context:
        answer = gives(self.gate.delegated, gives(self.actor, "bot"), FLOW, GRANT)
        assert isinstance(answer, Accepted), answer
        return answer.value


def test_a_delegation_is_handed_over_by_its_id() -> None:
    desk = Desk()
    robot = gives(desk.actor, "bot")
    stored = gives(delegation)
    wider = gives(delegation, lines=(line(), line(action="remove")))
    wrong: Any
    for wrong in (stored, wider, (stored, giver()), None, str(GRANT), GRANT.int):
        got = said(desk.gate.delegated, robot, FLOW, wrong)
        assert got == ("DefinitionError: delegation_id: must be a UUID"), wrong
    assert desk.store.asked == 0


def test_what_is_given_in_place_of_a_correlation_id_or_an_actor() -> None:
    desk = Desk()
    person, robot = gives(desk.actor, "ada"), gives(desk.actor, "bot")
    context = gives(desk.own)
    wrong: Any
    for wrong in (context, person, None, str(FLOW), FLOW.int, FLOW.bytes):
        rule = "DefinitionError: correlation_id: must be a UUID"
        got = said(desk.gate.own, person, wrong)
        assert got == rule, wrong
        got = said(desk.gate.delegated, robot, wrong, GRANT)
        assert got == rule, wrong
    for wrong in (None, person.subject_id, context, giver(), (person,)):
        got = said(desk.gate.own, wrong, FLOW)
        assert got == NO_ACTOR, wrong
        got = said(desk.gate.delegated, wrong, FLOW, GRANT)
        assert got == NO_ACTOR, wrong
    assert desk.store.asked == 0


def test_a_correlation_id_decides_nothing() -> None:
    desk = Desk()
    person, robot = gives(desk.actor, "ada"), gives(desk.actor, "bot")
    for flow in (FLOW, ADA, BOT, GRANT, TENANT, UUID(int=0)):
        for _ in range(2):
            own = gives(desk.gate.own, person, flow)
            assert type(own) is Accepted
            assert own.value.correlation_id is flow
            assert own.value.delegation is None
            acted = gives(desk.gate.delegated, robot, flow, GRANT)
            assert type(acted) is Accepted
            assert acted.value.delegation is not None


def test_an_action_may_need_no_field_and_lines_are_one_or_more() -> None:
    got = read(gives(line, fields=frozenset()), "fields")
    got = gives(eq, got, frozenset())
    assert got
    got = gives(eq, gives(line, fields=frozenset({"a", "b2", "c_d"})).action, "change")
    assert got
    for count in (1, 2, 3):
        lines = tuple(line(action=f"act{number}") for number in range(count))
        got = gives(delegation, lines=lines)
        assert got.lines is lines


class Text(str):
    __slots__ = ()


class Set(frozenset[str]):
    __slots__ = ()


class Lines(tuple[Line, ...]):
    __slots__ = ()


def test_what_is_given_in_place_of_a_part_of_a_line() -> None:
    rules = {
        "doctype": "must be the key of a DocType",
        "action": "must be a name",
        "reach": "must be a Reach",
        "fields": "must be a frozenset of names",
    }
    wrong: dict[str, tuple[object, ...]] = {
        "doctype": (None, "sample", Text("sample.node"), "sample._node", 1),
        "action": (None, "*", "_a", Text("change"), "a b", ""),
        "reach": (None, "all", "own", Reach),
        "fields": (
            None,
            "all",
            {"name"},
            ("name",),
            Set({"name"}),
            frozenset({Text("name")}),
            frozenset({"name", "*"}),
            frozenset({"name", "size", "_a"}),
        ),
    }
    for part, values in wrong.items():
        for value in values:
            got = said(Line, **line_parts(**{part: value}))
            assert got == (f"DefinitionError: line.{part}: {rules[part]}"), value
        parts: dict[str, Any] = {
            "doctype": "sample.node",
            "action": "change",
            "reach": Reach.OWN,
            "fields": frozenset(),
        }
        del parts[part]
        got = said(partial(Line, **parts))
        assert got.startswith("TypeError: "), part


def test_what_is_given_in_place_of_a_part_of_a_delegation() -> None:
    others: tuple[object, ...] = (None, str(ADA), 1, ADA.bytes, giver())
    for part in ("id", "giver_id", "service_id", "tenant_id"):
        for value in others:
            got = said(delegation, **{part: value})
            assert got == (f"DefinitionError: delegation.{part}: must be a UUID"), value
    one = line()
    for lines in (None, (), [], [one], one, Lines((one,)), ((one,),), (one, None)):
        got = said(delegation, lines=lines)
        assert got == NO_LINES, lines
    zone = timezone(HOUR)
    for end in (None, NOW.replace(tzinfo=None), NOW.astimezone(zone), date(2026, 1, 1)):
        got = said(delegation, valid_until=end)
        assert got == (
            "DefinitionError: delegation.valid_until: must be a datetime in UTC"
        ), end
    for value in ("false", "", 0, 1, None):
        got = said(delegation, withdrawn=value)
        assert got == ("DefinitionError: delegation.withdrawn: must be a bool"), value


class Pair(NamedTuple):
    delegation: object
    giver: object


class Registered:
    pass


def test_what_is_given_in_place_of_the_parts_of_a_gate() -> None:
    desk = Desk()
    store, entry = desk.store, desk.entry
    gives(Delegations.register, Registered)
    for count in (1, 2, 3):
        got = gives(Gate, (entry,) * count, store, store.clock)
        assert type(got) is Gate
    wrong: Any
    for wrong in ((), None, entry, [entry], (entry, None), ((entry,),)):
        got = said(Gate, wrong, store, store.clock)
        got = gives(eq, got, NO_ENTRIES)
        assert got, wrong
    for wrong in (None, object(), Store, Registered()):
        got = said(Gate, (entry,), wrong, store.clock)
        got = gives(eq, got, "DefinitionError: delegations: must be a Delegations")
        assert got, wrong
    for wrong in (None, NOW, "clock"):
        got = said(Gate, (entry,), store, wrong)
        got = gives(eq, got, "DefinitionError: clock: must be a function")
        assert got, wrong


def test_what_is_given_in_place_of_the_time() -> None:
    desk = Desk()
    person, robot = gives(desk.actor, "ada"), gives(desk.actor, "bot")
    zone = timezone(HOUR)
    for wrong in (None, "now", date(2026, 1, 1), NOW.astimezone(zone)):
        desk.store.now = wrong
        rule = "DefinitionError: clock: must give a datetime in UTC"
        got = said(desk.gate.own, person, FLOW)
        assert got == rule, wrong
        got = said(desk.gate.delegated, robot, FLOW, GRANT)
        assert got == rule, wrong
    assert desk.store.asked == 0


def test_what_is_given_in_place_of_the_answer_of_storage() -> None:
    desk = Desk()
    robot = gives(desk.actor, "bot")
    one, subject = gives(delegation), gives(giver)
    wrong: tuple[object, ...] = (
        [one, subject],
        Pair(one, subject),
        one,
        subject,
        (),
        (one,),
        (one, subject, subject),
        (subject, one),
        (one, None),
        (None, subject),
        False,
        0,
        "",
    )
    for answer in wrong:
        desk.store.answer = answer
        got = said(desk.gate.delegated, robot, FLOW, GRANT)
        assert got == NO_PAIR, answer
    desk.store.answer = None
    refused = gives(desk.gate.delegated, robot, FLOW, GRANT)
    assert type(refused) is Rejected
    assert [one.reason.name for one in refused.errors] == ["UNKNOWN"]


def test_own_asks_nothing_about_delegations() -> None:
    desk = Desk()
    desk.store.answer = (
        gives(delegation, withdrawn=True, valid_until=NOW - HOUR),
        gives(giver),
    )
    for name in ("ada", "bot"):
        actor = gives(desk.actor, name)
        got = gives(desk.gate.own, actor, FLOW)
        assert type(got) is Accepted
    assert desk.store.asked == 0
    # From a delegated context: a real one of its own, without the delegation.
    desk.store.answer = (gives(delegation), gives(giver))
    context = desk.given()
    again = gives(desk.gate.own, context.actor, context.correlation_id)
    assert type(again) is Accepted
    assert again.value is not context
    assert again.value.delegation is None
    got = gives(desk.gate.made, again.value)
    assert got is True


def test_a_clock_of_the_gate_behind_or_ahead() -> None:
    desk = Desk()
    person, robot = gives(desk.actor, "ada"), gives(desk.actor, "bot")
    desk.store.answer = (gives(delegation, valid_until=NOW + 5 * HOUR), gives(giver))
    desk.store.now = NOW - 5 * HOUR
    got = gives(desk.gate.own, person, FLOW)
    assert type(got) is Accepted
    got = gives(desk.gate.delegated, robot, FLOW, GRANT)
    assert type(got) is Accepted
    desk.store.now = NOW + 2 * HOUR
    for answer in (
        gives(desk.gate.own, person, FLOW),
        gives(desk.gate.delegated, robot, FLOW, GRANT),
    ):
        assert type(answer) is Rejected
        assert [one.reason.name for one in answer.errors] == ["EXPIRED"]


def test_a_part_that_fails_and_what_is_kept_of_it() -> None:
    desk = Desk()
    robot = gives(desk.actor, "bot")
    ask = partial(desk.gate.delegated, robot, FLOW, GRANT)
    for part in ("clock", "delegations"):
        desk.store.raises = (part, RuntimeError("secret"))
        got = said(ask)
        assert got == f"EntryError: {part}: gave no answer"
        failed = refuses(EntryError, ask)
        assert failed.part == part
        assert failed.__context__ is None
        assert failed.__cause__ is None
        desk.store.raises = (part, KeyboardInterrupt())
        refuses(KeyboardInterrupt, ask)
    desk.store.raises = None
    got = gives(ask)
    assert type(got) is Accepted


def test_a_copy_is_the_object_itself_and_the_same_one_is_handed_on() -> None:
    desk = Desk()
    for one in (gives(desk.own), desk.given(), desk.gate):
        got = gives(copy.copy, one)
        assert got is one
        got = gives(copy.deepcopy, one)
        assert got is one
        several = gives(copy.deepcopy, [one, one, one])
        assert [held is one for held in several] == [True, True, True]


def test_nothing_is_fixed_but_as_made_and_nothing_shown_that_should_not() -> None:
    desk = Desk()
    own, acted = gives(desk.own), desk.given()
    for one in (
        own,
        acted,
        desk.gate,
        gives(line),
        gives(delegation),
        gives(NotDelegated, DelegationReason.GIVER),
    ):
        assert_fixed(one)
    assert [(one.name, one.value) for one in Reach] == [("OWN", "own"), ("ALL", "all")]
    got = gives(repr, acted)
    assert "lines" not in got
    got = gives(repr, gives(delegation))
    assert "lines" not in got
    got = gives(repr, own)
    assert "origin" not in got
    got = gives(repr, desk.gate)
    assert got == "Gate()"
    by_place: Any
    for by_place, parts in (
        (Line, ("sample.node", "change", Reach.OWN, frozenset())),
        (Delegation, (GRANT, ADA, BOT, TENANT, (line(),), NOW, False)),
    ):
        got = said(by_place, *parts)
        assert got.startswith("TypeError: ")
    abstract: Any = Delegations
    got = said(abstract)
    assert got.startswith("TypeError: ")


def test_who_makes_a_context() -> None:
    desk = Desk()
    context = desk.given()
    missing = "missing 1 required positional argument"
    bare = said(Context)
    assert bare.startswith("TypeError: ")
    assert missing in bare
    wrong: Any
    for wrong in (None, context, desk.gate):
        got = said(Context, wrong)
        assert got == ("DefinitionError: context: must be made by a Gate")
    replace: Any = dataclasses.replace
    changes: tuple[dict[str, object], ...] = ({}, {"delegation": None})
    for change in changes:
        got = said(replace, context, **change)
        assert got.startswith("TypeError: ")
        if sys.version_info >= (3, 13):
            got = said(vars(copy)["replace"], context, **change)
            assert got.startswith("TypeError: ")


def test_neither_is_stored_and_nothing_is_built_on_them() -> None:
    desk = Desk()
    for one, name in ((gives(desk.own), "context"), (desk.gate, "gate")):
        refused = f"TypeError: {gives(format, name)}: must not be pickled"
        for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
            got = said(pickle.dumps, one, protocol)
            assert got == refused
        state: Any = one
        got = said(state.__setstate__, {})
        assert got == refused
    for base, name in ((Context, "context"), (Gate, "gate")):
        bases: tuple[type, ...]
        for bases in ((base,), (base, Registered)):
            make = partial(type, "Built", bases, {})
            got = said(make)
            got_2 = gives(format, name)
            assert got == f"DefinitionError: {got_2}: must not be built on"


def held_by_the_module() -> list[str]:
    """Name what the module holds that could be a current context."""
    current = (ContextVar, threading.local, Context)
    return [
        name
        for name, value in vars(context_module).items()
        if isinstance(value, current)
    ]


def test_the_core_keeps_no_current_context() -> None:
    assert held_by_the_module() == []
    desk = Desk()
    made = gives(desk.own)
    held = (desk.gate, desk.entry)
    for one in held:
        parts = [getattr(one, part.name) for part in dataclasses.fields(one)]
        gives(desk.gate.own, made.actor, FLOW)
        gives(desk.gate.delegated, gives(desk.actor, "bot"), FLOW, GRANT)
        after = [getattr(one, part.name) for part in dataclasses.fields(one)]
        assert [a is b for a, b in zip(parts, after, strict=True)] == [True] * len(
            parts
        )
    # Looked at again: a module may take one only when a context is made.
    assert held_by_the_module() == []
