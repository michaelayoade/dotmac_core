"""K11b: a stored delegation that names a person as its service.

Storage holds a mistake that step 2 can't see: giver and service are two people. So
the kind of who asks is all that keeps that person out, and no call beside theirs
may change the answer to it. As the access reviewer predicted it (DEC-050).
"""

from functools import partial
from typing import Any, Final, override
from uuid import UUID

from fixed import gives, read
from interleaved import every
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
from dotmac_core.fields import Rejected
from dotmac_core.record import record_from

ADA: Final = UUID(int=11)
EVE: Final = UUID(int=12)
ROBOT: Final = UUID(int=13)
BOB: Final = UUID(int=14)
#: The delegation that names Ada, and the one that names the program.
TO_ADA: Final = UUID(int=901)
TO_ROBOT: Final = UUID(int=902)
PEOPLE: Final = {"ada": (ADA, ActorKind.USER), "robot": (ROBOT, ActorKind.SERVICE)}


class Host(Verifier[str], Directory, Delegations):
    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(self, evidence: str, now: object) -> Any:
        return record_from(
            Verified,
            whole_claims(
                outside_id=evidence,
                kind=PEOPLE[evidence][1],
                proved_since=SINCE,
                valid_from=SINCE,
                valid_until=LATER,
            ),
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, *asked: object) -> Any:
        # The directory is asked two things, the storage one.
        if len(asked) == 1:
            (wanted,) = asked
            giver, service = (EVE, ADA) if wanted == TO_ADA else (BOB, ROBOT)
            line = Line(
                doctype="a.b", action="edit", reach=Reach.ALL, fields=frozenset({"x"})
            )
            made = Delegation(
                id=wanted,  # type: ignore[arg-type]
                giver_id=giver,
                service_id=service,
                tenant_id=UUID(int=70),
                lines=(line,),
                valid_until=LATER,
                withdrawn=False,
            )
            return made, Subject(id=giver, kind=ActorKind.USER, active=True)
        issuer, outside_id = asked
        who, kind = PEOPLE[str(outside_id)]
        identity = Identity(
            **whole_identity(issuer=issuer, outside_id=outside_id, subject_id=who)
        )
        return ((identity, Subject(id=who, kind=kind, active=True)),)


def asked(gate: Gate, actor: object, wanted: UUID) -> tuple[object, ...]:
    answer = gives(gate.delegated, actor, BOB, wanted)  # type: ignore[arg-type]
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return ("refused", read(read(one, "reason"), "name"))
    context = read(answer, "value")
    held = read(context, "delegation")
    return (
        "context",
        read(context, "actor") is actor,
        read(context, "correlation_id"),
        read(held, "id"),
        gives(gate.made, context),
    )


def test_a_person_that_a_delegation_names_gets_no_context() -> None:
    host = Host()
    entry = gives(Entry, host, host, lambda: NOW)
    ada, robot = (read(gives(entry.actor, name), "value") for name in PEOPLE)
    gate = gives(Gate, (entry,), host, lambda: NOW)
    person = partial(asked, gate, ada, TO_ADA)
    program = partial(asked, gate, robot, TO_ROBOT)
    refused = ("refused", "OTHER_SERVICE")
    context = ("context", True, BOB, TO_ROBOT, True)
    assert (person(), program(), person()) == (refused, context, refused)
    assert every((person, refused), (program, context)) > 20
    assert every((program, context), (person, refused)) > 20
