"""K11b: every text and ID taken, in every near form, judged by the answer."""

from operator import eq
from typing import Any, override
from uuid import UUID

from fixed import gives, namesake, read, said
from lets_in_access import BOB, NOW, ROBOT, clock, entry, signed_in
from near_texts import (
    OTHER_IDS,
    TAKEN_AS_A_NAME,
    key_taken,
    like_id,
    like_key,
    like_text,
    places,
)

from dotmac_core import context as module
from dotmac_core.actor import ActorKind, Subject
from dotmac_core.context import (
    Delegation,
    Delegations,
    Gate,
    Line,
    Reach,
)
from dotmac_core.fields import Accepted, Rejected

KEY, ACTION, FIELD = "sample.note", "read", "title"
GRANT, FLOW = UUID(int=0x3333), UUID(int=0x4444)
TENANT = UUID(int=0x5555)

TEXTS = ("Line.doctype", "Line.action", "Line.fields")
IDS = (
    "Delegation.id",
    "Delegation.giver_id",
    "Delegation.service_id",
    "Delegation.tenant_id",
    "Gate.own(correlation_id)",
    "Gate.delegated(correlation_id)",
    "Gate.delegated(delegation_id)",
)
OTHER = {
    "Line.reach": "a Reach",
    "Delegation.lines": "lines, whose texts are told above",
    "Delegation.valid_until": "a moment",
    "Delegation.withdrawn": "a bool",
    "Delegations.find(delegation_id)": "the core gives it",
    "NotDelegated.reason": "the core gives it",
    "Context.actor": "the core writes it",
    "Context.correlation_id": "the core writes it",
    "Context.delegation": "the core writes it",
    "Context.origin": "the core writes it",
    "Context.__init__(seal)": "no value is one: it is refused",
    "Gate.__init__(entries)": "parts of the host",
    "Gate.__init__(delegations)": "a part of the host",
    "Gate.__init__(clock)": "a part of the host",
    "Gate.own(actor)": "an actor",
    "Gate.delegated(actor)": "an actor",
    "Gate.made(context)": "anything",
}
LINE_WORDS = {
    "doctype": "line.doctype: must be the key of a DocType",
    "action": "line.action: must be a name",
    "fields": "line.fields: must be a frozenset of names",
}


def line_parts(**other: object) -> dict[str, object]:
    parts: dict[str, object] = {
        "doctype": KEY,
        "action": ACTION,
        "reach": Reach.OWN,
        "fields": frozenset({FIELD}),
    }
    return {**parts, **other}


def stored_parts(**other: object) -> dict[str, object]:
    parts: dict[str, object] = {
        "id": GRANT,
        "giver_id": BOB,
        "service_id": ROBOT,
        "tenant_id": TENANT,
        "lines": (gives(Line, **line_parts()),),
        "valid_until": NOW.replace(year=NOW.year + 1),
        "withdrawn": False,
    }
    return {**parts, **other}


class Stored(Delegations):
    """Answers with what the test set, whatever is asked, and notes what was."""

    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.asked: list[object] = []

    @override
    def find(self, delegation_id: UUID) -> Any:
        self.asked.append(delegation_id)
        return self.answer


def gate_of(storage: Delegations) -> tuple[Gate, object, object]:
    desk = gives(entry)
    gate = gives(Gate, (desk,), storage, clock)
    return gate, gives(signed_in, desk, "robot"), gives(signed_in, desk, "ada")


def giver(id_: object = BOB) -> Subject:
    return gives(Subject, id=id_, kind=ActorKind.USER, active=True)  # type: ignore[arg-type]


def outcome(answer: object) -> tuple[str, object]:
    kind = gives(type, answer)
    if kind is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return "refused", read(read(one, "reason"), "name")
    assert kind is Accepted
    return "context", read(answer, "value")


def test_every_place_of_the_module_is_told() -> None:
    found = places(module)
    told = [*TEXTS, *IDS, *OTHER]
    assert len(told) == len(set(told))
    got = (sorted(found - set(told)), sorted(set(told) - found))
    assert got == ([], [])


def forms_of_a_line() -> list[tuple[str, str, object, bool]]:
    """Give each part of a line in each near form, and whether a line takes it."""
    cases = [
        ("doctype", form, value, key_taken(form) or form == "equal")
        for form, value in like_key(KEY).items()
    ]
    for part, base in (("action", ACTION), ("fields", FIELD)):
        cases += [
            (part, form, value, form in TAKEN_AS_A_NAME or form == "equal")
            for form, value in like_text(base).items()
        ]
    return cases


