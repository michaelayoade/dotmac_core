"""The smallest valid thing of a kind, made inside its test.

Other files declare while they load, so a fault that refuses a valid declaration
stops the loading there and no test fails. Nothing is declared here before a test
runs. Each call is made by itself, with its arguments ready: ``gives`` asserts that
a valid one answers, ``said`` names the refusal of another.
"""

import sys
import typing
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from importlib.util import module_from_spec, spec_from_file_location
from operator import attrgetter, eq, getitem
from pickle import dumps
from typing import Any, ClassVar, override
from uuid import UUID
from weakref import proxy

import pytest
from fixed import anew, assert_fixed, gives, said
from lets_in_access import whole_claims, whole_identity

from dotmac_core import schema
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
from dotmac_core.choice_field import ChoiceField
from dotmac_core.conformance import problems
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
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.doctype import Defined, DocType, define
from dotmac_core.fields import (
    Absence,
    Accepted,
    FieldType,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import BUILT_IN, Kinds, KindWithSettings
from dotmac_core.lifecycle import Lifecycle, Move, NoLifecycle
from dotmac_core.link import Link, link_of, may_be_null
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from, values_of
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Member, Record, Refused, Schema, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import cannot_change, makes_unchangeable

NOON = datetime(2027, 1, 2, 12, tzinfo=UTC)
LATER = datetime(2027, 1, 3, tzinfo=UTC)


def gone() -> Any:  # noqa: ANN401
    """Stand for something that is no longer there."""

    class Thing:
        pass

    return proxy(Thing())


def as_any(value: object) -> Any:  # noqa: ANN401
    """Hand over what the type checkers would refuse."""
    return value


def read(thing: object, *names: str) -> Any:  # noqa: ANN401
    """Read public attributes: one name gives its value, more give a tuple."""
    return gives(attrgetter(*names), thing)


def text() -> TextField:
    return gives(TextField, max_length=9)


def declare_note(kind: TextField) -> type[Record]:
    class Note(Record):
        text: Declared[str] = field(kind)

    return Note


def note_type() -> DocType[Any]:
    record = gives(declare_note, text())
    return read(gives(define, "sample.note", 1, record), "doctype")


def declare_two_texts(kind: TextField, nullable: Nullable[str, object]) -> type[Record]:
    class Note(Record):
        text: Declared[str] = field(kind)
        other: Declared[str | None] = field(nullable, default=None)

    return Note


def test_a_value_is_read_from_a_record() -> None:
    kind = text()
    nullable = gives(Nullable, kind)
    note = gives(declare_two_texts, kind, nullable)
    record: Any = gives(note, text="a")
    values = gives(values_of, record)
    assert gives(values.of, anew("text")) == "a"
    assert gives(values.read, "text", str) == "a"
    assert gives(values.read_by, "text", kind) == "a"
    assert gives(values.read, "other", str) is None
    assert gives(values.read_by, "other", kind) is None
    answer: Any = gives(record_from, note, {"text": "b"})
    assert type(answer) is Accepted
    other = gives(note, text="b")
    assert gives(eq, answer.value, other) is True
    refused = gives(record_from, note, {"text": 1})
    fault = gives(Refused, "text", (gives(WrongType),))
    assert gives(eq, refused, gives(Rejected, (fault,))) is True


def declare_text_types(
    kind: TextField, nullable: Nullable[str, object]
) -> type[Record]:
    class Note(Record):
        __firstlineno__ = 1
        __static_attributes__ = ()
        text: "Declared[str]" = field(kind)
        other: "declared.Declared[a.B | None]" = field(nullable)  # type: ignore[name-defined] # noqa: F821

    return Note


def test_the_names_that_python_adds_and_text_types() -> None:
    kind = text()
    note = gives(declare_text_types, kind, gives(Nullable, kind))
    members = read(gives(schema_of, note), "members")
    assert [one.name for one in members] == ["text", "other"]


@dataclass(frozen=True)
class OrNull(FieldType[str | None, Absence]):
    """Takes null by itself."""

    @property
    @override
    def value_type(self) -> type[object]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str | None] | Rejected[Absence]:
        if value is None or type(value) is str:
            return Accepted(value)
        return Rejected((WrongType(),))


def declare_or_null(kind: OrNull) -> type[Record]:
    class Note(Record):
        text: Declared[str | None] = field(kind)

    return Note


