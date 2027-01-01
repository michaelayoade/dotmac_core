"""K11a and K11b: what is no ``Exception`` comes through a question to the host.

A part of the host that fails with an ``Exception`` is told as its failure. What is
no ``Exception``, such as ``KeyboardInterrupt`` or a cancellation, is not the program's
to answer: the very one raised comes through at the first asking, and nothing is asked
again. Else one interrupt would end in a sign-in or a context.
"""

from asyncio import CancelledError
from collections.abc import Callable
from datetime import datetime
from functools import partial
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read
from lets_in_access import LATER, NOW, SINCE, whole_claims, whole_identity

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.context import Delegation, Delegations, Gate, Line, Reach
from dotmac_core.record import record_from

ROBOT: Final = UUID(int=13)
GIVER: Final = UUID(int=12)
ASKED: Final = UUID(int=900)
#: For each call: the questions that it asks, in their order.
CALLS: Final = {
    "entry": ("issuer",),
    "actor": ("clock", "verify", "find", "ended"),
    "own": ("clock",),
    "delegated": ("clock", "delegation"),
}


class Stopped(BaseException):
    """One of the host's own, which is no ``Exception`` either."""


#: What is no ``Exception``: those that Python knows, and one that it doesn't.
THROWN: Final = (KeyboardInterrupt, SystemExit, GeneratorExit, CancelledError, Stopped)


class Host(Verifier[str], Directory, Delegations):
    """All right about a program; raises once, at one question."""

    def __init__(self, thrown: BaseException) -> None:
        self.thrown = thrown
        self.at = ""
        self.asked: list[str] = []

    def meet(self, question: str) -> None:
        self.asked.append(question)
        if question == self.at:
            self.at = ""
            raise self.thrown

    @property
    @override
    def issuer(self) -> str:
        self.meet("issuer")
        return "badges"

    def clock(self) -> datetime:
        self.meet("clock")
        return NOW

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        self.meet("verify")
        return record_from(
            Verified,
            whole_claims(
                kind=ActorKind.SERVICE,
                proved_since=SINCE,
                valid_from=SINCE,
                valid_until=LATER,
            ),
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.meet("ended")
        return False

    @override
    def find(self, *asked: object) -> Any:
        # The directory is asked two things, the storage one.
        if len(asked) == 1:
            self.meet("delegation")
            line = Line(
                doctype="a.b", action="edit", reach=Reach.ALL, fields=frozenset({"x"})
            )
            made = Delegation(
                id=ASKED,
                giver_id=GIVER,
                service_id=ROBOT,
                tenant_id=UUID(int=70),
                lines=(line,),
                valid_until=LATER,
                withdrawn=False,
            )
            return made, Subject(id=GIVER, kind=ActorKind.USER, active=True)
        self.meet("find")
        issuer, outside_id = asked
        identity = Identity(
            **whole_identity(issuer=issuer, outside_id=outside_id, subject_id=ROBOT)
        )
        return ((identity, Subject(id=ROBOT, kind=ActorKind.SERVICE, active=True)),)


def came(call: Callable[[], object], thrown: BaseException) -> str:
    try:
        call()
    except BaseException as raised:  # noqa: BLE001  # compared below
        if raised is thrown:
            return "what the host raised"
        return f"{type(raised).__name__}: {raised}"
    return "an answer"


@pytest.mark.parametrize("raised", THROWN)
@pytest.mark.parametrize(
    ("call", "question"),
    [(call, question) for call, asked in CALLS.items() for question in asked],
)
def test_it_comes_through_and_nothing_is_asked_again(
    call: str, question: str, raised: type[BaseException]
) -> None:
    host = Host(raised())
    desk = gives(Entry, host, host, host.clock)
    actor = read(gives(desk.actor, "badge"), "value")
    gate = gives(Gate, (desk,), host, host.clock)
    calls: dict[str, Callable[[], object]] = {
        "entry": partial(Entry, host, host, host.clock),
        "actor": partial(desk.actor, "badge"),
        "own": partial(gate.own, actor, UUID(int=1)),  # type: ignore[arg-type]
        "delegated": partial(gate.delegated, actor, UUID(int=2), ASKED),  # type: ignore[arg-type]
    }
    host.asked.clear()
    host.at = question
    assert came(calls[call], host.thrown) == "what the host raised"
    assert tuple(host.asked) == CALLS[call][: CALLS[call].index(question) + 1]
    host.asked.clear()
    assert came(calls[call], host.thrown) == "an answer"
    assert tuple(host.asked) == CALLS[call]
