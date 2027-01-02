"""K11b crossed with the shared lists (DEC-026 (2)): every example at every place.

The table is in ``docs/kernel-plan/evidence/D-094-context.md``, "The crossing". Where
two things are compared, both sides take every example. Each expected answer is
worked out here from the paper, and each test counts what it went through.
"""

from copy import deepcopy
from datetime import datetime
from itertools import combinations, permutations, product
from operator import eq, getitem, ne
from typing import Never, override
from uuid import UUID

from fixed import anew, gives, namesake, read, said, told_apart
from lets_in import (
    ADDED_ONLY,
    FIELD_NAMES,
    HOW_MANY,
    IDS,
    KEYS,
    LIKE_KEYS,
    LIKE_NAMES,
    VALUES,
)
from lets_in_access import (
    MOMENTS,
    NOW,
    PEOPLE,
    contexts,
    entry,
    signed_in,
    whole_claims,
    whole_identity,
)

from dotmac_core.actor import (
    Actor,
    ActorKind,
    Directory,
    Entry,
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

USER, SERVICE = ActorKind.USER, ActorKind.SERVICE
KINDS = (USER, SERVICE)
ONE, TWO = IDS["one"], IDS["highest"]
FLOW = IDS["version 4"]
END = MOMENTS["last"]
ALL_KEYS = (*KEYS, *LIKE_KEYS)
NAMES = (*FIELD_NAMES, *LIKE_NAMES, *ADDED_ONLY)


def one_line() -> Line:
    """Give one line, inside a test: a refusal there fails that test alone."""
    return line()


def apart(text: str) -> str:
    """An equal text made apart; Python holds each single character once."""
    return anew(text) if len(text) > 1 else text


def other(one: UUID) -> UUID:
    """An equal ID made apart."""
    return UUID(int=one.int)


class Signer(Verifier[str], Directory):
    """One subject of one kind, whose evidence ends when the test said."""

    def __init__(self, id_: UUID, kind: ActorKind, until: datetime) -> None:
        self.id, self.kind, self.until = id_, kind, until

    @property
    @override
    def issuer(self) -> str:
        return "badges"

    @override
    def verify(
        self, evidence: str, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return record_from(
            Verified,
            {
                **whole_claims(),
                "issuer": "badges",
                "outside_id": evidence,
                "kind": self.kind,
                "evidence_id": "session",
                "proved_since": MOMENTS["first"],
                "valid_from": MOMENTS["first"],
                "valid_until": self.until,
            },
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        identity = Identity(
            **whole_identity(
                id=UUID(int=7),
                issuer=issuer,
                outside_id=outside_id,
                subject_id=self.id,
                withdrawn=False,
            )
        )
        return ((identity, Subject(id=self.id, kind=self.kind, active=True)),)


def sign_in(
    id_: UUID, kind: ActorKind, until: datetime = END
) -> tuple[Entry[str], Actor]:
    signer = Signer(id_, kind, until)

    def early() -> datetime:
        return MOMENTS["first"]

    desk: Entry[str] = gives(Entry, signer, signer, early)
    answer = gives(desk.actor, "name")
    assert isinstance(answer, Accepted), answer
    return desk, answer.value


class Stored(Delegations):
    """Storage and clock of one gate."""

    def __init__(self) -> None:
        self.now = NOW
        self.given: Given | None = None
        self.asked: list[UUID] = []

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        self.asked.append(delegation_id)
        return self.given

    def clock(self) -> datetime:
        return self.now


def gate_of(*desks: Entry[Never]) -> tuple[Stored, Gate]:
    stored = Stored()
    return stored, gives(Gate, desks, stored, stored.clock)


def delegation(**other: object) -> Delegation:
    """One stored delegation, with what the test changes."""
    parts: dict[str, object] = {
        "id": ONE,
        "giver_id": TWO,
        "service_id": FLOW,
        "tenant_id": ONE,
        "lines": (one_line(),),
        "valid_until": END,
        "withdrawn": False,
    }
    return gives(Delegation, **{**parts, **other})  # type: ignore[arg-type]


def giver(id_: UUID = TWO, kind: ActorKind = USER, *, active: bool = True) -> Subject:
    return gives(Subject, id=id_, kind=kind, active=active)


def outcome(gate: Gate, answer: object) -> Context | str:
    """Give the context, or the class and name of the one reason."""
    if type(answer) is Accepted:
        context: object = answer.value
        assert type(context) is Context
        got = gives(gate.made, context)
        assert got is True
        return context
    assert type(answer) is Rejected
    errors: object = answer.errors
    assert type(errors) is tuple
    (one,) = errors
    if type(one) is NotSignedIn:
        assert type(one.reason) is Reason
        return f"NotSignedIn {one.reason.name}"
    assert type(one) is NotDelegated
    assert type(one.reason) is DelegationReason
    return f"NotDelegated {one.reason.name}"


def carries(
    context: Context | str,
    actor: Actor,
    flow: UUID,
    grant: Delegation | None = None,
) -> None:
    assert isinstance(context, Context), context
    assert context.actor is actor
    assert context.correlation_id is flow
    assert context.delegation is grant


def line(
    doctype: str = "sample.node",
    action: str = "read",
    reach: Reach = Reach.OWN,
    fields: frozenset[str] = frozenset(),
) -> Line:
    return gives(Line, doctype=doctype, action=action, reach=reach, fields=fields)


def field_sets() -> tuple[frozenset[str], ...]:
    """Give none, and every one, two and three of the names."""
    return tuple(
        frozenset(some) for size in HOW_MANY for some in combinations(NAMES, size)
    )


def test_a_line_takes_every_example() -> None:
    count = 0
    for key, action, reach in product(ALL_KEYS, NAMES, Reach):
        made = line(key, action, reach)
        assert made.doctype is key
        assert made.action is action
        assert made.reach is reach
        count += 1
    sets = field_sets()
    for names in sets:
        got = read(line(fields=names), "fields")
        assert got is names
        count += 1
    assert len(sets) == 1 + 11 + 55 + 165
    assert count == 8 * 11 * 2 + 232


def test_lines_and_delegations_are_equal_only_to_the_same() -> None:
    parts: list[tuple[str, str, Reach, frozenset[str]]] = [
        ("sample.node", "read", Reach.OWN, frozenset())
    ]
    parts += [(key, "read", Reach.OWN, frozenset()) for key in ALL_KEYS[1:]]
    parts += [("sample.node", name, Reach.OWN, frozenset()) for name in NAMES]
    parts += [("sample.node", "read", Reach.ALL, frozenset())]
    parts += [
        ("sample.node", "read", Reach.OWN, frozenset(some))
        for some in ((name,) for name in NAMES)
    ]
    parts += [
        ("sample.node", "read", Reach.OWN, frozenset(some))
        for some in (("a", "ab"), ("a", "A"), ("a", "ab", "ba"))
    ]
    told_apart(
        *(
            (
                line(apart(key), apart(name), reach, fields),
                line(key, name, reach, frozenset(set(fields))),
            )
            for key, name, reach, fields in parts
        )
    )
    write = line(action="write")
    rows: list[dict[str, object]] = [{}]
    for part in ("id", "giver_id", "service_id", "tenant_id"):
        rows += [{part: one} for one in IDS.values()]
    rows += [
        {"valid_until": moment} for name, moment in MOMENTS.items() if name != "last"
    ]
    rows += [
        {"lines": lines}
        for lines in (
            (write,),
            (one_line(), one_line()),
            (one_line(), write),
            (write, one_line()),
            (one_line(), write, one_line()),
        )
    ]
    rows += [{"withdrawn": True}]
    # What the first one has already is no other one.
    first = repr_of(delegation())
    unlike = [
        row for row in rows if not row or gives(ne, repr_of(delegation(**row)), first)
    ]
    assert len(unlike) == 1 + 4 * 5 + 4 + 5 + 1
    told_apart(*((delegation(**row), delegation(**row)) for row in unlike))


def repr_of(one: Delegation) -> tuple[object, ...]:
    """Every part of a delegation; its ``repr`` leaves the lines out."""
    return (gives(repr, one), one.lines)


def test_a_delegation_takes_every_example() -> None:
    count = 0
    for first, second in product(IDS.values(), repeat=2):
        made = delegation(id=first, giver_id=second, service_id=first, tenant_id=second)
        assert made.id is first
        assert made.giver_id is second
        assert made.service_id is first
        assert made.tenant_id is second
        count += 1
    for size, until, withdrawn in product(HOW_MANY, MOMENTS.values(), (True, False)):
        lines = tuple(line(action=name) for name in NAMES[:size])
        if not size:
            got = said(
                Delegation,
                id=ONE,
                giver_id=TWO,
                service_id=FLOW,
                tenant_id=ONE,
                lines=lines,
                valid_until=until,
                withdrawn=withdrawn,
            )
            assert got == (
                "DefinitionError: delegation.lines: must be a tuple of Line, not empty"
            )
        else:
            made = delegation(lines=lines, valid_until=until, withdrawn=withdrawn)
            assert made.lines is lines
            assert made.valid_until is until
            assert made.withdrawn is withdrawn
        count += 1
    assert count == 36 + 40


def test_a_gate_of_none_to_three_entries() -> None:
    signed = [sign_in(IDS["one"], USER) for _ in range(3)]
    count = 0
    for size in HOW_MANY:
        desks = tuple(desk for desk, _ in signed[:size])
        if not size:
            got = said(Gate, desks, Stored(), Stored().clock)
            assert got == (
                "DefinitionError: entries: must be a tuple of Entry, not empty"
            )
            count += 1
            continue
        # In every order, and the same entry more than once.
        for order in (*permutations(desks), (desks[0],) * size):
            _, gate = gate_of(*order)
            for desk, actor in signed:
                if desk in order:
                    carries(outcome(gate, gives(gate.own, actor, FLOW)), actor, FLOW)
                else:
                    got = said(gate.own, actor, FLOW)
                    assert got == (
                        "DefinitionError: actor: must be made by an entry of this gate"
                    )
                count += 1
    assert count == 1 + 3 * (2 + 3 + 7)


def test_ids_that_a_context_carries_and_that_storage_is_asked_for() -> None:
    desk, person = sign_in(ONE, USER)
    service_desk, robot = sign_in(FLOW, SERVICE)
    stored, gate = gate_of(desk, service_desk)
    count = 0
    for flow in IDS.values():
        carries(outcome(gate, gives(gate.own, person, flow)), person, flow)
        carries(outcome(gate, gives(gate.own, robot, flow)), robot, flow)
        grant = delegation(tenant_id=flow)
        stored.given = (grant, giver())
        answer = gives(gate.delegated, robot, flow, ONE)
        carries(outcome(gate, answer), robot, flow, grant)
        count += 1
    for asked, held in product(IDS, repeat=2):
        asked_id = other(IDS[asked])
        grant = delegation(id=IDS[held])
        stored.given = (grant, giver())
        stored.asked.clear()
        answer = outcome(gate, gives(gate.delegated, robot, FLOW, asked_id))
        if asked == held:
            carries(answer, robot, FLOW, grant)
        else:
            got = gives(eq, answer, "NotDelegated UNKNOWN")
            assert got, (asked, held)
        got = gives(getitem, stored.asked, 0)
        assert got is asked_id
        count += 1
    assert count == 6 + 36


def test_giver_and_service_on_both_sides() -> None:
    count = 0
    # The ID that the delegation names as giver, beside that of the subject.
    service_desk, robot = sign_in(UUID(int=13), SERVICE)
    stored, gate = gate_of(service_desk)
    for named, held in product(IDS, repeat=2):
        grant = delegation(giver_id=IDS[named], service_id=robot.subject_id)
        stored.given = (grant, giver(other(IDS[held])))
        answer = outcome(gate, gives(gate.delegated, robot, FLOW, ONE))
        if named == held:
            carries(answer, robot, FLOW, grant)
        else:
            got = gives(eq, answer, "NotDelegated UNKNOWN")
            assert got, (named, held)
        count += 1
    # The one signed in, beside the service that is named; and as its giver.
    for signed, kind in product(IDS, KINDS):
        desk, actor = sign_in(IDS[signed], kind)
        stored, gate = gate_of(desk)
        for service, given_by in product(IDS, IDS):
            grant = delegation(service_id=other(IDS[service]), giver_id=IDS[given_by])
            stored.given = (grant, giver(IDS[given_by]))
            answer = outcome(gate, gives(gate.delegated, actor, FLOW, ONE))
            if service == given_by:
                got = gives(eq, answer, "NotDelegated UNKNOWN")
                assert got, (signed, service)
            elif kind is not SERVICE or signed != service:
                got = gives(eq, answer, "NotDelegated OTHER_SERVICE")
                assert got, (signed, service)
            else:
                carries(answer, actor, FLOW, grant)
            count += 1
    assert count == 36 + 6 * 2 * 36


def test_every_moment_on_both_sides() -> None:
    count = 0
    for evidence, until in product(MOMENTS.values(), repeat=2):
        # An actor can only be made before its evidence ends.
        if not MOMENTS["first"] < evidence:
            continue
        desk, robot = sign_in(FLOW, SERVICE, evidence)
        stored, gate = gate_of(desk)
        grant = delegation(valid_until=until)
        stored.given = (grant, giver())
        for now in MOMENTS.values():
            stored.now = now
            own = outcome(gate, gives(gate.own, robot, FLOW))
            delegated = outcome(gate, gives(gate.delegated, robot, FLOW, ONE))
            if not now < evidence:
                got = gives(eq, own, "NotSignedIn EXPIRED")
                assert got

                got = gives(eq, delegated, "NotSignedIn EXPIRED")
                assert got
            else:
                carries(own, robot, FLOW)
                if not now < until:
                    got = gives(eq, delegated, "NotDelegated EXPIRED")
                    assert got
                else:
                    carries(delegated, robot, FLOW, grant)
            count += 1
    assert count == 4 * 5 * 5


def test_giver_states_and_lines_in_a_context() -> None:
    desk, robot = sign_in(FLOW, SERVICE)
    stored, gate = gate_of(desk)
    lines: dict[int, tuple[Line, ...]] = {
        size: tuple(line(action=name) for name in NAMES[:size])
        for size in HOW_MANY
        if size
    }
    count = 0
    for size, kind, active, withdrawn in product(
        lines, KINDS, (True, False), (True, False)
    ):
        grant = delegation(lines=lines[size], withdrawn=withdrawn)
        stored.given = (grant, giver(kind=kind, active=active))
        answer = outcome(gate, gives(gate.delegated, robot, FLOW, ONE))
        if withdrawn:
            got = gives(eq, answer, "NotDelegated WITHDRAWN")
            assert got
        elif not active or kind is not USER:
            got = gives(eq, answer, "NotDelegated GIVER")
            assert got
        else:
            carries(answer, robot, FLOW, grant)
        count += 1
    stored.given = None
    got = gives(
        eq,
        outcome(gate, gives(gate.delegated, robot, FLOW, ONE)),
        "NotDelegated UNKNOWN",
    )
    assert got
    assert count == 3 * 2 * 2 * 2


def test_each_gate_and_each_context_on_both_sides() -> None:
    first, second = contexts(), contexts()
    everything = [*first[1].values(), *second[1].values()]
    count = 0
    for at, (gate, own) in enumerate((first, second)):
        for number, context in enumerate(everything):
            got = gives(gate.made, context)
            assert got is (number // len(own) == at)
            count += 1
    assert count == 2 * 6
    # Equal only to itself, also beside one made of equal things.
    told_apart(*((context, context) for context in everything))
    told_apart((first[0], first[0]), (second[0], second[0]))
    # The same name signed in at two entries: each gate takes only its own.
    for name in PEOPLE:
        desks = (entry(), entry())
        actors = tuple(signed_in(desk, name) for desk in desks)
        gates = tuple(gives(Gate, (desk,), Stored(), Stored().clock) for desk in desks)
        for (i, gate), (j, actor) in product(enumerate(gates), enumerate(actors)):
            if i == j:
                carries(outcome(gate, gives(gate.own, actor, FLOW)), actor, FLOW)
            else:
                got = said(gate.own, actor, FLOW)
                got = gives(
                    eq,
                    got,
                    "DefinitionError: actor: must be made by an entry of this gate",
                )
                assert got


def test_every_value_as_what_is_asked_about() -> None:
    gate, made = contexts()
    context = made["service for a person"]
    count = 0
    for name, value in VALUES.items():
        got = gives(gate.made, value)
        assert got is False, name
        got = gives(deepcopy, context, {id(context.origin): value})
        assert got is context, name
        got = gives(context.__deepcopy__, value)
        assert got is context, name
        got = gives(gate.__deepcopy__, value)
        assert got is gate, name
        count += 1
    assert count == len(VALUES)
    assert count > 30


def test_a_namesake_is_not_taken_for_the_class() -> None:
    """Ask every place that wants the exact class (K11b lines 106-107, 134, 136)."""
    desk, robot = sign_in(FLOW, SERVICE)
    stored, gate = gate_of(desk)
    got = said(
        Line,
        doctype="sample.node",
        action="read",
        reach=namesake(Reach),
        fields=frozenset(),
    )
    got = gives(eq, got, "DefinitionError: line.reach: must be a Reach")
    assert got
    parts: dict[str, object] = {
        "id": ONE,
        "giver_id": TWO,
        "service_id": FLOW,
        "tenant_id": ONE,
        "lines": (one_line(),),
        "valid_until": END,
        "withdrawn": False,
    }
    got = said(Delegation, **{**parts, "withdrawn": namesake(bool)})
    got = gives(eq, got, "DefinitionError: delegation.withdrawn: must be a bool")
    assert got
    got = said(Delegation, **{**parts, "lines": (namesake(Line),)})
    got = gives(
        eq, got, "DefinitionError: delegation.lines: must be a tuple of Line, not empty"
    )
    assert got
    got = said(Gate, (namesake(Entry),), stored, stored.clock)
    got = gives(
        eq, got, "DefinitionError: entries: must be a tuple of Entry, not empty"
    )
    assert got
    count = 0
    for given in (
        (namesake(Delegation), giver()),
        (delegation(), namesake(Subject)),
    ):
        stored.given = given  # type: ignore[assignment]
        got = said(gate.delegated, robot, FLOW, ONE)
        got = gives(
            eq,
            got,
            (
                "DefinitionError: delegations: "
                "must answer with a Delegation and the Subject of its giver"
            ),
        )
        assert got
        count += 1
    got = gives(gate.made, namesake(Context))
    assert got is False
    stranger: Gate = namesake(Gate)  # type: ignore[assignment]
    refusal = "DefinitionError: gate: must be a Gate"
    got = said(Gate.own, stranger, robot, FLOW)
    got = gives(eq, got, refusal)
    assert got
    got = said(Gate.delegated, stranger, robot, FLOW, ONE)
    got = gives(eq, got, refusal)
    assert got
    got = said(Gate.made, stranger, None)
    got = gives(eq, got, refusal)
    assert got
    assert count == 2
