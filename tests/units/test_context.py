"""Under whom something is done: only a gate of the application says so."""

import asyncio
import copy
import dataclasses
import io
import itertools
import logging
import pickle
import sys
import threading
import traceback
import types
import warnings
from asyncio import AbstractChildWatcher
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from functools import partial
from operator import eq
from types import FunctionType
from typing import Any, NamedTuple, override
from uuid import UUID, uuid4
from weakref import proxy

import pytest
from fixed import assert_fixed, gives, said
from pickled import assert_not_pickled, assert_refused

from dotmac_core import actor as actor_module
from dotmac_core import context as context_module
from dotmac_core._asking import asked
from dotmac_core._unpicklable import unpicklable
from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    EntryError,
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
HOUR = timedelta(hours=1)
ADA = UUID(int=1)
BOT = UUID(int=2)
BOB = UUID(int=3)
EVE = UUID(int=4)
TENANT = UUID(int=9)
SAME = UUID(int=21)
OTHER_ID = UUID(int=22)
FLOW = UUID(int=31)

HUGE = 10**5000


def anew(one: UUID) -> UUID:
    """An equal ID in an object of its own, as storage and callers give one."""
    return UUID(int=one.int)


PEOPLE: dict[str, tuple[UUID, ActorKind]] = {
    "ada": (ADA, ActorKind.USER),
    "eve": (EVE, ActorKind.USER),
    "bot": (BOT, ActorKind.SERVICE),
    "bob": (BOB, ActorKind.SERVICE),
}


class Name(Verifier[str]):
    """Made up: the evidence is a name, good until a moment that is set."""

    def __init__(self, issuer: str = "names.example") -> None:
        self.name = issuer
        self.until = NOW + HOUR

    @property
    @override
    def issuer(self) -> str:
        return self.name

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return gives(
            record_from,
            Verified,
            {
                "issuer": self.name,
                "outside_id": evidence,
                "kind": PEOPLE[evidence][1],
                "evidence_id": f"session of {evidence}",
                "valid_from": NOW - HOUR,
                "valid_until": self.until,
            },
        )


class Everybody(Directory):
    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        one, kind = PEOPLE[outside_id]
        identity = gives(
            Identity,
            # No identity has the ID of a subject or of anything else.
            id=UUID(int=100 + one.int),
            issuer=issuer,
            outside_id=outside_id,
            subject_id=anew(one),
            withdrawn=False,
        )
        return ((identity, gives(Subject, id=anew(one), kind=kind, active=True)),)


class Clock:
    def __init__(self, now: object = NOW) -> None:
        self.now = now
        self.reads = 0

    def __call__(self) -> datetime:
        self.reads += 1
        return self.now


def built(case: object) -> object:
    """Make what a case needs inside its test; anything else is given as it is."""
    return case() if type(case) is FunctionType else case


def early() -> datetime:
    """The clock of an entry: a moment at which all evidence still holds."""
    return NOW - HOUR


def person(
    one: UUID = ADA, kind: ActorKind = ActorKind.USER, *, active: bool = True
) -> Subject:
    return gives(Subject, id=anew(one), kind=kind, active=active)


def line_parts(**other: object) -> dict[str, Any]:
    said: dict[str, object] = {
        "doctype": "sample.node",
        "action": "change",
        "reach": Reach.OWN,
        "fields": frozenset({"name"}),
    }
    return {**said, **other}


def line(**other: object) -> Line:
    return gives(Line, **line_parts(**other))


def both_lines() -> tuple[Line, ...]:
    """Two that differ in everything, so that order and loss show."""
    other = line(
        doctype="sample.edge",
        action="remove",
        reach=Reach.ALL,
        fields=frozenset({"note", "size"}),
    )
    return (line(), other)


def delegation_parts(**other: object) -> dict[str, Any]:
    said: dict[str, object] = {
        "id": anew(SAME),
        "giver_id": anew(ADA),
        "service_id": anew(BOT),
        "tenant_id": anew(TENANT),
        "lines": both_lines(),
        # Not the end of the evidence, so that neither is taken for the other.
        "valid_until": NOW + 2 * HOUR,
        "withdrawn": False,
    }
    return {**said, **other}


def delegation(**other: object) -> Delegation:
    return gives(Delegation, **delegation_parts(**other))


class Store(Delegations):
    """Made up by the test: what is stored now."""

    def __init__(self, answer: object = None) -> None:
        self.answer = (delegation(), person()) if answer is None else answer
        self.asked: list[UUID] = []

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        self.asked.append(delegation_id)
        return self.answer


class Nothing(Delegations):
    @override
    def find(self, delegation_id: UUID) -> Given | None:
        return None


