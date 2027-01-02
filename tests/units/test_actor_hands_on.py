"""K11a: a host whose ``ended`` only hands on to the base has answered nothing.

Step 7b takes exactly a ``bool``. The base of ``Directory`` answers none, so nobody
said whether the session was ended, and nobody signs in. As the access reviewer
predicted it before this file (DEC-050).
"""

from functools import partial
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read
from lets_in_access import NOW, SINCE, whole_claims, whole_identity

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

WHO: Final = UUID(int=11)
#: The base has no body of its own to answer with; either refusal of the paper is one.
NO_ANSWER: Final = (
    ("raised", "DefinitionError", "directory: must answer ended with a bool"),
    ("raised", "EntryError", "directory: gave no answer"),
)


class Knows(Verifier[str], Directory):
    """All right about Ada or a program, and notes what the directory is asked."""

    def __init__(self, kind: ActorKind) -> None:
        self.kind = kind
        self.asked: list[str] = []

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: object) -> Any:
        return record_from(
            Verified,
            whole_claims(kind=self.kind, proved_since=SINCE, valid_from=NOW),
        )

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        self.asked.append("find")
        identity = Identity(**whole_identity(outside_id=outside_id, subject_id=WHO))
        return ((identity, Subject(id=WHO, kind=self.kind, active=True)),)


class HandsOn(Knows):
    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.asked.append("ended")
        return super().ended(issuer, evidence_id)  # type: ignore[safe-super]


class Says(Knows):
    """A base of the host's own, which does answer."""

    said = False

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.asked.append("ended")
        return self.said


class HandsOnToItsOwn(Says):
    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return super().ended(issuer, evidence_id)


def signed(desk: Entry[str]) -> tuple[object, ...]:
    call = partial(desk.actor, "ada")
    try:
        answer = call()
    except Exception as raised:  # noqa: BLE001  # compared as a whole
        return ("raised", type(raised).__name__, str(raised))
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return ("refused", read(read(one, "reason"), "name"))
    return ("actor", read(read(answer, "value"), "subject_id"))


@pytest.mark.parametrize("kind", [ActorKind.USER, ActorKind.SERVICE])
def test_a_host_that_hands_on_to_the_base_signs_nobody_in(kind: ActorKind) -> None:
    host = HandsOn(kind)
    desk = gives(Entry, host, host, lambda: NOW)
    for _ in range(2):
        host.asked.clear()
        answer = signed(desk)
        assert answer in NO_ANSWER
        assert host.asked == ["find", "ended"]


@pytest.mark.parametrize("kind", [ActorKind.USER, ActorKind.SERVICE])
def test_a_host_that_hands_on_to_an_answer_is_believed(kind: ActorKind) -> None:
    host = HandsOnToItsOwn(kind)
    desk = gives(Entry, host, host, lambda: NOW)
    assert signed(desk) == ("actor", WHO)
    host.said = True
    host.asked.clear()
    assert signed(desk) == ("refused", "ENDED")
    assert host.asked == ["find", "ended"]
