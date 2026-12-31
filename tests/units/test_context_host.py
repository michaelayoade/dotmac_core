"""K11b: all that is asked of a host, failing and answering wrongly.

As ``test_actor_host.py`` for the gate, its clock and its storage.
"""

from collections.abc import Callable
from datetime import timedelta
from itertools import product
from operator import eq, getitem
from typing import Any, override

import pytest
from fixed import gives, read, refuses, said
from hostile import HELD, RAISED, Hostile, kept_nothing, shown
from lets_in_access import BOB, NOW, Delegated, clock, delegation, entry, signed_in

from dotmac_core.actor import ActorKind, EntryError, Subject
from dotmac_core.context import (
    Delegation,
    Delegations,
    Gate,
    Line,
    Reach,
)

FLOW = BOB
PAIR = (
    "DefinitionError: delegations: "
    "must answer with a Delegation and the Subject of its giver"
)


class Finds(Delegations):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @override
    def find(self, delegation_id: object) -> Any:
        return self.answer


def made(storage: object = None, time: object = None) -> tuple[Any, Any, Any]:
    desk = gives(entry)
    gate = gives(
        Gate,
        (desk,),
        storage or Delegated(),  # type: ignore[arg-type]
        time or clock,  # type: ignore[arg-type]
    )
    return gate, gives(signed_in, desk, "robot"), gives(signed_in, desk, "ada")


def grant_id() -> object:
    return read(gives(delegation), "id")


def failing(raised: Callable[[], Exception]) -> Callable[..., Any]:
    def fail(*_: object) -> None:
        raise raised()

    return fail


def test_no_exception_of_a_host_reaches_the_caller(
    capfd: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    count = 0
    asked: list[int] = []
    for name, raised in RAISED.items():

        def counted(raised: Callable[[], Exception] = raised) -> Exception:
            asked.append(1)
            return raised()

        fail = failing(counted)

        class Reached(Delegated):
            find = property(fail)  # type: ignore[assignment]

        class Called(Delegated):
            find = fail

        for storage in (Reached(), Called()):
            gate, robot, _ = made(storage)
            asked.clear()
            error = refuses(EntryError, gate.delegated, robot, FLOW, grant_id())
            kept_nothing(error, "delegations")
            # A part that failed isn't asked again.
            assert len(asked) == 1, name
            count += 1
        gate, robot, ada = made(time=fail)
        for call, args in (
            (gate.own, (ada, FLOW)),
            (gate.delegated, (robot, FLOW, grant_id())),
        ):
            asked.clear()
            error = refuses(EntryError, call, *args)
            kept_nothing(error, "clock")
            assert len(asked) == 1, name
            count += 1
    assert count == len(RAISED) * 4
    printed = capfd.readouterr()
    leaked = HELD in f"{printed.out}{printed.err}{caplog.text}"
    assert not leaked


def test_a_wrong_answer_is_never_looked_into() -> None:
    bob = gives(Subject, id=BOB, kind=ActorKind.USER, active=True)
    grant = gives(delegation)
    utc = "DefinitionError: clock: must give a datetime in UTC"
    answers: dict[str, object] = {
        "hostile": Hostile(),
        "delegation": (Hostile(), bob),
        "giver": (grant, Hostile()),
        # Empty isn't missing: only ``None`` says that there is none.
        "empty": (),
        "one": (grant,),
        "a secret": HELD,
    }
    for name, answer in answers.items():
        gate, robot, _ = made(Finds(answer))
        got = said(gate.delegated, robot, FLOW, grant_id())
        assert got == PAIR, name
    for name, time in (("hostile", Hostile), ("nothing", lambda: None)):
        gate, robot, ada = made(time=time)
        got = said(gate.own, ada, FLOW)
        assert got == utc, name
        got = said(gate.delegated, robot, FLOW, grant_id())
        assert got == utc, name
    gate, robot, _ = made(Finds(HELD))
    error = refuses(Exception, gate.delegated, robot, FLOW, grant_id())
    leaked = HELD in shown(error)
    assert not leaked


def test_storage_and_the_clock_are_asked_at_each_call() -> None:
    bob = gives(Subject, id=BOB, kind=ActorKind.USER, active=True)
    storage = Finds((gives(delegation), bob))
    times = [NOW]
    gate, robot, _ = made(storage, lambda: times[0])
    got = said(gate.delegated, robot, FLOW, grant_id())
    assert got == "made"
    for stored, reason in (
        (None, "UNKNOWN"),
        (
            (
                gives(
                    Delegation,
                    id=grant_id(),
                    giver_id=BOB,
                    service_id=read(robot, "subject_id"),
                    tenant_id=BOB,
                    lines=read(gives(delegation), "lines"),
                    valid_until=NOW + timedelta(minutes=1),
                    withdrawn=True,
                ),
                bob,
            ),
            "WITHDRAWN",
        ),
    ):
        storage.answer = stored
        answer = gives(gate.delegated, robot, FLOW, grant_id())
        refusal = gives(getitem, read(answer, "errors"), 0)
        got = read(read(refusal, "reason"), "name")
        same = gives(eq, got, reason)
        assert same


def test_each_abstract_part_is_left_out_once() -> None:
    names = read(Delegations, "__abstractmethods__")
    same = names == frozenset({"find"})
    assert same
    partial_class = gives(type, "Partial", (Delegations,), {})
    got = said(partial_class)
    refused = got.startswith("TypeError: ") and "'find'" in got
    assert refused, got


def test_no_text_of_a_line_may_be_empty() -> None:
    rules = {
        "doctype": "must be the key of a DocType",
        "action": "must be a name",
        "fields": "must be a frozenset of names",
    }
    count = 0
    for text, reach, part in product(("", " ", "\t"), Reach, rules):
        parts: dict[str, object] = {
            "doctype": "sample.node",
            "action": "read",
            "reach": reach,
            "fields": frozenset(),
        }
        parts[part] = frozenset({text}) if part == "fields" else text
        got = said(Line, **parts)
        assert got == f"DefinitionError: line.{part}: {rules[part]}", reach
        count += 1
    assert count == 18


def test_what_is_stored_is_judged_the_same_in_every_state() -> None:
    utc = NOW.replace(tzinfo=None)
    wrong: dict[str, tuple[object, str]] = {
        "id": ("1", "must be a UUID"),
        "giver_id": (None, "must be a UUID"),
        "service_id": (1, "must be a UUID"),
        "tenant_id": ("", "must be a UUID"),
        "lines": ((), "must be a tuple of Line, not empty"),
        "valid_until": (utc, "must be a datetime in UTC"),
    }
    good = gives(delegation)
    fields = ("id", "giver_id", "service_id", "tenant_id", "lines", "valid_until")
    stored = {name: read(good, name) for name in fields}
    count = 0
    states = product((False, True), (-timedelta(days=1), timedelta(days=1)))
    for (withdrawn, ends), (name, (value, rule)) in product(states, wrong.items()):
        parts = {
            **stored,
            "valid_until": NOW + ends,
            "withdrawn": withdrawn,
            name: value,
        }
        got = said(Delegation, **parts)
        assert got == f"DefinitionError: delegation.{name}: {rule}", withdrawn
        count += 1
    assert count == 24