class Desk:
    """One application: an entry, what is stored, a clock and the gate."""

    def __init__(self, store: Delegations | None = None, now: object = NOW) -> None:
        self.verifier = Name()
        self.entry = gives(Entry, self.verifier, Everybody(), early)
        self.store = Store() if store is None else store
        self.clock = Clock(now)
        self.gate = gives(Gate, (self.entry,), self.store, self.clock)

    def actor(self, name: str = "ada") -> Actor:
        answer = gives(self.entry.actor, name)
        assert isinstance(answer, Accepted), answer
        return answer.value

    def own(self, name: str = "ada") -> Context:
        answer = gives(self.gate.own, self.actor(name), FLOW)
        assert isinstance(answer, Accepted), answer
        return answer.value

    def given(self, name: str = "bot") -> Context:
        answer = gives(self.gate.delegated, self.actor(name), FLOW, anew(SAME))
        assert isinstance(answer, Accepted), answer
        return answer.value


def not_signed_in() -> Rejected[NotSignedIn]:
    return gives(Rejected, (gives(NotSignedIn, Reason.EXPIRED),))


def refusal(why: DelegationReason) -> Rejected[NotDelegated]:
    return gives(Rejected, (gives(NotDelegated, why),))


def test_the_words_of_reach_and_of_the_reasons() -> None:
    assert [(one.name, one.value) for one in Reach] == [("OWN", "own"), ("ALL", "all")]
    assert [one.name for one in DelegationReason] == [
        "UNKNOWN",
        "OTHER_SERVICE",
        "WITHDRAWN",
        "EXPIRED",
        "GIVER",
    ]


@pytest.mark.parametrize("module", [actor_module, context_module])
def test_the_helpers_are_offered_by_neither_module(module: types.ModuleType) -> None:
    assert vars(module)["_asked"] is asked
    assert vars(module)["_unpicklable"] is unpicklable
    assert not {"asked", "unpicklable"} & set(vars(module))


@pytest.mark.parametrize("name", ["ada", "bot"])
def test_s1_own(name: str) -> None:
    desk = Desk()
    actor = desk.actor(name)
    answer = gives(desk.gate.own, actor, FLOW)
    assert isinstance(answer, Accepted)
    context = answer.value
    assert context.actor is actor
    assert context.correlation_id is FLOW
    assert context.delegation is None
    assert gives(desk.gate.made, context)


def test_s2_delegated() -> None:
    desk = Desk()
    actor = desk.actor("bot")
    answer = gives(desk.gate.delegated, actor, FLOW, anew(SAME))
    assert isinstance(answer, Accepted)
    context = answer.value
    assert context.actor is actor
    assert context.actor.subject_id == BOT
    assert context.correlation_id is FLOW
    assert gives(eq, context.delegation, delegation())
    assert gives(eq, context.delegation.lines, both_lines())
    assert gives(desk.gate.made, context)


def third(context: Context) -> Context:
    return context


def second(context: Context) -> Context:
    return third(context)


def first(context: Context) -> Context:
    return second(context)


@pytest.mark.parametrize("make", [Desk.own, Desk.given], ids=["own", "delegated"])
def test_s3_three_calls_deep(make: Callable[[Desk], Context]) -> None:
    context = make(Desk())
    assert first(context) is context


def test_s4_threads_and_tasks_keep_their_own() -> None:
    desk = Desk()
    one, other = desk.own(), desk.given()
    seen: list[Context] = []
    thread = threading.Thread(target=lambda: seen.append(first(one)))
    thread.start()
    thread.join()
    assert seen == [one]

    async def turns(context: Context, order: list[Context]) -> Context:
        for _ in range(3):
            order.append(context)
            await asyncio.sleep(0)
        return first(context)

    async def both() -> None:
        order: list[Context] = []
        assert await asyncio.to_thread(first, one) is one
        results = await asyncio.gather(turns(one, order), turns(other, order))
        assert results[0] is one
        assert results[1] is other
        assert order == [one, other] * 3

    asyncio.run(both())


def test_s5_one_correlation_and_two_entries() -> None:
    desk = Desk()
    machines = gives(Entry, Name("machines.example"), Everybody(), early)
    gate = gives(Gate, (desk.entry, machines), desk.store, desk.clock)
    machine = gives(machines.actor, "bot")
    assert isinstance(machine, Accepted)
    one = gives(gate.own, desk.actor(), FLOW)
    other = gives(gate.own, machine.value, FLOW)
    assert isinstance(one, Accepted)
    assert isinstance(other, Accepted)
    assert one.value.correlation_id == other.value.correlation_id
    assert one.value != other.value


def test_s6_just_before_the_end_of_the_evidence() -> None:
    desk = Desk()
    desk.verifier.until = NOW + TICK
    assert desk.own().actor.valid_until == NOW + TICK
    context = desk.given()
    assert context.delegation is not None
    assert context.delegation.valid_until == NOW + 2 * HOUR