def test_every_text_of_a_line_in_every_near_form() -> None:
    plain = gives(Line, **line_parts())
    cases = forms_of_a_line()
    for part, form, value, taken in cases:
        given = frozenset({value}) if part == "fields" else value
        parts = line_parts(**{part: given})
        got = said(Line, **parts)
        if not taken:
            assert got == f"DefinitionError: {LINE_WORDS[part]}", (part, form)
            continue
        made = gives(Line, **parts)
        held = read(made, part)
        assert held is given, (part, form)
        # Another case is another name; an equal text is the same line.
        same = gives(made.__eq__, plain)
        assert same is (form == "equal"), (part, form)
    assert len(cases) == len(like_key(KEY)) + 2 * len(like_text(ACTION))


def test_one_bad_line_among_good_ones_refuses_the_whole_delegation() -> None:
    class Rows(Delegations):
        """Builds its answer from rows, as storage does."""

        rows: tuple[dict[str, object], ...] = ()

        @override
        def find(self, delegation_id: UUID) -> Any:
            lines = tuple(Line(**row) for row in self.rows)  # type: ignore[arg-type]
            stored = Delegation(**stored_parts(lines=lines))  # type: ignore[arg-type]
            return stored, giver()

    storage = Rows()
    gate, robot, _ = gate_of(storage)
    storage.rows = (line_parts(),) * 3
    kind, _ = outcome(gives(gate.delegated, robot, FLOW, GRANT))
    assert kind == "context"
    count = 0
    refused = [one for one in forms_of_a_line() if not one[3]]
    for part, form, value, _ in refused:
        # Beside a good name that it can't be taken to be.
        given = frozenset({"size", value}) if part == "fields" else value
        for at in range(3):
            rows = [line_parts()] * 3
            rows[at] = line_parts(**{part: given})
            storage.rows = tuple(rows)
            got = said(gate.delegated, robot, FLOW, GRANT)
            assert got == "EntryError: delegations: gave no answer", (part, form, at)
            count += 1
    assert count == 3 * len(refused)
    assert refused
    good = gives(Line, **line_parts())
    for bad in (None, namesake(Line), line_parts()):
        for at in range(3):
            lines: list[object] = [good, good, good]
            lines[at] = bad
            got = said(Delegation, **stored_parts(lines=tuple(lines)))
            words = "delegation.lines: must be a tuple of Line, not empty"
            assert got == f"DefinitionError: {words}", at


def test_every_id_of_a_stored_delegation() -> None:
    bases = {
        "id": GRANT,
        "giver_id": BOB,
        "service_id": ROBOT,
        "tenant_id": TENANT,
    }
    refusal = {"id": "UNKNOWN", "giver_id": "UNKNOWN", "service_id": "OTHER_SERVICE"}
    count = 0
    for part, base in bases.items():
        for form, value in like_id(base).items():
            got = said(Delegation, **stored_parts(**{part: value}))
            if form not in OTHER_IDS and form != "equal":
                assert got == f"DefinitionError: delegation.{part}: must be a UUID"
            else:
                assert got == "made", (part, form)
                stored = gives(Delegation, **stored_parts(**{part: value}))
                storage = Stored((stored, giver()))
                gate, robot, _ = gate_of(storage)
                kind, answer = outcome(gives(gate.delegated, robot, FLOW, GRANT))
                if part == "tenant_id":
                    held = read(read(answer, "delegation"), "tenant_id")
                    assert held is value, form
                elif form == "equal":
                    assert kind == "context", (part, form)
                else:
                    # A service that is the giver contradicts itself.
                    words = "UNKNOWN" if value == BOB else refusal[part]
                    got = gives(eq, (kind, answer), ("refused", words))
                    same = got
                    assert same, (part, form)
            count += 1
    assert count == 4 * len(like_id(GRANT))


def test_every_id_that_a_caller_hands_to_a_gate() -> None:
    stored = gives(Delegation, **stored_parts())
    storage = Stored((stored, giver()))
    gate, robot, ada = gate_of(storage)
    count = 0
    for form, value in like_id(FLOW).items():
        for name, call, args in (
            ("own", gate.own, (ada, value)),
            ("delegated", gate.delegated, (robot, value, GRANT)),
        ):
            if form in OTHER_IDS or form == "equal":
                kind, answer = outcome(gives(call, *args))
                assert kind == "context", (name, form)
                held = read(answer, "correlation_id")
                assert held is value, (name, form)
            else:
                got = said(call, *args)
                assert got == "DefinitionError: correlation_id: must be a UUID", form
            count += 1
    for form, value in like_id(GRANT).items():
        storage.asked.clear()
        if form in OTHER_IDS or form == "equal":
            kind, answer = outcome(gives(gate.delegated, robot, FLOW, value))
            asked = storage.asked[-1]
            assert asked is value, form
            if form == "equal":
                assert kind == "context", form
            else:
                same = (kind, answer) == ("refused", "UNKNOWN")
                assert same, form
        else:
            got = said(gate.delegated, robot, FLOW, value)
            assert got == "DefinitionError: delegation_id: must be a UUID", form
            assert not storage.asked, form
        count += 1
    assert count == 3 * len(like_id(FLOW))