def test_a_kind_that_takes_null_itself_is_written_with_it() -> None:
    kind = OrNull()
    note = gives(declare_or_null, kind)
    record: Any = gives(note, text=None)
    assert read(record, "text") is None
    member = gives(Member, "a", kind)
    assert read(member, "written_type") is str


@dataclass(frozen=True)
class Numbers(FieldType[frozenset[int], Absence]):
    """Holds whole numbers; only the type of it is asked."""

    @property
    @override
    def value_type(self) -> type[object]:
        return frozenset

    @override
    def validate(self, value: object) -> Accepted[frozenset[int]] | Rejected[Absence]:
        return Rejected((WrongType(),))


def test_brackets_of_a_class_are_part_of_the_written_type() -> None:
    member = gives(Member, "a", Numbers())
    assert read(member, "written_type") == frozenset[int]


def test_a_schema_made_again_from_data() -> None:
    note = gives(declare_note, text())
    own = gives(schema_of, note)
    again = gives(Schema, anew(read(own, "name")), read(own, "members"))
    assert type(gives(record_from, note, {"text": "a"}, again)) is Accepted


def test_a_name_that_no_field_has_is_refused_with_the_other_faults() -> None:
    note: Any = gives(declare_note, text())
    assert said(note, text="a", other=1) == "RecordError: Note: other UnknownField"