def test_s6_just_before_the_end_of_the_delegation() -> None:
    desk = Desk(Store((delegation(valid_until=NOW + TICK), person())))
    context = desk.given()
    assert context.actor.valid_until == NOW + HOUR
    assert context.delegation is not None
    assert context.delegation.valid_until == NOW + TICK


def test_s7_all_stay_as_they_are() -> None:
    desk = Desk()
    assert_fixed(line())
    assert_fixed(delegation())
    assert_fixed(gives(NotDelegated, DelegationReason.GIVER))
    assert_fixed(desk.given())
    assert_fixed(desk.gate)


def test_s8_the_clock_once_and_storage_each_time() -> None:
    desk = Desk()
    store = desk.store
    assert isinstance(store, Store)
    actor = desk.actor("bot")
    assert desk.clock.reads == 0
    gives(desk.gate.own, actor, FLOW)
    assert (desk.clock.reads, store.asked) == (1, [])
    gives(desk.gate.delegated, actor, FLOW, anew(SAME))
    assert (desk.clock.reads, store.asked) == (2, [SAME])
    store.answer = (delegation(withdrawn=True), person())
    answer = gives(desk.gate.delegated, actor, FLOW, anew(SAME))
    assert gives(eq, answer, refusal(DelegationReason.WITHDRAWN))
    assert (desk.clock.reads, store.asked) == (3, [SAME, SAME])


@pytest.mark.parametrize(
    "make",
    [
        lambda _: None,
        lambda _: BOT,
        lambda _: person(),
        lambda _: Desk().actor(),
        lambda _: proxy(Name()),
        lambda _: 10**5000,
    ],
    ids=["none", "ID", "subject", "foreign", "gone", "huge"],
)
def test_r1_no_actor_of_this_gate(make: Callable[[Desk], object]) -> None:
    desk = Desk()
    actor = make(desk)
    same_id = anew(SAME)
    for call in (
        lambda: desk.gate.own(actor, FLOW),
        lambda: desk.gate.delegated(actor, FLOW, same_id),
    ):
        assert (
            said(call)
            == "DefinitionError: actor: must be made by an entry of this gate"
        )
    assert desk.clock.reads == 0


@pytest.mark.parametrize("until", [NOW, NOW - TICK], ids=["at the end", "after"])
def test_r2_evidence_that_has_ended(until: datetime) -> None:
    desk = Desk()
    desk.verifier.until = until
    for answer in (
        gives(desk.gate.own, desk.actor("bot"), FLOW),
        gives(desk.gate.delegated, desk.actor("bot"), FLOW, anew(SAME)),
    ):
        assert gives(eq, answer, not_signed_in())


@pytest.mark.parametrize(
    ("answer", "name", "why"),
    [
        (None, "bot", DelegationReason.UNKNOWN),
        (lambda: (delegation(), person()), "bob", DelegationReason.OTHER_SERVICE),
        (lambda: (delegation(), person()), "ada", DelegationReason.OTHER_SERVICE),
        (lambda: (delegation(), person()), "eve", DelegationReason.OTHER_SERVICE),
        (
            lambda: (delegation(service_id=EVE), person()),
            "eve",
            DelegationReason.OTHER_SERVICE,
        ),
        (
            lambda: (delegation(withdrawn=True), person()),
            "bot",
            DelegationReason.WITHDRAWN,
        ),
        (
            lambda: (delegation(valid_until=NOW), person()),
            "bot",
            DelegationReason.EXPIRED,
        ),
        (
            lambda: (delegation(valid_until=NOW - TICK), person()),
            "bot",
            DelegationReason.EXPIRED,
        ),
        (lambda: (delegation(), person(active=False)), "bot", DelegationReason.GIVER),
        (
            lambda: (delegation(), person(kind=ActorKind.SERVICE)),
            "bot",
            DelegationReason.GIVER,
        ),
    ],
    ids=[
        "unknown",
        "another service",
        "the giver",
        "a person",
        "a person named as service",
        "withdrawn",
        "at the end",
        "after the end",
        "inactive giver",
        "giver is a service",
    ],
)
def test_r2_every_reason(answer: object, name: str, why: DelegationReason) -> None:
    answer = built(answer)
    desk = Desk(Nothing() if answer is None else Store(answer))
    result = gives(desk.gate.delegated, desk.actor(name), FLOW, anew(SAME))
    assert gives(eq, result, refusal(why))


THIRD = UUID(int=8)


