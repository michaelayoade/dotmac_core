"""K11a: two sign-ins halfway at once at one entry, each with its own moment.

The first caller reads the clock and waits inside a question to the host, the second
reads a later moment and waits inside the same question. Then the two end, the first
before the second or the other way round. Each is answered by its own moment. The
cases and their answers are the access reviewer's, written before this file (DEC-050).
"""

import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read
from lets_in_access import whole_claims, whole_identity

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

#: The moments of the first caller and of the second one.
N1: Final = datetime(2026, 1, 1, 12, 0, 0, 500_000, tzinfo=timezone.utc)  # noqa: UP017
N2: Final = N1 + timedelta(minutes=10)
HOUR: Final = timedelta(hours=1)
WHO: Final = UUID(int=11)
#: For each case: what the evidence of each caller says otherwise than right.
CASES: Final[dict[str, tuple[dict[str, object], dict[str, object] | None]]] = {
    "ends at the second moment": ({"valid_until": N2}, None),
    "begins at the second moment": ({"valid_from": N2}, None),
    "proved at the second moment": ({"proved_since": N2}, None),
    "one begins and one ends": ({"valid_from": N2}, {"valid_until": N2}),
}
#: For each case: the answer to each caller, None for an actor.
ANSWERS: Final = {
    "ends at the second moment": (None, "EXPIRED"),
    "begins at the second moment": ("NOT_YET_VALID", None),
    "proved at the second moment": ("NOT_YET_VALID", None),
    "one begins and one ends": ("NOT_YET_VALID", "EXPIRED"),
}
QUESTIONS: Final = ("clock", "verify", "find", "ended")
CALLERS: Final = ("first", "second")
PATIENCE: Final = 60


class Host(Verifier[str], Directory):
    """One verifier, directory and clock, where each caller can be made to wait.

    A caller is known by its thread, not by the evidence, which may be the same.
    """

    def __init__(self, question: str, kind: ActorKind, found: dict[str, Any]) -> None:
        self.question = question
        self.kind = kind
        self.found = found
        self.asked: dict[str, list[tuple[object, ...]]] = {one: [] for one in CALLERS}
        self.waits: set[str] = set()
        self.stopped = {one: threading.Event() for one in CALLERS}
        self.go = {one: threading.Event() for one in CALLERS}
        self.late: list[str] = []

    def meet(self, *asked: object) -> None:
        caller = threading.current_thread().name
        self.asked[caller].append(asked)
        if asked[0] == self.question and caller not in self.waits:
            self.waits.add(caller)
            self.stopped[caller].set()
            if not self.go[caller].wait(PATIENCE):
                self.late.append(caller)

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    def clock(self) -> datetime:
        # Chosen before the wait: a caller has the moment at which it asked.
        moment = N1 if threading.current_thread().name == "first" else N2
        self.meet("clock")
        return moment

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        self.meet("verify", evidence, now)
        return record_from(Verified, self.found[evidence])

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        self.meet("find", issuer, outside_id)
        identity = Identity(**whole_identity(outside_id=outside_id, subject_id=WHO))
        return ((identity, Subject(id=WHO, kind=self.kind, active=True)),)

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.meet("ended", issuer, evidence_id)
        return False


def signed(desk: Entry[str], evidence: str) -> tuple[object, ...]:
    """Sign in, and give the answer as plain things, each part of the actor."""
    answer = gives(desk.actor, evidence)
    if gives(type, answer) is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return ("refused", read(read(one, "reason"), "name"))
    actor = read(answer, "value")
    names = ("subject_id", "kind", "identity_id", "evidence_id", "valid_until")
    return (
        "actor",
        *(read(actor, name) for name in names),
        gives(desk.made, actor),
    )


@pytest.mark.parametrize("kind", [ActorKind.USER, ActorKind.SERVICE])
@pytest.mark.parametrize("order", [CALLERS, CALLERS[::-1]], ids=["crossed", "nested"])
@pytest.mark.parametrize("question", QUESTIONS)
@pytest.mark.parametrize("case", list(CASES))
def test_two_sign_ins_halfway_at_once(
    case: str, question: str, order: tuple[str, str], kind: ActorKind
) -> None:
    first, second = CASES[case]
    # Where the second caller has no words of its own, both show the same evidence.
    evidence = ("badge", "badge" if second is None else "other badge")
    otherwise = {"badge": first}
    if second is not None:
        otherwise["other badge"] = second
    found = {
        name: whole_claims(
            **{
                "kind": kind,
                "evidence_id": f"session of {name}",
                "proved_since": N1 - HOUR,
                "valid_from": N1 - HOUR,
                "valid_until": N2 + HOUR,
                **other,
            }
        )
        for name, other in otherwise.items()
    }
    host = Host(question, kind, found)
    desk = gives(Entry, host, host, host.clock)
    answers: dict[str, object] = {}

    def call(caller: str, shown: str) -> None:
        try:
            answers[caller] = signed(desk, shown)
        except BaseException as raised:  # noqa: BLE001  # compared below
            answers[caller] = ("raised", type(raised).__name__, str(raised))
        finally:
            host.stopped[caller].set()

    threads = {
        caller: threading.Thread(
            target=call, args=(caller, shown), name=caller, daemon=True
        )
        for caller, shown in zip(CALLERS, evidence, strict=True)
    }
    waiting: set[str] = set()
    # One after the other, so that the first has its moment before the second asks.
    for caller in CALLERS:
        threads[caller].start()
        assert host.stopped[caller].wait(PATIENCE), caller
        if caller in host.waits and caller not in answers:
            waiting.add(caller)
    for caller in order:
        host.go[caller].set()
        threads[caller].join(PATIENCE)
        assert not threads[caller].is_alive(), caller
    assert host.late == []

    expected: dict[str, object] = {}
    asked: dict[str, list[tuple[object, ...]]] = {}
    reach: set[str] = set()
    for caller, shown, moment, reason in zip(
        CALLERS, evidence, (N1, N2), ANSWERS[case], strict=True
    ):
        asked[caller] = [("clock",), ("verify", shown, moment)]
        if reason is None:
            asked[caller] += [
                ("find", "badges", "ada"),
                ("ended", "badges", f"session of {shown}"),
            ]
            ends = found[shown]["valid_until"]
            name = f"session of {shown}"
            expected[caller] = ("actor", WHO, kind, UUID(int=200), name, ends, True)
        else:
            expected[caller] = ("refused", reason)
        # Who is refused by what the evidence says never comes to the directory.
        if reason is None or question in ("clock", "verify"):
            reach.add(caller)
    assert (answers, host.asked) == (expected, asked)
    # Both really waited at once, wherever both come to the question.
    assert waiting == reach