def test_the_one_name_that_python_sets_may_be_an_equal_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The module is loaded a second time: ``Record`` is decorated once."""

    def decorator(**_: object) -> Callable[[type], type]:
        def decorate(kind: type) -> type:
            type(kind).__setattr__(kind, anew("__dataclass_transform__"), {})
            return kind

        return decorate

    monkeypatch.setattr(typing, "dataclass_transform", decorator)
    spec = spec_from_file_location("loaded_once_more", schema.__file__)
    assert spec is not None
    assert spec.loader is not None
    again = module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, again)
    assert gives(spec.loader.exec_module, again) is None
    assert vars(again.Record)["__dataclass_transform__"] == {}


#: How often a value that holds itself may be asked, before the walk is stopped.
PATIENCE = 1000


@dataclass(frozen=True)
class Loop:
    """Holds itself, and stops whoever asks it for ever."""

    asked: ClassVar[list[str]] = []

    def __post_init__(self) -> None:
        object.__setattr__(self, "me", self)

    @override
    def __getattribute__(self, name: str) -> object:
        Loop.asked.append(name)
        if len(Loop.asked) > PATIENCE:
            raise RuntimeError(name)
        return super().__getattribute__(name)


def test_a_value_that_holds_itself_is_walked_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Loop, "asked", [])
    loop = Loop()
    assert gives(cannot_change, loop) is True


def declare_two_nulls(nullable: Nullable[str, object]) -> None:
    class Note(Record):
        text: Declared[str | int | None] = field(nullable)  # type: ignore[assignment]

    del Note


def declare_two_types(kind: TextField) -> None:
    class Note(Record):
        text: as_any(Declared)[str, str] = field(kind)

    del Note


def declare_only_a_type() -> None:
    class Note(Record):
        text: Declared[str]

    del Note


def declare_second_base(kind: TextField) -> None:
    class Other:
        pass

    class Note(Record, Other):
        text: Declared[str] = field(kind)

    del Note


def test_what_is_wrong_in_a_declaration() -> None:
    kind = text()
    wrong = "DefinitionError: text: must have its type written as Declared[str"
    assert said(declare_two_nulls, gives(Nullable, kind)) == f"{wrong} | None]"
    assert said(declare_two_types, kind) == f"{wrong}]"
    outside = gives(field, kind)
    assert said(type(Record), "Note", (Record,), {"text": outside}) == (
        "DefinitionError: text: must be made by field(...) in this class itself"
    )
    assert said(declare_only_a_type) == (
        "DefinitionError: text: must be declared with field(...)"
    )
    assert said(declare_second_base, kind) == (
        "DefinitionError: Note: must stand directly on Record"
    )


def test_a_subject_and_an_identity() -> None:
    subject = gives(Subject, id=UUID(int=1), kind=ActorKind.SERVICE, active=False)
    assert type(subject) is Subject
    assert read(subject, "kind", "active") == (ActorKind.SERVICE, False)
    identity = gives(
        Identity,
        **whole_identity(
            id=UUID(int=2),
            issuer="i" * 512,
            outside_id="outside",
            subject_id=UUID(int=1),
            withdrawn=True,
        ),
    )
    assert type(identity) is Identity
    assert read(identity, "subject_id", "withdrawn") == (UUID(int=1), True)
    assert_fixed(subject)
    assert_fixed(identity)


@dataclass(unsafe_hash=False)
class Proofs(Verifier[object]):
    """Says what it is told to; it can't be hashed."""

    answer: object

    @property
    @override
    def issuer(self) -> str:
        return "issuer"

    @override
    def verify(
        self, evidence: object, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        return as_any(self.answer)


@dataclass(unsafe_hash=False)
class Knows(Directory):
    """Knows what it is told to."""

    answer: object

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        return as_any(self.answer)


def verified() -> Verified:
    return gives(
        Verified,
        **whole_claims(
            issuer="issuer",
            outside_id="outside",
            kind=ActorKind.SERVICE,
            evidence_id="evidence",
            valid_from=NOON,
            valid_until=LATER,
        ),
    )


def known() -> tuple[Known, ...]:
    subject = gives(Subject, id=UUID(int=1), kind=ActorKind.SERVICE, active=True)
    identity = gives(
        Identity,
        **whole_identity(
            id=UUID(int=2),
            issuer="issuer",
            outside_id="outside",
            subject_id=UUID(int=1),
            withdrawn=False,
        ),
    )
    return ((identity, subject),)


def at_noon() -> datetime:
    return NOON


def entry_of(answer: object, directory: object) -> Entry[object]:
    return gives(Entry, Proofs(answer), Knows(directory), at_noon)


def signed_in() -> tuple[Entry[object], Actor]:
    entry = entry_of(gives(Accepted, verified()), known())
    assert type(entry) is Entry
    answer = gives(entry.actor, "proof")
    assert type(answer) is Accepted
    return entry, read(answer, "value")


def test_an_entry_signs_an_actor_in() -> None:
    entry, actor = signed_in()
    assert read(entry, "issuer") == "issuer"
    assert read(
        actor, "subject_id", "kind", "identity_id", "evidence_id", "valid_until"
    ) == (UUID(int=1), ActorKind.SERVICE, UUID(int=2), "evidence", LATER)
    assert gives(entry.made, actor) is True
    assert said(dumps, actor) == "TypeError: actor: must not be pickled"
    assert said(dumps, entry) == "TypeError: entry: must not be pickled"
    assert gives(hash, entry) == object.__hash__(entry)
    assert_fixed(entry)
    assert_fixed(actor)


def test_what_is_no_answer_of_a_verifier_or_a_directory() -> None:
    accepted = gives(Accepted, verified())
    pairs = known()
    refused = entry_of(gives(Rejected, ()), pairs)
    reason = gives(NotSignedIn, Reason.REFUSED)
    answer = gives(refused.actor, "proof")
    assert gives(eq, answer, gives(Rejected, (reason,))) is True
    nobody = entry_of(accepted, ())
    reason = gives(NotSignedIn, Reason.UNKNOWN)
    answer = gives(nobody.actor, "proof")
    assert gives(eq, answer, gives(Rejected, (reason,))) is True
    verifier = "DefinitionError: verifier: must answer with a Verified"
    lost = gives(Accepted, as_any(gone()))
    for one in (gone(), lost, "yes", gives(Accepted, "yes")):
        entry = entry_of(one, pairs)
        # Named first: pytest can't show what is gone.
        got = said(entry.actor, "proof")
        assert got == verifier
    directory = (
        "DefinitionError: directory: must answer with pairs of an Identity "
        "and a Subject"
    )
    for wrong in (list(pairs), (*pairs, 1), None):
        entry = entry_of(accepted, wrong)
        assert said(entry.actor, "proof") == directory


def clock_that_raises() -> datetime:
    raise RuntimeError


def test_a_clock_that_raises_gives_no_answer() -> None:
    answer = gives(Rejected, ())
    entry = gives(Entry, Proofs(answer), Knows(()), clock_that_raises)
    assert type(entry) is Entry
    assert said(entry.actor, None) == "EntryError: clock: gave no answer"


def a_line() -> Line:
    return gives(
        Line,
        doctype="sample.note",
        action="read",
        reach=Reach.OWN,
        fields=frozenset({"text"}),
    )


def a_delegation() -> Delegation:
    return gives(
        Delegation,
        id=UUID(int=10),
        giver_id=UUID(int=11),
        service_id=UUID(int=1),
        tenant_id=UUID(int=12),
        lines=(a_line(),),
        valid_until=LATER,
        withdrawn=False,
    )


def test_a_delegation_says_what_it_was_given() -> None:
    line = a_line()
    assert read(line, "doctype", "action", "fields") == (
        "sample.note",
        "read",
        {"text"},
    )
    given = a_delegation()
    assert read(given, "lines", "valid_until", "withdrawn") == ((line,), LATER, False)


@dataclass
class Gives(Delegations):
    """Has what it is told to."""

    answer: object

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        return as_any(self.answer)


def giver() -> Subject:
    return gives(Subject, id=UUID(int=11), kind=ActorKind.USER, active=True)


def test_a_gate_makes_contexts() -> None:
    entry, actor = signed_in()
    delegation = a_delegation()
    assert type(delegation) is Delegation
    answers = Gives((delegation, giver()))
    gate = gives(Gate, (entry,), answers, at_noon)
    assert type(gate) is Gate
    own = gives(gate.own, actor, UUID(int=20))
    assert type(own) is Accepted
    context = read(own, "value")
    assert type(context) is Context
    assert read(context, "actor", "correlation_id", "delegation") == (
        actor,
        UUID(int=20),
        None,
    )
    assert gives(gate.made, context) is True
    given = gives(gate.delegated, actor, UUID(int=21), UUID(int=10))
    assert type(given) is Accepted
    assert read(read(given, "value"), "delegation") is delegation
    assert said(dumps, context) == "TypeError: context: must not be pickled"
    assert said(dumps, gate) == "TypeError: gate: must not be pickled"
    assert gives(hash, gate) == object.__hash__(gate)
    assert gives(hash, context) == object.__hash__(context)
    assert_fixed(gate)
    assert_fixed(context)
    answers.answer = None
    unknown = gives(NotDelegated, DelegationReason.UNKNOWN)
    refusal = gives(gate.delegated, actor, UUID(int=21), UUID(int=10))
    assert gives(eq, refusal, gives(Rejected, (unknown,))) is True
    answers.answer = (delegation,)
    assert said(gate.delegated, actor, UUID(int=21), UUID(int=10)) == (
        "DefinitionError: delegations: must answer with a Delegation and the "
        "Subject of its giver"
    )


def declare_page(kind: TextField) -> type[Record]:
    class Page(Record):
        text: Declared[str] = field(kind)

    return Page


def declare_card(kind: TextField) -> type[Record]:
    class Card(Record):
        text: Declared[str] = field(kind)

    return Card


def test_a_registry_of_two_owners() -> None:
    kind = text()
    page_record = gives(declare_page, kind)
    note = note_type()
    page = read(gives(define, "sample.page", 1, page_record), "doctype")
    card_record = gives(declare_card, kind)
    card = read(gives(define, "other.card", 1, card_record), "doctype")
    sample = gives(Owner, "sample", (page, note))
    other = gives(Owner, "other", (card,))
    registry = gives(Registry, (sample, other))
    assert read(registry, "owners") == (other, sample)
    assert read(registry, "doctypes") == (card, note, page)
    assert read(gives(getitem, registry, page_record), "doctype") is page
    found = gives(registry.find, "sample.note")
    assert gives(eq, found, gives(Accepted, note)) is True
    assert gives(hash, sample) == hash(("sample", (note, page)))
    again = gives(Registry, (other, sample))
    assert gives(hash, registry) == gives(hash, again)
    assert_fixed(sample)
    assert_fixed(registry)
    missing = "DefinitionError: 7: must be in the registry"
    assert said(getitem, registry, as_any(7)) == missing


def test_what_a_registry_refuses() -> None:
    owners = "DefinitionError: owners: must be a tuple of owners"
    # Named first, here and below: pytest can't show what is gone.
    got = said(Registry, as_any(gone()))
    assert got == owners
    got = said(Registry, (as_any(gone()),))
    assert got == owners
    assert said(Registry, (as_any("one"),)) == owners
    kinds = "DefinitionError: sample: must have a tuple of DocTypes"
    assert said(Owner, "sample", (as_any("sample.note"),)) == kinds


class State(Enum):
    OPEN = "open"
    DONE = "done"
    GONE = "gone"


def declare_stateful(kind: TextField, choice: ChoiceField[State]) -> type[Record]:
    class Note(Record):
        text: Declared[str] = field(kind)
        before: Declared[State] = field(choice, default=State.DONE)
        state: Declared[State] = field(choice, default=State.OPEN)

    return Note


def test_a_lifecycle_of_a_choice_that_is_not_the_first() -> None:
    record: Any = gives(declare_stateful, text(), gives(ChoiceField, choices=State))
    note = read(gives(define, "sample.note", 1, record), "doctype")
    state = read(record, "state")
    close = gives(Move, "close", State.OPEN, State.DONE, ("paid", "sent"))
    assert read(close, "code", "before", "after", "needs") == (
        "close",
        State.OPEN,
        State.DONE,
        ("paid", "sent"),
    )
    moves = (
        close,
        gives(Move, "drop", State.OPEN, State.GONE),
        gives(Move, "drop", State.DONE, State.GONE),
    )
    life = gives(Lifecycle, note, state, start=State.OPEN, moves=moves)
    assert read(life, "doctype", "state", "start", "moves") == (
        note,
        "state",
        State.OPEN,
        moves,
    )
    after = gives(life.after, "drop", State.DONE)
    assert gives(eq, after, gives(Accepted, State.GONE)) is True
    lost = gone()
    same = gives(eq, life, lost)
    assert same is False
    assert_fixed(life)
    assert_fixed(close)
    none = gives(NoLifecycle, note)
    assert gives(hash, none) == hash((note,))
    assert_fixed(none)
    wrong = "DefinitionError: sample.note: must have"
    other = read(record, "text")
    got = said(Lifecycle, note, other, start=State.OPEN, moves=moves)
    assert got == f"{wrong} a choice of its own as its state"
    got = said(Lifecycle, note, state, start=State.OPEN, moves=as_any(gone()))
    assert got == f"{wrong} a tuple of moves"
    got = said(Move, "close", State.OPEN, State.DONE, as_any(gone()))
    assert got == "DefinitionError: close: must have a tuple of needs"
    wrong = as_any("sample.note")
    got = said(Lifecycle, wrong, state, start=State.OPEN, moves=moves)
    assert got == "DefinitionError: doctype: must be a DocType"


def test_a_link_to_a_class_and_to_a_name() -> None:
    record = gives(declare_note, text())
    note = read(gives(define, "sample.note", 1, record), "doctype")
    by_class = gives(Link, "sample.note", gives(getitem, Ref, record))
    later = gives(getitem, Ref, "Later")
    by_name = gives(Link, "sample.later", later)
    assert read(by_class, "target", "to") == ("sample.note", record)
    assert read(by_name, "target", "to") == ("sample.later", "Later")
    assert read(by_name, "written_type") == later
    ref = gives(Ref, note, UUID(int=1))
    accepted = gives(Accepted, ref)
    assert gives(eq, gives(by_class.validate, ref), accepted) is True
    wrong = gives(Rejected, (gives(WrongType),))
    assert gives(eq, gives(by_class.validate, 1), wrong) is True
    lost = gives(by_class.validate, gone())
    assert gives(eq, lost, wrong) is True
    member = gives(Member, "one", by_class)
    assert gives(link_of, member) is by_class
    assert gives(may_be_null, member) is False
    assert_fixed(by_class)


def test_what_is_no_link_is_refused() -> None:
    wrong = "DefinitionError: sample.note: must be written as Ref[...]"
    alias: Any = gives(getitem, Ref, "Later")
    two = gives(as_any(type(alias)), Ref, (int, int))
    assert said(Link, "sample.note", two) == wrong
    assert said(Link, "sample.note", gives(getitem, as_any(Ref), int)) == wrong
    member = "DefinitionError: member: must be a Member"
    for ask in (link_of, may_be_null):
        assert said(ask, as_any("a link")) == member
        got = said(ask, as_any(gone()))
        assert got == member


def test_a_reference_and_its_versions() -> None:
    note = note_type()
    assert type(note) is DocType
    record: Any = gives(read(note, "record"), text="a")
    ref = gives(Ref, note, UUID(int=1))
    assert type(ref) is Ref
    assert read(ref, "target", "id") == ("sample.note", UUID(int=1))
    one = gives(ref.at, note, 1, record)
    assert read(one, "doctype", "ref", "version") == (note, ref, 1)
    assert read(one, "record") is record
    lost = gone()
    same = gives(eq, one, lost)
    assert same is False
    assert_fixed(one)
    assert_fixed(ref)
    other: Any = note_type()
    object.__setattr__(other, "key", anew("sample.note"))
    assert gives(ref.expect, other) is other
    wrong = "DefinitionError: doctype: must be a DocType"
    assert said(Ref, as_any("sample.note"), UUID(int=1)) == wrong
    assert said(ref.expect, as_any("sample.note")) == wrong


def test_a_doctype_and_its_description() -> None:
    note = note_type()
    assert type(note) is DocType
    assert read(note, "key", "revision", "schema.name") == ("sample.note", 1, "Note")
    record: Any = gives(read(note, "record"), text="a")
    assert gives(note.checked, record) is record
    defined = gives(Defined, note)
    assert read(defined, "doctype") is note
    assert_fixed(defined)
    about = gives(Description, note)
    assert type(about) is Description
    assert read(about, "doctype") is note
    assert gives(eq, about, gives(Description, note)) is True
    assert gives(hash, about) == hash((note,))
    assert_fixed(about)
    member = read(note, "schema.members")[0]
    length = gives(Constraint, "max_length", 9)
    shortest = gives(Constraint, "min_length", 1)
    assert gives(constraints_of, member) == (length, shortest)
    limit = gives(Constraint, "limit", 1)
    assert gives(hash, limit) == hash("limit")
    assert_fixed(limit)
    wrong = "DefinitionError: member: must be a Member"
    for one in ("a member", gone(), note):
        got = said(constraints_of, as_any(one))
        assert got == wrong
    got = said(Constraint, as_any(gone()), 1)
    assert got == "DefinitionError: ProxyType: must be a name"


def answers(asked: object, value: object, expected: object) -> None:
    """Assert what a field says about a value."""
    answer = gives(read(asked, "validate"), value)
    assert gives(eq, answer, expected) is True


def test_numbers_and_days_at_their_limits() -> None:
    narrow = gives(DecimalField, max_digits=1, decimal_places=0)
    answers(narrow, Decimal(9), gives(Accepted, Decimal(9)))
    answers(narrow, Decimal(0), gives(Accepted, Decimal(0)))
    behind = gives(DecimalField, max_digits=2, decimal_places=2)
    answers(behind, Decimal("0.25"), gives(Accepted, Decimal("0.25")))
    single = gives(IntegerField, minimum=1, maximum=1)
    answers(single, 1, gives(Accepted, 1))
    small: Any = gives(single.validate, 0)
    large: Any = gives(single.validate, 2)
    assert gives(eq, small, gives(Rejected, (gives(TooSmall, 1),))) is True
    assert gives(eq, large, gives(Rejected, (gives(TooLarge, 1),))) is True
    assert read(read(small, "errors")[0], "minimum") == 1
    assert read(read(large, "errors")[0], "maximum") == 1
    day = gives(DateField, minimum=date(2027, 1, 1))
    wrong = gives(Rejected, (gives(WrongType),))
    answers(day, "today", wrong)
    answers(day, NOON, wrong)
    moment = gives(DateTimeField)
    lost = gives(moment.validate, gone())
    assert gives(eq, lost, wrong) is True


@dataclass(frozen=True)
class Loose(FieldType[int, Absence]):
    """Takes everything, which is wrong."""

    @property
    @override
    def value_type(self) -> type[object]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(as_any(1))


def test_a_loose_kind_is_told() -> None:
    found = gives(problems, Loose(), good=(1,), wrong=("1",))
    assert type(found) is tuple
    assert "wrong value 1: accepted" in found


class Inner(Enum):
    A = 1


class Outer(Enum):
    B = Inner.A


class Listed(Enum):
    C = []  # noqa: RUF012


def test_what_is_carried_and_what_can_change() -> None:
    outer = gives(ChoiceField, choices=Outer)
    answers(outer, Outer.B, gives(Accepted, Outer.B))
    assert said(ChoiceField, choices=Listed) == (
        "DefinitionError: choices: must hold only what can't change"
    )
    assert gives(hash, gives(ChoiceField, choices=Inner)) == hash((Inner,))
    lost = gone()
    kept = gives(cannot_change, lost)
    assert kept is False
    assert gives(cannot_change, [1]) is False
    assert gives(cannot_change, (1, [2])) is False
    assert gives(makes_unchangeable, 1) is False


def short_text(_: object) -> TextField:
    return TextField(max_length=1)


def test_settings_that_are_refused() -> None:
    kinds = gives(Kinds, BUILT_IN)
    assert type(kinds) is Kinds
    refused = gives(kinds.build, "text", {})
    assert type(refused) is Rejected
    assert_fixed(kinds)
    assert said(KindWithSettings, "a.b", int, as_any(short_text)) == (
        "DefinitionError: a.b: must have a record of settings"
    )