@pytest.mark.parametrize(
    ("found", "giver", "service", "subject"),
    list(
        itertools.product(
            (SAME, OTHER_ID), (ADA, BOT, THIRD), (BOT, ADA, THIRD), (ADA, BOT, THIRD)
        )
    ),
)
def test_r2a_answers_that_contradict_themselves(
    found: UUID, giver: UUID, service: UUID, subject: UUID
) -> None:
    one = delegation(id=anew(found), giver_id=anew(giver), service_id=anew(service))
    desk = Desk(Store((one, person(subject))))
    answer = gives(desk.gate.delegated, desk.actor("bot"), FLOW, anew(SAME))
    fits = found == SAME and subject == giver and giver != service
    if not fits:
        assert gives(eq, answer, refusal(DelegationReason.UNKNOWN))
    elif service != BOT:
        assert gives(eq, answer, refusal(DelegationReason.OTHER_SERVICE))
    else:
        assert isinstance(answer, Accepted)
        assert gives(eq, answer.value.delegation, one)


#: Everything that can be wrong with what is stored, at once.
ALL_WRONG: dict[str, object] = {"withdrawn": True, "valid_until": NOW}


def gone_giver() -> Subject:
    return person(kind=ActorKind.SERVICE, active=False)


@pytest.mark.parametrize(
    ("answer", "name", "why"),
    [
        (
            lambda: (delegation(id=OTHER_ID, **ALL_WRONG), gone_giver()),
            "ada",
            DelegationReason.UNKNOWN,
        ),
        (
            lambda: (delegation(**ALL_WRONG), gone_giver()),
            "bob",
            DelegationReason.OTHER_SERVICE,
        ),
        (
            lambda: (delegation(**ALL_WRONG), gone_giver()),
            "bot",
            DelegationReason.WITHDRAWN,
        ),
        (
            lambda: (delegation(valid_until=NOW), gone_giver()),
            "bot",
            DelegationReason.EXPIRED,
        ),
    ],
    ids=["contradiction first", "then service", "then withdrawn", "then expired"],
)
def test_r3_the_first_fault_is_the_one(
    answer: object, name: str, why: DelegationReason
) -> None:
    answer = built(answer)
    desk = Desk(Store(answer))
    answer = gives(desk.gate.delegated, desk.actor(name), FLOW, anew(SAME))
    assert gives(eq, answer, refusal(why))


def test_r3_nothing_is_asked_before_its_turn() -> None:
    store = Store()
    desk = Desk(store)
    desk.verifier.until = NOW
    answer = gives(desk.gate.delegated, desk.actor(), FLOW, anew(SAME))
    assert gives(eq, answer, not_signed_in())
    foreign = Desk().actor()
    bad = "not an ID"
    assert said(lambda: desk.gate.delegated(foreign, bad, bad)) == (
        "DefinitionError: actor: must be made by an entry of this gate"
    )
    actor = desk.actor()
    assert said(lambda: desk.gate.delegated(actor, bad, bad)) == (
        "DefinitionError: correlation_id: must be a UUID"
    )
    assert said(lambda: desk.gate.delegated(actor, FLOW, bad)) == (
        "DefinitionError: delegation_id: must be a UUID"
    )
    assert store.asked == []
    assert desk.clock.reads == 1


@pytest.mark.parametrize(
    ("whose", "until", "flow", "key", "text"),
    [
        ("foreign", NOW + HOUR, None, SAME, "actor"),
        ("foreign", NOW + HOUR, FLOW, None, "actor"),
        ("foreign", NOW + HOUR, None, None, "actor"),
        ("foreign", NOW, None, None, "actor"),
        ("its own", NOW + HOUR, None, None, "correlation_id"),
        ("its own", NOW + HOUR, FLOW, None, "delegation_id"),
        ("its own", NOW, None, SAME, "correlation_id"),
        ("its own", NOW, FLOW, None, "delegation_id"),
    ],
)
def test_r3_actor_then_ids_then_clock(
    whose: str, until: datetime, flow: UUID | None, key: UUID | None, text: str
) -> None:
    rules = {
        "actor": "actor: must be made by an entry of this gate",
        "correlation_id": "correlation_id: must be a UUID",
        "delegation_id": "delegation_id: must be a UUID",
    }
    # A clock that would be refused too: nothing before it may be passed over.
    for now in (NOW, None):
        desk = Desk(now=now)
        maker = Desk() if whose == "foreign" else desk
        maker.verifier.until = until
        actor = maker.actor("bot")
        assert (
            said(partial(desk.gate.delegated, actor, flow, key))
            == f"DefinitionError: {rules[text]}"
        )
        if text != "delegation_id":
            assert (
                said(partial(desk.gate.own, actor, flow))
                == f"DefinitionError: {rules[text]}"
            )
        store = desk.store
        assert isinstance(store, Store)
        assert (desk.clock.reads, store.asked) == (0, [])


def replacers() -> list[Callable[..., object]]:
    newer = [copy.replace] if sys.version_info >= (3, 13) else []
    return [dataclasses.replace, *newer]


