"""K11a and K11b: every question to the host is asked with exactly what it should be.

Each text stands once as the issuer, the outside ID, the evidence ID and the
evidence, with three others in the other places, so that a neighbour's is seen. The
texts are such that any rewriting changes one of them: capitals, an accent composed
or not, a blank or a slash before, after or twice, a cut at the longest.
"""

import itertools
from datetime import UTC, datetime, timedelta
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read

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
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

#: Not on a whole second or millisecond.
NOW: Final = datetime(2026, 1, 1, 12, 0, 0, 123_457, tzinfo=UTC)
HOUR: Final = timedelta(hours=1)
LONGEST: Final = 512

TEXTS: Final = (
    "dEsk-One",
    "d\u00e9sk",
    "de\u0301sk",
    "\u212bngstr\u00f6m \ufb01 \uff44\u00df",
    " before",
    "after ",
    "two  blanks",
    "after/",
    "/before",
    "two//slashes/",
    "https://www.Example.invalid:443/A%20b?c=D#e",
    "ends.",
    "with-dash_and+plus@sign",
    '"quoted"',
    "007",
    "A" * (LONGEST - 1) + "z",
)

type Question = tuple[object, ...]


class Host(Verifier[str], Directory, Delegations):
    """Writes down every question with all that it is asked with."""

    def __init__(
        self,
        texts: tuple[str, str, str],
        kind: ActorKind,
        *,
        stop: str = "",
    ) -> None:
        self.named, self.outside, self.proof = texts
        self.kind = kind
        self.stop = stop
        self.asked: list[Question] = []

    @property
    @override
    def issuer(self) -> str:
        return self.named

    def clock(self, *given: object) -> datetime:
        self.asked.append(("clock", *given))
        return NOW

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        self.asked.append(("verify", evidence, now))
        if self.stop == "refused":
            return Rejected((ValueError(),))
        claims = {
            "issuer": self.named,
            "outside_id": self.outside,
            "kind": self.kind,
            "evidence_id": self.proof,
            "proved_since": NOW - HOUR,
            "valid_from": NOW - HOUR,
            "valid_until": NOW + HOUR,
        }
        return record_from(Verified, claims)

    @override
    def find(self, *given: object) -> Any:
        """Answer both ``Directory.find`` and ``Delegations.find``."""
        self.asked.append(("find", *given))
        if len(given) == 1:
            line = Line(
                doctype="sample.node",
                action="edit",
                reach=Reach.ALL,
                fields=frozenset(),
            )
            delegation = Delegation(
                id=given[0],  # type: ignore[arg-type]
                giver_id=UUID(int=1),
                service_id=UUID(int=3),
                tenant_id=UUID(int=4),
                lines=(line,),
                valid_until=NOW + HOUR,
                withdrawn=False,
            )
            return delegation, Subject(id=UUID(int=1), kind=ActorKind.USER, active=True)
        if self.stop == "unknown":
            return ()
        identity = Identity(
            id=UUID(int=2),
            issuer=self.named,
            outside_id=self.outside,
            subject_id=UUID(int=3),
            needs_proof_after=None,
            withdrawn=False,
        )
        return ((identity, Subject(id=UUID(int=3), kind=self.kind, active=True)),)

    @override
    def ended(self, *given: object) -> bool:
        self.asked.append(("ended", *given))
        return self.stop == "ended"


def four(at: int) -> tuple[tuple[str, str, str], str]:
    """Give four texts in the four places, the one at ``at`` first in turn."""
    places = [TEXTS[(at + step * 3) % len(TEXTS)] for step in range(4)]
    return (places[0], places[1], places[2]), places[3]


def test_the_texts_are_apart() -> None:
    for at in range(len(TEXTS)):
        texts, evidence = four(at)
        assert len({*texts, evidence}) == len(("issuer", "outside", "id", "evidence"))


@pytest.mark.parametrize("kind", ActorKind)
@pytest.mark.parametrize("at", range(len(TEXTS)))
def test_the_questions_of_a_sign_in(at: int, kind: ActorKind) -> None:
    texts, evidence = four(at)
    named, outside, proof = texts
    whole: list[Question] = [
        ("clock",),
        ("verify", evidence, NOW),
        ("find", named, outside),
        ("ended", named, proof),
    ]
    # Each place where the answer can stop: what was asked before it is the same.
    for stop, count, made in itertools.chain(
        (("", 4, True),), (("refused", 2, False), ("unknown", 3, False))
    ):
        host = Host(texts, kind, stop=stop)
        desk = gives(Entry, host, host, host.clock)
        for _ in range(2):
            host.asked.clear()
            answer = gives(desk.actor, evidence)
            kind_of = gives(type, answer)
            assert (kind_of is Accepted) is made, stop
            assert host.asked == whole[:count], stop
            shown = host.asked[1:2]
            assert all(question[1] is evidence for question in shown), stop
            forms = [type(part) for question in host.asked[2:] for part in question[1:]]
            assert all(form is str for form in forms), stop
    host = Host(texts, kind, stop="ended")
    desk = gives(Entry, host, host, host.clock)
    gives(desk.actor, evidence)
    assert host.asked == whole


#: IDs that differ only at their start or their end, or look alike when cut.
IDS: Final = (
    UUID(int=0),
    UUID(int=(1 << 127) + 5),
    UUID(int=5),
    UUID("0123abcd-4567-89ef-0123-456789abcdef"),
    UUID(int=(1 << 128) - 1),
)


@pytest.mark.parametrize("at", range(len(IDS)))
def test_the_questions_of_a_gate(at: int) -> None:
    asked_for, flow = IDS[at], IDS[(at + 1) % len(IDS)]
    texts, evidence = four(at)
    host = Host(texts, ActorKind.SERVICE)
    desk = gives(Entry, host, host, host.clock)
    actor = read(gives(desk.actor, evidence), "value")
    gate = gives(Gate, (desk,), host, host.clock)
    for _ in range(2):
        host.asked.clear()
        gives(gate.own, actor, flow)
        assert host.asked == [("clock",)]
        host.asked.clear()
        answer = gives(gate.delegated, actor, flow, asked_for)
        kind = gives(type, answer)
        assert kind is Accepted
        assert host.asked == [("clock",), ("find", asked_for)]
        assert host.asked[1][1] is asked_for
