"""One host and one walk over all ordered pairs of calls, for K11a and K11b.

A call is what the host holds while it runs, and its whole right answer. A list of
calls is run three ways: each alone, with what the host was asked; each right after
each, in one row at the same entry or gate; and each while the host is asked for
another, without threads. A call that a mistake lets through by what another call
left behind shows in the second or third.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Any, Final, override
from uuid import UUID

from fixed import gives, read, said

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.context import (
    Context,
    Delegation,
    Delegations,
    Gate,
    Line,
    Reach,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

#: Not on a whole second, so that cutting to seconds shows.
NOW: Final = datetime(2026, 1, 1, 12, 0, 0, 500_000, tzinfo=UTC)
TICK: Final = timedelta(microseconds=1)
HOUR: Final = timedelta(hours=1)
PROOF: Final = NOW - 3 * HOUR
START: Final = NOW - 2 * HOUR
END: Final = NOW + 2 * HOUR
MOMENT: Final = NOW - 4 * HOUR
#: An accent in both, for the two ways to compose it.
ISSUER: Final = "d\u00e9sk"
OUTSIDE: Final = "ad\u00e9"


def uid(number: int) -> UUID:
    return UUID(int=number)


#: Two that differ only at their start.
HIGH: Final = 1 << 124
A1, A2, B1, B2, B7, B8, B9 = map(uid, (0xA1, 0xA2, 0xB1, 0xB2, 0xB7, 0xB8, 0xB9))
C1, C2, C8, C9 = map(uid, (0xC1, 0xC2, 0xC8, 0xC9))
E1, E2, F1, F2, F3 = map(uid, (0xE1, 0xE2, 0xF1, 0xF2, 0xF3))
T71, T72 = uid(0x71), uid(0x72)

type Answer = tuple[object, ...]
type Parts = Mapping[str, object]
type Spec = tuple[Parts, Parts]


@dataclass
class Frame:
    """What one call asked and was given, and what runs while it is asked."""

    at: int = -1
    meanwhile: Callable[[], object] | None = None
    asked: list[Answer] = field(default_factory=list)
    given: list[object] = field(default_factory=list)


class Stage:
    def __init__(self) -> None:
        self.frames = [Frame()]

    def asked(self, *question: object) -> Frame:
        """Note a question, and let another call run whole before it is answered."""
        frame = self.frames[-1]
        frame.asked.append(question)
        other = frame.meanwhile
        if other is not None and frame.at == len(frame.asked) - 1:
            frame.meanwhile = None
            other()
        return frame


def claims(kind: ActorKind = ActorKind.USER, **other: object) -> dict[str, object]:
    return {
        "issuer": ISSUER,
        "outside_id": OUTSIDE,
        "kind": kind,
        "evidence_id": "s-1",
        "proved_since": PROOF,
        "valid_from": START,
        "valid_until": END,
        **other,
    }


def pair(
    kind: ActorKind = ActorKind.USER,
    *,
    number: UUID = B1,
    names: UUID = A1,
    told: UUID | None = None,
    active: object = True,
    **other: object,
) -> Spec:
    """One identity with the subject beside it; ``told`` if that is another one."""
    identity = {
        "id": number,
        "issuer": ISSUER,
        "outside_id": OUTSIDE,
        "subject_id": names,
        "needs_proof_after": MOMENT,
        "withdrawn": False,
        **other,
    }
    subject_id = names if told is None else told
    return identity, {"id": subject_id, "kind": kind, "active": active}


@dataclass(frozen=True)
class Scene:
    """What the host of an entry holds while a call runs."""

    now: object = NOW
    claims: Parts | None = field(default_factory=claims)
    #: What is shown to the entry; ``claims`` are what the verifier reads in it.
    evidence: str | None = "badge"
    pairs: tuple[Spec, ...] = field(default_factory=lambda: (pair(),))
    ended: object = False
    #: The parts that raise, and wrong forms of the answers, by name.
    raising: str = ""
    verified: str = ""
    found: str = ""
    #: The moments that the clock gives after the first one.
    later: list[object] = field(default_factory=list)


class Like:
    """Looks like what is asked for, and is none."""

    def __init__(self, of: object) -> None:
        self.of = of

    def __getattr__(self, name: str) -> object:
        return getattr(self.of, name)


class OtherTuple(tuple[object, ...]):
    __slots__ = ()


class OtherIdentity(Identity):  # type: ignore[misc]
    pass


class OtherSubject(Subject):  # type: ignore[misc]
    pass


class Host(Verifier[str], Directory):
    def __init__(
        self,
        stage: Stage,
        number: int = 1,
        issuer: object = ISSUER,
        scene: Scene | None = None,
    ) -> None:
        self.stage = stage
        self.number = number
        self.name = issuer
        self.scene = Scene() if scene is None else scene
        self.clocked = 0
        #: What each evidence of another call says, by itself.
        self.badges: dict[str, Parts | None] = {}

    @property
    @override
    def issuer(self) -> str:
        return self.name  # type: ignore[return-value]

    def clock(self) -> datetime:
        self.stage.asked("now", self.number)
        if "now" in self.scene.raising:
            raise RuntimeError
        if self.scene.later:
            self.clocked += 1
            if self.clocked > 1:
                return self.scene.later[0]  # type: ignore[return-value]
        return self.scene.now  # type: ignore[return-value]

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        self.stage.asked("verify", self.number, evidence, now)
        scene = self.scene
        if "verify" in scene.raising:
            raise RuntimeError
        said_so = scene.claims if evidence == scene.evidence else self.badges[evidence]
        if said_so is None:
            return Rejected((ValueError(),))
        answer = record_from(Verified, dict(said_so))
        if not scene.verified:
            return answer
        kind = type("Kind", (Accepted,), {})
        return {
            "bare": answer.value,  # type: ignore[union-attr]
            "text": "yes",
            "none": None,
            "true": True,
            "accepted text": Accepted("yes"),
            "accepted like": Accepted(Like(answer.value)),  # type: ignore[union-attr]
            "kind of accepted": kind(answer.value),  # type: ignore[union-attr]
            "accepted none": Accepted(None),
        }[scene.verified]

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        self.stage.asked("find", self.number, issuer, outside_id)
        scene = self.scene
        if "find" in scene.raising:
            raise RuntimeError
        made = tuple(
            (Identity(**one), Subject(**two))  # type: ignore[arg-type]
            for one, two in scene.pairs
        )
        if not scene.found:
            return made
        ((identity, subject),) = made
        one, two = scene.pairs[0]
        other = OtherIdentity(**one)  # type: ignore[arg-type]
        beside = OtherSubject(**two)  # type: ignore[arg-type]
        return {
            "kind of Identity": ((other, subject),),
            "kind of Subject": ((identity, beside),),
            "like an Identity": ((Like(identity), subject),),
            "like a Subject": ((identity, Like(subject)),),
            "list": [(identity, subject)],
            "kind of tuple": OtherTuple(((identity, subject),)),
            "none": None,
            "a pair bare": (identity, subject),
            "then none": ((identity, subject), None),
            "none first": (None, (identity, subject)),
            "of three": ((identity, subject, subject),),
            "as a list": ([identity, subject],),
            "turned": ((subject, identity),),
            "of one": ((identity,),),
            "no identity": ((None, subject),),
            "no subject": ((identity, None),),
        }[scene.found]

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.stage.asked("ended", self.number, issuer, evidence_id)
        if "ended" in self.scene.raising:
            raise RuntimeError
        return self.scene.ended  # type: ignore[return-value]


@dataclass(frozen=True)
class Stored:
    """What the host of a gate holds while a call runs."""

    now: object = NOW
    #: The delegation and the subject of its giver; ``None``: nothing stored.
    held: tuple[Parts, Parts] | None = None
    #: A storage that answers by the ID asked for; else ``held`` answers every one.
    by_id: Mapping[UUID, tuple[Parts, Parts]] | None = None
    raising: str = ""
    found: str = ""
    later: list[object] = field(default_factory=list)


def line(**other: object) -> dict[str, object]:
    return {
        "doctype": "sample.node",
        "action": "edit",
        "reach": Reach.ALL,
        "fields": frozenset({"name"}),
        **other,
    }


def held(
    *,
    giver: Mapping[str, object] | None = None,
    **other: object,
) -> tuple[Parts, Parts]:
    """Keep a delegation of the program, and the subject beside it."""
    delegation: dict[str, object] = {
        "id": F1,
        "giver_id": A1,
        "service_id": C1,
        "tenant_id": T71,
        "lines": (),
        "valid_until": NOW + 3 * HOUR,
        "withdrawn": False,
        **other,
    }
    beside = {"id": A1, "kind": ActorKind.USER, "active": True, **(giver or {})}
    return delegation, beside


class OtherDelegation(Delegation):  # type: ignore[misc]
    pass


class Vault(Delegations):
    def __init__(
        self, stage: Stage, number: int = 1, scene: Stored | None = None
    ) -> None:
        self.stage = stage
        self.number = number
        self.scene = Stored(held=held()) if scene is None else scene
        self.clocked = 0

    def clock(self) -> datetime:
        self.stage.asked("gate now", self.number)
        if "now" in self.scene.raising:
            raise RuntimeError
        if self.scene.later:
            self.clocked += 1
            if self.clocked > 1:
                return self.scene.later[0]  # type: ignore[return-value]
        return self.scene.now  # type: ignore[return-value]

    @override
    def find(self, delegation_id: UUID) -> Any:
        frame = self.stage.asked("delegation", self.number, delegation_id)
        scene = self.scene
        if "find" in scene.raising:
            raise RuntimeError
        found = scene.held
        if scene.by_id is not None:
            found = scene.by_id.get(delegation_id)
        if found is None:
            return None
        parts, beside = found
        lines = parts["lines"] or (Line(**line()),)  # type: ignore[arg-type]
        made = Delegation(**{**parts, "lines": lines})  # type: ignore[arg-type]
        giver = Subject(**beside)  # type: ignore[arg-type]
        frame.given.append(made)
        if not scene.found:
            return made, giver
        other = OtherDelegation(**{**parts, "lines": lines})  # type: ignore[arg-type]
        return {
            "list": [made, giver],
            "kind of tuple": OtherTuple((made, giver)),
            "alone": made,
            "turned": (giver, made),
            "three": (made, giver, giver),
            "one": (made,),
            "false": False,
            "empty": (),
            "no giver": (made, None),
            "like a Delegation": (Like(made), giver),
            "like a Subject": (made, Like(giver)),
            "kind of Delegation": (other, giver),
            "kind of Subject": (made, OtherSubject(**beside)),  # type: ignore[arg-type]
        }[scene.found]


@dataclass(frozen=True)
class Call:
    """One call: what its host holds, how it is made, and its whole right answer."""

    name: str
    #: Each object of the host with what it holds while this call runs.
    holds: tuple[tuple[Any, object], ...]
    ask: Callable[[Frame], Answer]
    right: Answer
    #: What the host is asked, in order, when the call runs alone.
    asked: tuple[Answer, ...]


def run(
    stage: Stage,
    call: Call,
    at: int = -1,
    meanwhile: Callable[[], object] | None = None,
) -> tuple[Answer, Frame]:
    before = [(one, one.scene, one.clocked) for one, _ in call.holds]
    for one, scene in call.holds:
        one.scene, one.clocked = scene, 0
    frame = Frame(at, meanwhile)
    stage.frames.append(frame)
    got = call.ask(frame)
    stage.frames.pop()
    for one, scene, clocked in before:
        one.scene, one.clocked = scene, clocked
    return got, frame


def alone(stage: Stage, calls: list[Call]) -> None:
    for call in calls:
        got, frame = run(stage, call)
        assert (got, tuple(frame.asked)) == (call.right, call.asked), call.name


def in_a_row(stage: Stage, calls: list[Call]) -> None:
    """Each call right after each, itself too: one row of n times n and one."""
    order: list[int] = []
    for first in range(len(calls)):
        order.append(first)
        for second in range(first + 1, len(calls)):
            order += (first, second)
    order.append(0)
    before = ""
    for number in order:
        call = calls[number]
        got, _ = run(stage, call)
        assert got == call.right, (before, call.name)
        before = call.name


def meanwhile(stage: Stage, calls: list[Call]) -> None:
    """Each call while the host is asked for each question of each other one."""
    other: list[Answer] = []

    def second(call: Call) -> None:
        other.append(run(stage, call)[0])

    for first in calls:
        for at in range(len(first.asked)):
            for one in calls:
                other.clear()
                got, _ = run(stage, first, at, partial(second, one))
                right = (first.right, [one.right])
                assert (got, other) == right, (first.name, at, one.name)


def every_way(stage: Stage, calls: list[Call], *, changing: bool = False) -> None:
    """Run the three ways; ``changing``: the calls change what is stored."""
    alone(stage, calls)
    in_a_row(stage, calls)
    if not changing:
        meanwhile(stage, calls)


def answered(ask: Callable[[], object]) -> tuple[str, object]:
    """Make the call: ``made`` and its answer, or what it raised."""
    kept: list[object] = []

    def keep() -> None:
        kept.append(ask())

    words = said(keep)
    return words, kept[0] if kept else None


def reason_of(answer: object) -> tuple[object, ...]:
    errors = read(answer, "errors")
    (one,) = errors  # type: ignore[misc]
    return (gives(type, one), read(read(one, "reason"), "name"))


def signed(desk: Entry[str], evidence: str | None, frame: Frame) -> Answer:
    """Sign in, and give every part of the answer."""
    del frame
    words, answer = answered(partial(desk.actor, evidence))
    if words != "made":
        return (words,)
    if gives(type, answer) is Rejected:
        kind, reason = reason_of(answer)
        return ("no", read(kind, "__name__"), reason)
    exact = gives(type, answer) is Accepted
    actor = read(answer, "value")
    return (
        "actor",
        exact and gives(type, actor) is Actor,
        read(read(actor, "subject_id"), "int"),
        read(read(actor, "kind"), "name"),
        read(read(actor, "identity_id"), "int"),
        read(actor, "evidence_id"),
        read(actor, "valid_until"),
        gives(desk.made, actor),
    )


def actor_is(
    subject: UUID = A1,
    kind: ActorKind = ActorKind.USER,
    identity: UUID = B1,
    evidence_id: str = "s-1",
    until: datetime = END,
) -> Answer:
    return (
        "actor",
        True,
        subject.int,
        kind.name,
        identity.int,
        evidence_id,
        until,
        True,
    )


def no(reason: str) -> Answer:
    return ("no", "NotSignedIn", reason)


#: How many questions are asked before each reason is known (K11a, "Who acts").
QUESTIONS: Final = {
    "MISSING": 1,
    "REFUSED": 2,
    "WRONG_ISSUER": 2,
    "NOT_YET_VALID": 2,
    "EXPIRED": 2,
    "UNKNOWN": 3,
    "WITHDRAWN": 3,
    "TOO_OLD": 3,
    "ENDED": 4,
    "INACTIVE": 4,
    "OTHER_KIND": 4,
}


def sign_in(
    name: str,
    host: Host,
    desk: Entry[str],
    right: Answer,
    **changes: object,
) -> Call:
    """One sign-in at ``desk``, whose host holds its scene with ``changes``.

    ``parts``: the verifier, directory and clock of the desk, if not all ``host``.
    ``asks``: how many questions are asked, if the answer doesn't say.
    """
    parts: Any = changes.pop("parts", (host, host, host))
    verifier, directory, clock = parts
    asks: Any = changes.pop("asks", None)
    scene = replace(verifier.scene, **changes)  # type: ignore[arg-type]
    evidence = scene.evidence
    if evidence is not None:
        verifier.badges.setdefault(evidence, scene.claims)
    found = scene.claims or {}
    issuer, outside = found.get("issuer"), found.get("outside_id")
    # The clock is asked first, and what the verifier gets is what it said.
    moment = replace(clock.scene, **changes).now  # type: ignore[arg-type]
    questions: tuple[Answer, ...] = (
        ("now", clock.number),
        ("verify", verifier.number, evidence, moment),
        ("find", directory.number, issuer, outside),
        ("ended", directory.number, issuer, found.get("evidence_id")),
    )
    if asks is None:
        asks = 4 if right[0] == "actor" else QUESTIONS[str(right[2])]
    holds = ((verifier, scene),)
    for other in (directory, clock):
        if all(other is not one for one, _ in holds):
            mine = replace(other.scene, **changes)  # type: ignore[arg-type]
            holds = (*holds, (other, mine))
    ask = partial(signed, desk, evidence)
    return Call(name, holds, ask, right, questions[:asks])


def entry(host: Host, directory: Directory | None = None) -> Entry[str]:
    return gives(Entry, host, host if directory is None else directory, host.clock)


def context(
    gate: Gate, actor: object, ask: Callable[[], object], frame: Frame
) -> Answer:
    """Make the call, and give every part of the answer, the very objects too."""
    words, answer = answered(ask)
    if words != "made":
        return (words,)
    if gives(type, answer) is Rejected:
        kind, reason = reason_of(answer)
        return ("no", read(kind, "__name__"), reason)
    exact = gives(type, answer) is Accepted
    made = read(answer, "value")
    delegation = read(made, "delegation")
    part: object = None
    if delegation is not None:
        names = ("id", "giver_id", "tenant_id")
        part = (
            delegation is frame.given[-1] if frame.given else False,
            *(read(read(delegation, name), "int") for name in names),
        )
    return (
        "context",
        exact and gives(type, made) is Context,
        read(made, "actor") is actor,
        read(read(made, "correlation_id"), "int"),
        part,
        gives(gate.made, made),
    )


def own_is(flow: UUID = E1) -> Answer:
    return ("context", True, True, flow.int, None, True)


def delegated_is(
    flow: UUID = E1,
    number: UUID = F1,
    giver: UUID = A1,
    tenant: UUID = T71,
) -> Answer:
    part = (True, number.int, giver.int, tenant.int)
    return ("context", True, True, flow.int, part, True)


def not_delegated(reason: str) -> Answer:
    return ("no", "NotDelegated", reason)