@pytest.mark.parametrize("replace", replacers())
def test_r4_no_part_is_changed(replace: Callable[..., object]) -> None:
    desk = Desk()
    context = desk.given()
    other = desk.actor()
    for name, value in (
        ("actor", other),
        ("correlation_id", OTHER_ID),
        ("delegation", None),
        ("origin", context.origin),
    ):
        with pytest.raises((AttributeError, TypeError)):
            setattr(context, name, value)
        with pytest.raises((AttributeError, TypeError)):
            delattr(context, name)
        with pytest.raises(TypeError):
            replace(context, **{name: value})
    with pytest.raises(TypeError):
        replace(context)


def test_r4_a_wider_copy_gets_into_no_context() -> None:
    desk = Desk()
    context = desk.given()
    stored = context.delegation
    assert stored is not None
    wider = gives(
        dataclasses.replace,
        stored,
        lines=(line(reach=Reach.ALL, fields=frozenset({"name", "note"})),),
    )
    assert wider.id == stored.id
    assert gives(eq, context.delegation.lines, both_lines())
    again = desk.given().delegation
    assert again is not None
    assert gives(eq, again.lines, both_lines())


def test_r5_whose_context() -> None:
    desk = Desk()
    context = desk.given()
    other = gives(Gate, (desk.entry,), desk.store, desk.clock)
    theirs = gives(other.own, context.actor, FLOW)
    assert isinstance(theirs, Accepted)
    assert gives(other.made, theirs.value)
    assert not gives(desk.gate.made, theirs.value)
    assert not gives(other.made, context)
    assert_refused("context", lambda: pickle.dumps(context))
    assert_refused("gate", lambda: pickle.dumps((desk.gate, context)))
    for value in (context.actor, None, proxy(Name()), context.origin, 10**5000):
        assert gives(desk.gate.made, value) is False


def test_r6_a_copy_is_itself() -> None:
    desk, foreign = Desk(), Desk()
    context, theirs = desk.own(), foreign.own()
    for one in (context, desk.gate):
        assert gives(copy.copy, one) is one
        assert gives(copy.deepcopy, one) is one
        assert gives(copy.deepcopy, [one])[0] is one
    memo: dict[int, object] = {id(theirs.origin): context.origin}
    copied = gives(copy.deepcopy, theirs, memo)
    assert copied is theirs
    assert not gives(desk.gate.made, copied)
    memo = {id(theirs.origin): context.origin}
    gate = gives(copy.deepcopy, foreign.gate, memo)
    assert gate is foreign.gate
    again = gives(gate.own, theirs.actor, FLOW)
    assert isinstance(again, Accepted)
    assert not gives(desk.gate.made, again.value)


@pytest.mark.parametrize("word", ["context", "gate"])
def test_r5_no_road_of_pickle(word: str, monkeypatch: pytest.MonkeyPatch) -> None:
    desk, foreign = Desk(), Desk()
    one: object = {"context": foreign.own(), "gate": foreign.gate}[word]
    carried = foreign.own().origin
    assert_not_pickled(word, one, carried, desk.own().origin, monkeypatch)
    assert not gives(desk.gate.made, one)
    assert not gives(desk.gate.made, foreign.own())


class Beside:
    """Says nothing about its subclasses, so their refusal is never reached."""

    def __init_subclass__(cls, **_: object) -> None:
        pass


def by_statement(base: type) -> type:
    return dataclasses.dataclass(frozen=True)(type("Other", (Beside, base), {}))


def by_function(base: type) -> type:
    return dataclasses.make_dataclass("Other", [], bases=(Beside, base), frozen=True)


def by_the_standard_library(base: type) -> type:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        made = types.new_class("Other", (AbstractChildWatcher, base))
    return dataclasses.dataclass(frozen=True)(made)


BUILDS = [by_statement, by_function, by_the_standard_library]


@pytest.mark.parametrize(("base", "name"), [(Context, "context"), (Gate, "gate")])
def test_r7_no_class_is_built_on_them(base: type, name: str) -> None:
    for make in (
        lambda: type("Other", (base,), {}),
        lambda: dataclasses.make_dataclass("Other", [], bases=(base,), frozen=True),
        lambda: types.new_class("Other", (base,), {"more": 1}),
    ):
        assert said(make) == f"DefinitionError: {name}: must not be built on"


@pytest.mark.parametrize("build", BUILDS)
def test_r7_a_context_built_beside_is_not_made(
    build: Callable[[type], type],
) -> None:
    desk = Desk()
    context = desk.given()
    other = object.__new__(build(Context))
    for one in dataclasses.fields(Context):
        object.__setattr__(other, one.name, getattr(context, one.name))
    assert isinstance(other, Context)
    assert gives(desk.gate.made, other) is False


