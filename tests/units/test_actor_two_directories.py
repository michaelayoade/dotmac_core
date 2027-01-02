"""K11a: one outside ID at two issuers, refused for two reasons.

Neither call gets the reason of the other, wherever they overlap. The two agree in
the outside ID and differ in why they are refused, so that a reason kept by outside
ID, or in one place, shows. As the access reviewer predicted it (DEC-050).
"""

from functools import partial
from typing import Any, override
from uuid import UUID

from fixed import gives, read
from interleaved import every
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
from dotmac_core.record import record_from


class Issuer(Verifier[str], Directory):
    """Never known at this issuer, or known by one identity that is withdrawn."""

    def __init__(self, name: str, *, known: bool) -> None:
        self.name = name
        self.known = known

    @property
    @override
    def issuer(self) -> str:
        return self.name

    @override
    def verify(self, evidence: str, now: object) -> Any:
        return record_from(
            Verified,
            whole_claims(
                issuer=self.name,
                outside_id="ada",
                proved_since=SINCE,
                valid_from=NOW,
            ),
        )

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        if not self.known:
            return ()
        identity = Identity(
            **whole_identity(
                issuer=issuer,
                outside_id=outside_id,
                subject_id=UUID(int=11),
                withdrawn=True,
            )
        )
        subject = Subject(id=UUID(int=11), kind=ActorKind.USER, active=True)
        return ((identity, subject),)

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False


def reason(desk: Entry[str]) -> object:
    errors = read(gives(desk.actor, "ada"), "errors")
    (one,) = errors  # type: ignore[misc]
    return read(read(one, "reason"), "name")


def test_each_refusal_keeps_its_own_reason() -> None:
    desks = [
        gives(Entry, host, host, lambda: NOW)
        for host in (Issuer("desk", known=False), Issuer("cards", known=True))
    ]
    never, withdrawn = (partial(reason, desk) for desk in desks)
    assert (never(), withdrawn(), never()) == ("UNKNOWN", "WITHDRAWN", "UNKNOWN")
    assert every((never, "UNKNOWN"), (withdrawn, "WITHDRAWN")) > 20
    assert every((withdrawn, "WITHDRAWN"), (never, "UNKNOWN")) > 20
