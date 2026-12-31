"""The smallest valid thing of a kind, made inside its test.

Other files declare while they load, so a fault that refuses a valid declaration
stops the loading there and no test fails. Nothing is declared here before a test
runs, and each test says what came of it.
"""

from datetime import UTC, datetime
from enum import Enum
from uuid import UUID

import pytest
from fixed import assert_fixed

from dotmac_core.actor import ActorKind, Identity, Subject
from dotmac_core.choice_field import ChoiceField
from dotmac_core.context import Delegation, Line, Reach
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Accepted, DefinitionError
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


def test_a_record_with_a_field() -> None:
    class Note(Record):
        text: Declared[str] = field(TextField(max_length=9))

    assert Note(text="a").text == "a"


def test_a_field_made_outside_a_class_is_no_field_of_one() -> None:
    outside = field(TextField(max_length=9))
    with pytest.raises(DefinitionError) as wrong:

        class Note(Record):
            text: Declared[str] = outside

    assert str(wrong.value) == "text: must be made by field(...) in this class itself"


def test_a_subject_and_an_identity() -> None:
    subject = Subject(id=UUID(int=1), kind=ActorKind.SERVICE, active=False)
    assert (subject.kind, subject.active) == (ActorKind.SERVICE, False)
    identity = Identity(
        id=UUID(int=2),
        issuer="issuer",
        outside_id="outside",
        subject_id=subject.id,
        withdrawn=True,
    )
    assert (identity.subject_id, identity.withdrawn) == (UUID(int=1), True)


def test_a_delegation_of_two_lines() -> None:
    read = Line(
        doctype="sample.note",
        action="read",
        reach=Reach.OWN,
        fields=frozenset({"text"}),
    )
    drop = Line(
        doctype="sample.page", action="drop", reach=Reach.ALL, fields=frozenset()
    )
    until = datetime(2027, 1, 2, tzinfo=UTC)
    given = Delegation(
        id=UUID(int=1),
        giver_id=UUID(int=2),
        service_id=UUID(int=3),
        tenant_id=UUID(int=4),
        lines=(read, drop),
        valid_until=until,
        withdrawn=False,
    )
    assert (read.doctype, read.action, read.fields) == (
        "sample.note",
        "read",
        {"text"},
    )
    assert (given.lines, given.valid_until, given.withdrawn) == (
        (read, drop),
        until,
        False,
    )


def test_a_registry_of_two_owners() -> None:
    class Note(Record):
        text: Declared[str] = field(TextField(max_length=9))

    class Page(Record):
        text: Declared[str] = field(TextField(max_length=9))

    class Card(Record):
        text: Declared[str] = field(TextField(max_length=9))

    note = define("sample.note", 1, Note).doctype
    page = define("sample.page", 1, Page).doctype
    card = define("other.card", 1, Card).doctype
    sample = Owner("sample", (page, note))
    other = Owner("other", (card,))
    registry = Registry((sample, other))
    assert registry.owners == (other, sample)
    assert registry.doctypes == (card, note, page)
    assert registry[Page].doctype is page
    assert registry.find("sample.note") == Accepted(note)


def test_a_lifecycle_of_a_choice_that_is_not_the_first() -> None:
    class State(Enum):
        OPEN = "open"
        DONE = "done"
        GONE = "gone"

    class Note(Record):
        text: Declared[str] = field(TextField(max_length=9))
        before: Declared[State] = field(ChoiceField(choices=State), default=State.DONE)
        state: Declared[State] = field(ChoiceField(choices=State), default=State.OPEN)

    note = define("sample.note", 1, Note).doctype
    moves = (
        Move("close", State.OPEN, State.DONE),
        Move("drop", State.OPEN, State.GONE),
        Move("drop", State.DONE, State.GONE),
    )
    life = Lifecycle(note, Note.state, start=State.OPEN, moves=moves)
    assert (life.state, life.start, life.moves) == ("state", State.OPEN, moves)
    assert life.after("drop", State.DONE) == Accepted(State.GONE)
    assert_fixed(life)


def test_a_link_to_a_class_and_to_a_name() -> None:
    class Note(Record):
        text: Declared[str] = field(TextField(max_length=9))

    by_class = Link("sample.note", Ref[Note])
    by_name = Link("sample.later", Ref["Later"])
    assert (by_class.target, by_class.to) == ("sample.note", Note)
    assert (by_name.target, by_name.to) == ("sample.later", "Later")
    assert by_name.written_type == Ref["Later"]