@pytest.mark.parametrize("build", BUILDS)
def test_r7_a_gate_built_beside_does_nothing(
    build: Callable[[type], Callable[..., Gate]],
) -> None:
    desk = Desk()
    context = desk.given()
    store, clock = Store(), Clock()
    own = build(Gate)((desk.entry,), store, clock, context.origin)
    same_id = anew(SAME)
    same_again = anew(SAME)
    stranger = Desk().actor()
    another = Desk().actor()
    calls: list[Callable[[], object]] = [
        lambda: own.own(context.actor, FLOW),
        lambda: own.delegated(context.actor, FLOW, same_id),
        lambda: own.made(context),
        lambda: Gate.own(own, context.actor, FLOW),
        lambda: Gate.delegated(own, context.actor, FLOW, same_again),
        lambda: Gate.made(own, context),
        lambda: own.own(stranger, None),
        lambda: own.delegated(another, None, None),
    ]
    for call in calls:
        assert said(call) == "DefinitionError: gate: must be a Gate"
    assert (clock.reads, store.asked) == (0, [])


class Entries(tuple[Entry[str], ...]):
    __slots__ = ()


class Text(str):
    __slots__ = ()


class Set(frozenset[str]):
    __slots__ = ()


class Key(UUID):
    pass


class Lines(tuple[Line, ...]):
    __slots__ = ()


class MoreLine(Line):
    pass


class MoreDelegation(Delegation):
    pass


def an_entry_built_beside() -> object:
    built = by_statement(Entry)
    desk = Desk()
    return built("names.example", desk.verifier, Everybody(), early, object())


@pytest.mark.parametrize(
    "make",
    [
        lambda _: (),
        lambda e: [e],
        lambda e: e,
        lambda _: None,
        lambda _: (None,),
        lambda e: (e, "x"),
        lambda e: ("x", e),
        lambda e: Entries((e,)),
        lambda _: (an_entry_built_beside(),),
        lambda _: (proxy(Name()),),
        lambda _: 10**5000,
    ],
)
def test_r8_a_gate_gets_its_entries(make: Callable[[object], object]) -> None:
    entries = make(Desk().entry)
    store = Store()
    clock = Clock()
    assert said(lambda: Gate(entries, store, clock)) == (
        "DefinitionError: entries: must be a tuple of Entry, not empty"
    )


@pytest.mark.parametrize(
    "value",
    [None, object(), Store, pytest.param(proxy(Name()), id="gone")],
)
def test_r8_a_gate_gets_delegations_and_a_clock(value: object) -> None:
    desk = Desk()
    clock = Clock()
    assert said(lambda: Gate((desk.entry,), value, clock)) == (
        "DefinitionError: delegations: must be a Delegations"
    )
    if not callable(value):
        store = Store()
        assert said(lambda: Gate((desk.entry,), store, value)) == (
            "DefinitionError: clock: must be a function"
        )


@pytest.mark.parametrize(
    "now",
    [
        NOW.replace(tzinfo=None),
        NOW.astimezone(timezone(HOUR)),
        None,
        "2026-12-30",
        pytest.param(10**5000, id="huge"),
    ],
)
def test_r8_the_clock_gives_utc(now: object) -> None:
    desk = Desk(now=now)
    actor = desk.actor("bot")
    same_id = anew(SAME)
    for call in (
        lambda: desk.gate.own(actor, FLOW),
        lambda: desk.gate.delegated(actor, FLOW, same_id),
    ):
        assert said(call) == "DefinitionError: clock: must give a datetime in UTC"
    store = desk.store
    assert isinstance(store, Store)
    assert store.asked == []


class MoreSubject(Subject):
    """An honest subclass, which is not exactly a ``Subject``."""


class Pair(NamedTuple):
    delegation: Delegation
    giver: Subject


@pytest.mark.parametrize(
    "answer",
    [
        False,
        0,
        (),
        lambda: [delegation(), person()],
        delegation,
        lambda: (delegation(),),
        lambda: (delegation(), person(), person()),
        lambda: (person(), delegation()),
        lambda: (delegation(), delegation()),
        lambda: (person(), person()),
        lambda: (delegation(), None),
        lambda: (
            delegation(),
            gives(MoreSubject, id=ADA, kind=ActorKind.USER, active=True),
        ),
        lambda: (None, person()),
        lambda: Pair(delegation(), person()),
        pytest.param(10**5000, id="huge"),
        pytest.param(proxy(Name()), id="gone"),
    ],
)
def test_r8_storage_answers_with_a_pair(answer: object) -> None:
    # ``type``: a proxy of something gone can't be asked for its class.
    desk = Desk(Store(answer() if type(answer) is FunctionType else answer))
    actor = desk.actor("bot")
    same_id = anew(SAME)
    assert said(lambda: desk.gate.delegated(actor, FLOW, same_id)) == (
        "DefinitionError: delegations: must answer with "
        "a Delegation and the Subject of its giver"
    )


def test_r8_an_answer_of_a_built_delegation_is_refused() -> None:
    built = gives(
        MoreDelegation,
        **{
            one.name: getattr(delegation(), one.name)
            for one in dataclasses.fields(Delegation)
        },
    )
    desk = Desk(Store((built, person())))
    actor = desk.actor("bot")
    same_id = anew(SAME)
    assert said(lambda: desk.gate.delegated(actor, FLOW, same_id)) == (
        "DefinitionError: delegations: must answer with "
        "a Delegation and the Subject of its giver"
    )


WRONG_IDS = [
    "1",
    1,
    None,
    pytest.param(10**5000, id="huge"),
    pytest.param(UUID(int=1, is_safe=[]), id="list inside"),
    pytest.param(Key(int=1), id="subclass"),
]


@pytest.mark.parametrize("wrong", WRONG_IDS)
def test_r8_the_ids_of_a_question(wrong: object) -> None:
    desk = Desk()
    actor = desk.actor("bot")
    assert said(lambda: desk.gate.own(actor, wrong)) == (
        "DefinitionError: correlation_id: must be a UUID"
    )
    assert said(lambda: desk.gate.delegated(actor, wrong, SAME)) == (
        "DefinitionError: correlation_id: must be a UUID"
    )
    assert said(lambda: desk.gate.delegated(actor, FLOW, wrong)) == (
        "DefinitionError: delegation_id: must be a UUID"
    )


@pytest.mark.parametrize("wrong", WRONG_IDS)
@pytest.mark.parametrize("name", ["id", "giver_id", "service_id", "tenant_id"])
def test_r8_the_ids_of_a_delegation(name: str, wrong: object) -> None:
    parts = delegation_parts(**{name: wrong})
    assert said(lambda: Delegation(**parts)) == (
        f"DefinitionError: delegation.{name}: must be a UUID"
    )


@pytest.mark.parametrize(
    ("name", "wrong", "rule"),
    [
        *[
            ("doctype", wrong, "must be the key of a DocType")
            for wrong in (
                "node",
                "sample.node.x",
                "sample.",
                "_a.node",
                "*",
                "sample.*",
                None,
                Text("sample.node"),
            )
        ],
        *[
            ("action", wrong, "must be a name")
            for wrong in ("*", "", "a.b", "_a", "a b", None, Text("change"))
        ],
        *[("reach", wrong, "must be a Reach") for wrong in ("own", "all", None)],
        *[
            ("fields", wrong, "must be a frozenset of names")
            for wrong in (
                "all",
                "*",
                None,
                {"name"},
                ("name",),
                Set({"name"}),
                frozenset({"*"}),
                frozenset({"name", "a.b"}),
                frozenset({Text("name")}),
                frozenset({1}),
            )
        ],
    ],
)
def test_r8_a_line(name: str, wrong: object, rule: str) -> None:
    parts = line_parts(**{name: wrong})
    assert said(lambda: Line(**parts)) == f"DefinitionError: line.{name}: {rule}"


@pytest.mark.parametrize("name", ["doctype", "action", "reach", "fields"])
def test_r8_a_line_given_something_gone(name: str) -> None:
    rules = {
        "doctype": "must be the key of a DocType",
        "action": "must be a name",
        "reach": "must be a Reach",
        "fields": "must be a frozenset of names",
    }
    gone = proxy(Name())
    parts = line_parts(**{name: gone})
    assert said(lambda: Line(**parts)) == f"DefinitionError: line.{name}: {rules[name]}"


def test_r8_an_action_may_need_no_field() -> None:
    assert line(action="remove", fields=frozenset()).fields == frozenset()
    assert line(reach=Reach.ALL).reach is Reach.ALL


NAMED = frozenset({"name"})


@pytest.mark.parametrize(
    "lines",
    [
        (),
        lambda: [line()],
        None,
        (None,),
        lambda: (line(), "x"),
        lambda: ("x", line()),
        lambda: Lines((line(),)),
        # With a field: a line made here that is refused would stop every test.
        lambda: (
            gives(MoreLine, doctype="a.b", action="c", reach=Reach.OWN, fields=NAMED),
        ),
    ],
)
def test_r8_a_delegation_has_lines(lines: object) -> None:
    if type(lines) is FunctionType:
        lines = lines()
    parts = delegation_parts(lines=lines)
    assert said(lambda: Delegation(**parts)) == (
        "DefinitionError: delegation.lines: must be a tuple of Line, not empty"
    )


@pytest.mark.parametrize(
    "end", [NOW.replace(tzinfo=None), NOW.astimezone(timezone(HOUR)), None, "x"]
)
def test_r8_the_end_of_a_delegation(end: object) -> None:
    parts = delegation_parts(valid_until=end)
    assert said(lambda: Delegation(**parts)) == (
        "DefinitionError: delegation.valid_until: must be a datetime in UTC"
    )


@pytest.mark.parametrize("wrong", ["false", 0, 1, None])
def test_r8_its_withdrawal(wrong: object) -> None:
    parts = delegation_parts(withdrawn=wrong)
    assert said(lambda: Delegation(**parts)) == (
        "DefinitionError: delegation.withdrawn: must be a bool"
    )


@pytest.mark.parametrize(
    "make",
    [lambda: Context("x"), lambda: Context(None), lambda: Context(HUGE)],
)
def test_r8_a_context_is_made_by_a_gate(make: Callable[[], object]) -> None:
    assert said(make) == "DefinitionError: context: must be made by a Gate"


@pytest.mark.parametrize(
    "make", [Context, lambda: Context(actor=None)], ids=["none", "parts"]
)
def test_r8_nothing_else_fits_a_context(make: Callable[[], object]) -> None:
    with pytest.raises(TypeError):
        make()


@pytest.mark.parametrize(
    "made",
    [line, delegation],
    ids=["line", "delegation"],
)
def test_r8_made_by_name_only(made: Callable[[], object]) -> None:
    one = made()
    in_order = tuple(getattr(one, each.name) for each in dataclasses.fields(one))
    context_type = type(one)
    with pytest.raises(TypeError):
        context_type(*in_order)


def test_what_is_shown() -> None:
    desk = Desk()
    context = desk.own()
    assert gives(repr, context) == (
        f"Context(actor={gives(repr, context.actor)}, "
        f"correlation_id={FLOW!r}, delegation=None)"
    )
    assert gives(repr, desk.gate) == "Gate()"
    shown = gives(repr, delegation())
    assert "lines" not in shown
    assert "sample.node" not in shown
    assert "session of" not in gives(repr, desk.given())


def test_equal_only_to_itself() -> None:
    desk = Desk()
    actor = desk.actor()
    one, other = gives(desk.gate.own, actor, FLOW), gives(desk.gate.own, actor, FLOW)
    assert isinstance(one, Accepted)
    assert isinstance(other, Accepted)
    assert one.value != other.value
    assert len({one.value, other.value}) == 2
    gate = gives(Gate, (desk.entry,), desk.store, desk.clock)
    assert gate != desk.gate
    assert len({gate, desk.gate}) == 2


class Unhashable(Store):
    @override
    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def test_a_gate_is_itself_whatever_its_parts() -> None:
    gate = Desk(Unhashable()).gate
    assert hash(gate) == hash(gate)


def failing(secret: str) -> Callable[..., object]:
    def fail(*_: object) -> object:
        raise ValueError(secret)

    return fail


@pytest.mark.parametrize(
    ("part", "ask"),
    [("clock", "own"), ("clock", "delegated"), ("delegations", "delegated")],
)
def test_r9_a_part_that_fails_leaves_nothing(part: str, ask: str) -> None:
    secret = f"secret-{uuid4().hex}"
    store = Store()
    if part == "delegations":
        store.find = failing(secret)
    desk = Desk(store)
    actor = desk.actor("bot")
    gate = desk.gate
    if part == "clock":
        gate = gives(Gate, (desk.entry,), store, failing(secret))
    same_id = anew(SAME)
    calls = {
        "own": lambda: gate.own(actor, FLOW),
        "delegated": lambda: gate.delegated(actor, FLOW, same_id),
    }
    written = io.StringIO()
    log = logging.getLogger("test_context")
    log.propagate = False
    handler = logging.StreamHandler(written)
    log.addHandler(handler)
    ask_now = calls[ask]
    with pytest.raises(EntryError) as wrong:
        ask_now()
    error = wrong.value
    log.error("refused", exc_info=error)
    log.removeHandler(handler)
    assert error.part == part
    assert str(error) == f"{part}: gave no answer"
    assert (error.__cause__, error.__context__) == (None, None)
    assert error.__suppress_context__
    texts = [repr(error), "".join(traceback.format_exception(error))]
    texts.append(written.getvalue())
    assert "gave no answer" in texts[-1]
    assert not any(secret in one or "ValueError" in one for one in texts)


def test_the_helper_passes_on_what_is_no_ordinary_failure() -> None:
    def stop() -> object:
        raise KeyboardInterrupt

    (entry_error,) = gives(lambda: (EntryError("clock"),))
    with pytest.raises(KeyboardInterrupt):
        asked(stop, entry_error)


def test_what_only_claims_to_be_delegations_is_refused() -> None:
    class Plain:
        pass

    class Meta(type(Delegations)):
        def __eq__(cls, other: object) -> bool:
            return cls is other or other is Plain

        @override
        def __hash__(cls) -> int:
            return hash(Plain)

    class Genuine(Delegations, metaclass=Meta):
        pass

    # Python now remembers the answer about it for ``Plain`` too.
    assert issubclass(Genuine, Delegations)
    desk = Desk()
    plain = Plain()
    clock = Clock()
    assert said(lambda: Gate((desk.entry,), plain, clock)) == (
        "DefinitionError: delegations: must be a Delegations"
    )
