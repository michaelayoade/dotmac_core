"""The smallest valid thing of a kind, made inside its test.

Other files declare while they load, so a fault that refuses a valid declaration
stops the loading there and no test fails. Nothing is declared here before a test
runs, and each test asserts what came of it, also when something was raised.
"""

import sys
import typing
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from importlib.util import module_from_spec, spec_from_file_location
from pickle import dumps
from typing import Any, ClassVar, override
from uuid import UUID
from weakref import proxy

import pytest
from fixed import anew, assert_fixed, said, tried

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


def note_type() -> DocType[Any]:
    class Note(Record):
        text: Declared[str] = field(TextField(max_length=9))

    return define("sample.note", 1, Note).doctype


def test_a_value_is_read_from_a_record() -> None:
    def make() -> object:
        class Note(Record):
            text: Declared[str] = field(TextField(max_length=9))
            other: Declared[str | None] = field(
                Nullable(TextField(max_length=9)), default=None
            )

        values = values_of(Note(text="a"))
        return (
            values.of(anew("text")),
            values.read("text", str),
            values.read_by("text", TextField(max_length=9)),
            values.read("other", str),
            values.read_by("other", TextField(max_length=9)),
            record_from(Note, {"text": "b"}),
            record_from(Note, {"text": 1}),
            Note(text="b"),
        )

    answer = tried(make)
    assert type(answer) is tuple
    assert answer[:5] == ("a", "a", "a", None, None)
    assert type(answer[5]) is Accepted
    assert answer[5].value == answer[7]
    assert answer[6] == Rejected((Refused("text", (WrongType(),)),))


def test_the_names_that_python_adds_and_text_types() -> None:
    def make() -> object:
        class Note(Record):
            __firstlineno__ = 1
            __static_attributes__ = ()
            text: "Declared[str]" = field(TextField(max_length=9))
            other: "declared.Declared[a.B | None]" = field(  # type: ignore[name-defined] # noqa: F821
                Nullable(TextField(max_length=9))
            )

        return [one.name for one in schema_of(Note).members]

    assert tried(make) == ["text", "other"]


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


def test_a_kind_that_takes_null_itself_is_written_with_it() -> None:
    def make() -> object:
        class Note(Record):
            text: Declared[str | None] = field(OrNull())

        return Note(text=None).text, Member("a", OrNull()).written_type

    assert tried(make) == (None, str)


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
    assert tried(lambda: Member("a", Numbers()).written_type) == frozenset[int]


def test_a_schema_made_again_from_data() -> None:
    def make() -> object:
        class Note(Record):
            text: Declared[str] = field(TextField(max_length=9))

        own = schema_of(Note)
        again = Schema(anew(own.name), own.members)
        return record_from(Note, {"text": "a"}, again)

    assert type(tried(make)) is Accepted


def test_a_name_that_no_field_has_is_refused_with_the_other_faults() -> None:
    def make() -> None:
        class Note(Record):
            text: Declared[str] = field(TextField(max_length=9))

        Note(text="a", other=1)  # type: ignore[call-arg]

    assert said(make) == "RecordError: Note: other UnknownField"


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
    loader = spec.loader
    assert tried(lambda: loader.exec_module(again)) is None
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
    answer = tried(lambda: cannot_change(loop))
    assert answer is True


def test_what_is_wrong_in_a_declaration() -> None:
    def two_nulls() -> None:
        class Note(Record):
            text: Declared[str | int | None] = field(  # type: ignore[assignment]
                Nullable(TextField(max_length=9))  # pyright: ignore[reportAssignmentType]
            )

        del Note

    def two_types() -> None:
        class Note(Record):
            text: as_any(Declared)[str, str] = field(TextField(max_length=9))

        del Note

    def no_class_statement() -> None:
        type(Record)("Note", (Record,), {"text": field(TextField(max_length=9))})

    def only_a_type() -> None:
        class Note(Record):
            text: Declared[str]

        del Note

    def a_second_base() -> None:
        class Other:
            pass

        class Note(Record, Other):
            text: Declared[str] = field(TextField(max_length=9))

        del Note

    wrong = "DefinitionError: text: must have its type written as Declared[str"
    assert said(two_nulls) == f"{wrong} | None]"
    assert said(two_types) == f"{wrong}]"
    assert said(no_class_statement) == (
        "DefinitionError: text: must be made by field(...) in this class itself"
    )
    assert said(only_a_type) == (
        "DefinitionError: text: must be declared with field(...)"
    )
    assert said(a_second_base) == (
        "DefinitionError: Note: must stand directly on Record"
    )


def test_a_subject_and_an_identity() -> None:
    subject = tried(
        lambda: Subject(id=UUID(int=1), kind=ActorKind.SERVICE, active=False)
    )
    assert type(subject) is Subject
    assert (subject.kind, subject.active) == (ActorKind.SERVICE, False)
    identity = tried(
        lambda: Identity(
            id=UUID(int=2),
            issuer="i" * 512,
            outside_id="outside",
            subject_id=subject.id,
            withdrawn=True,
        )
    )
    assert type(identity) is Identity
    assert (identity.subject_id, identity.withdrawn) == (UUID(int=1), True)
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
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        return as_any(self.answer)


def verified() -> Verified:
    return Verified(
        issuer="issuer",
        outside_id="outside",
        kind=ActorKind.SERVICE,
        evidence_id="evidence",
        valid_from=NOON,
        valid_until=LATER,
    )


def known() -> tuple[Known, ...]:
    subject = Subject(id=UUID(int=1), kind=ActorKind.SERVICE, active=True)
    identity = Identity(
        id=UUID(int=2),
        issuer="issuer",
        outside_id="outside",
        subject_id=subject.id,
        withdrawn=False,
    )
    return ((identity, subject),)


def entry_of(answer: object, directory: object) -> Entry[object]:
    return Entry(Proofs(answer), Knows(directory), lambda: NOON)


def signed_in() -> tuple[Entry[object], Actor]:
    made = tried(lambda: entry_of(Accepted(verified()), known()))
    assert type(made) is Entry
    answer = tried(lambda: made.actor("proof"))
    assert type(answer) is Accepted
    return made, answer.value


def test_an_entry_signs_an_actor_in() -> None:
    entry, actor = signed_in()
    assert tried(lambda: entry.issuer) == "issuer"
    assert tried(
        lambda: (
            actor.subject_id,
            actor.kind,
            actor.identity_id,
            actor.evidence_id,
            actor.valid_until,
        )
    ) == (UUID(int=1), ActorKind.SERVICE, UUID(int=2), "evidence", LATER)
    assert tried(lambda: entry.made(actor)) is True
    assert said(lambda: dumps(actor)) == "TypeError: actor: must not be pickled"
    assert said(lambda: dumps(entry)) == "TypeError: entry: must not be pickled"
    assert tried(lambda: hash(entry)) == object.__hash__(entry)
    assert_fixed(entry)
    assert_fixed(actor)


def test_what_is_no_answer_of_a_verifier_or_a_directory() -> None:
    def answer(verifier: object, directory: object) -> object:
        return tried(lambda: entry_of(verifier, directory).actor("proof"))

    def wrong(verifier: object, directory: object) -> str:
        return said(lambda: entry_of(verifier, directory).actor("proof"))

    good = Accepted(verified())
    assert answer(Rejected(()), known()) == Rejected((NotSignedIn(Reason.REFUSED),))
    assert answer(good, ()) == Rejected((NotSignedIn(Reason.UNKNOWN),))
    verifier = "DefinitionError: verifier: must answer with a Verified"
    for one in (gone(), Accepted(as_any(gone())), "yes", Accepted("yes")):
        # Named first: pytest can't show what is gone.
        got = wrong(one, known())
        assert got == verifier
    directory = (
        "DefinitionError: directory: must answer with pairs of an Identity "
        "and a Subject"
    )
    for one in (list(known()), (*known(), 1), None):
        assert wrong(good, one) == directory


def test_a_clock_that_raises_gives_no_answer() -> None:
    def clock() -> datetime:
        raise RuntimeError

    entry = tried(lambda: Entry(Proofs(Rejected(())), Knows(()), clock))
    assert type(entry) is Entry
    assert said(lambda: entry.actor(None)) == "EntryError: clock: gave no answer"


def a_line() -> Line:
    return Line(
        doctype="sample.note",
        action="read",
        reach=Reach.OWN,
        fields=frozenset({"text"}),
    )


def a_delegation() -> Delegation:
    return Delegation(
        id=UUID(int=10),
        giver_id=UUID(int=11),
        service_id=UUID(int=1),
        tenant_id=UUID(int=12),
        lines=(a_line(),),
        valid_until=LATER,
        withdrawn=False,
    )


@dataclass
class Gives(Delegations):
    """Has what it is told to."""

    answer: object

    @override
    def find(self, delegation_id: UUID) -> Given | None:
        return as_any(self.answer)


def giver() -> Subject:
    return Subject(id=UUID(int=11), kind=ActorKind.USER, active=True)


def test_a_gate_makes_contexts() -> None:
    entry, actor = signed_in()
    delegation = tried(a_delegation)
    assert type(delegation) is Delegation
    answers = Gives((delegation, giver()))
    gate = tried(lambda: Gate((entry,), answers, lambda: NOON))
    assert type(gate) is Gate
    own = tried(lambda: gate.own(actor, UUID(int=20)))
    assert type(own) is Accepted
    context = own.value
    assert type(context) is Context
    assert tried(
        lambda: (context.actor, context.correlation_id, context.delegation)
    ) == (actor, UUID(int=20), None)
    assert tried(lambda: gate.made(context)) is True
    given = tried(lambda: gate.delegated(actor, UUID(int=21), UUID(int=10)))
    assert type(given) is Accepted
    assert tried(lambda: given.value.delegation) is delegation
    assert said(lambda: dumps(context)) == "TypeError: context: must not be pickled"
    assert said(lambda: dumps(gate)) == "TypeError: gate: must not be pickled"
    assert tried(lambda: hash(gate)) == object.__hash__(gate)
    assert tried(lambda: hash(context)) == object.__hash__(context)
    assert_fixed(gate)
    assert_fixed(context)
    answers.answer = None
    assert tried(lambda: gate.delegated(actor, UUID(int=21), UUID(int=10))) == (
        Rejected((NotDelegated(DelegationReason.UNKNOWN),))
    )
    answers.answer = (delegation,)
    assert said(lambda: gate.delegated(actor, UUID(int=21), UUID(int=10))) == (
        "DefinitionError: delegations: must answer with a Delegation and the "
        "Subject of its giver"
    )


def test_a_registry_of_two_owners() -> None:
    def make() -> None:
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
        assert hash(sample) == hash(("sample", (note, page)))
        assert hash(registry) == hash(((other, sample), (card, note, page)))
        assert_fixed(sample)
        assert_fixed(registry)
        missing = "must be in the registry"
        assert said(lambda: registry[as_any(7)]) == f"DefinitionError: 7: {missing}"

    assert said(make) == "made"


def test_what_a_registry_refuses() -> None:
    owners = "DefinitionError: owners: must be a tuple of owners"
    assert said(lambda: Registry(as_any(gone()))) == owners
    assert said(lambda: Registry((as_any(gone()),))) == owners
    assert said(lambda: Registry((as_any("one"),))) == owners
    kinds = "DefinitionError: sample: must have a tuple of DocTypes"
    assert said(lambda: Owner("sample", (as_any("sample.note"),))) == kinds


def test_a_lifecycle_of_a_choice_that_is_not_the_first() -> None:
    class State(Enum):
        OPEN = "open"
        DONE = "done"
        GONE = "gone"

    def make() -> None:
        class Note(Record):
            text: Declared[str] = field(TextField(max_length=9))
            before: Declared[State] = field(
                ChoiceField(choices=State), default=State.DONE
            )
            state: Declared[State] = field(
                ChoiceField(choices=State), default=State.OPEN
            )

        note = define("sample.note", 1, Note).doctype
        close = Move("close", State.OPEN, State.DONE, ("paid", "sent"))
        assert (close.code, close.before, close.after, close.needs) == (
            "close",
            State.OPEN,
            State.DONE,
            ("paid", "sent"),
        )
        moves = (
            close,
            Move("drop", State.OPEN, State.GONE),
            Move("drop", State.DONE, State.GONE),
        )
        life = Lifecycle(note, Note.state, start=State.OPEN, moves=moves)
        assert (life.doctype, life.state, life.start, life.moves) == (
            note,
            "state",
            State.OPEN,
            moves,
        )
        assert life.after("drop", State.DONE) == Accepted(State.GONE)
        same = life == gone()
        assert same is False
        assert_fixed(life)
        assert_fixed(close)
        none = NoLifecycle(note)
        assert hash(none) == hash((note,))
        assert_fixed(none)
        wrong = "DefinitionError: sample.note: must have"
        assert (
            said(
                lambda: Lifecycle(
                    note, as_any(Note.text), start=State.OPEN, moves=moves
                )
            )
            == f"{wrong} a choice of its own as its state"
        )
        assert (
            said(
                lambda: Lifecycle(
                    note, Note.state, start=State.OPEN, moves=as_any(gone())
                )
            )
            == f"{wrong} a tuple of moves"
        )
        assert (
            said(lambda: Move("close", State.OPEN, State.DONE, as_any(gone())))
            == "DefinitionError: close: must have a tuple of needs"
        )
        assert (
            said(
                lambda: Lifecycle(
                    as_any("sample.note"), Note.state, start=State.OPEN, moves=moves
                )
            )
            == "DefinitionError: doctype: must be a DocType"
        )

    assert said(make) == "made"


def test_a_link_to_a_class_and_to_a_name() -> None:
    def make() -> None:
        class Note(Record):
            text: Declared[str] = field(TextField(max_length=9))

        note = define("sample.note", 1, Note).doctype
        by_class = Link("sample.note", Ref[Note])
        by_name = Link("sample.later", Ref["Later"])  # type: ignore[type-var]
        assert (by_class.target, by_class.to) == ("sample.note", Note)
        assert (by_name.target, by_name.to) == ("sample.later", "Later")
        assert by_name.written_type == Ref["Later"]  # type: ignore[type-var]
        ref = Ref(note, UUID(int=1))
        assert by_class.validate(ref) == Accepted(ref)
        assert by_class.validate(1) == Rejected((WrongType(),))
        lost = by_class.validate(gone())
        assert lost == Rejected((WrongType(),))
        member = Member("one", by_class)
        assert link_of(member) is by_class
        assert may_be_null(member) is False
        assert_fixed(by_class)

    assert said(make) == "made"


def test_what_is_no_link_is_refused() -> None:
    def written(one: object) -> object:
        return Link("sample.note", as_any(one))

    wrong = "DefinitionError: sample.note: must be written as Ref[...]"
    alias: Any = Ref["Later"]  # type: ignore[type-var]
    assert said(lambda: written(alias.copy_with((int, int)))) == wrong
    assert said(lambda: written(as_any(Ref)[int])) == wrong
    member = "DefinitionError: member: must be a Member"
    for ask in (link_of, may_be_null):
        assert said(lambda ask=ask: ask(as_any("a link"))) == member
        assert said(lambda ask=ask: ask(as_any(gone()))) == member


def test_a_reference_and_its_versions() -> None:
    note = tried(note_type)
    assert type(note) is DocType
    record: Any = tried(lambda: note.record(text="a"))  # type: ignore[call-arg]
    ref = tried(lambda: Ref(note, UUID(int=1)))
    assert type(ref) is Ref
    assert tried(lambda: (ref.target, ref.id)) == ("sample.note", UUID(int=1))
    one = tried(lambda: ref.at(note, 1, record))
    assert tried(
        lambda: (as_any(one).doctype, as_any(one).ref, as_any(one).version)
    ) == (note, ref, 1)
    assert tried(lambda: as_any(one).record) is record
    assert tried(lambda: one == gone()) is False
    assert_fixed(one)
    assert_fixed(ref)
    other: Any = tried(note_type)
    object.__setattr__(other, "key", anew("sample.note"))
    assert tried(lambda: ref.expect(other)) is other
    wrong = "DefinitionError: doctype: must be a DocType"
    assert said(lambda: Ref(as_any("sample.note"), UUID(int=1))) == wrong
    assert said(lambda: ref.expect(as_any("sample.note"))) == wrong


def test_a_doctype_and_its_description() -> None:
    note = tried(note_type)
    assert type(note) is DocType
    assert tried(lambda: (note.key, note.revision, note.schema.name)) == (
        "sample.note",
        1,
        "Note",
    )
    record: Any = tried(lambda: note.record(text="a"))  # type: ignore[call-arg]
    assert tried(lambda: note.checked(record)) is record
    defined = tried(lambda: Defined(note))
    assert tried(lambda: as_any(defined).doctype) is note
    assert_fixed(defined)
    about = tried(lambda: Description(note))
    assert type(about) is Description
    assert tried(lambda: about.doctype) is note
    assert tried(lambda: about == Description(note)) is True
    assert tried(lambda: hash(about)) == hash((note,))
    assert_fixed(about)
    member = note.schema.members[0]
    assert tried(lambda: constraints_of(member)) == (
        Constraint("max_length", 9),
        Constraint("min_length", 1),
    )
    assert tried(lambda: hash(Constraint("limit", 1))) == hash("limit")
    assert_fixed(Constraint("limit", 1))
    wrong = "DefinitionError: member: must be a Member"
    for one in ("a member", gone(), note):
        assert said(lambda one=one: constraints_of(as_any(one))) == wrong
    assert said(lambda: Constraint(as_any(gone()), 1)) == (
        "DefinitionError: ProxyType: must be a name"
    )


def test_numbers_and_days_at_their_limits() -> None:
    def make() -> None:
        narrow = DecimalField(max_digits=1, decimal_places=0)
        assert narrow.validate(Decimal(9)) == Accepted(Decimal(9))
        assert narrow.validate(Decimal(0)) == Accepted(Decimal(0))
        behind = DecimalField(max_digits=2, decimal_places=2)
        assert behind.validate(Decimal("0.25")) == Accepted(Decimal("0.25"))
        single = IntegerField(minimum=1, maximum=1)
        assert single.validate(1) == Accepted(1)
        small: Any = single.validate(0)
        large: Any = single.validate(2)
        assert small == Rejected((TooSmall(1),))
        assert large == Rejected((TooLarge(1),))
        assert (small.errors[0].minimum, large.errors[0].maximum) == (1, 1)
        day = DateField(minimum=date(2027, 1, 1))
        assert day.validate("today") == Rejected((WrongType(),))
        assert day.validate(NOON) == Rejected((WrongType(),))
        moment = DateTimeField().validate(gone())
        assert moment == Rejected((WrongType(),))

    assert said(make) == "made"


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
    found = tried(lambda: problems(Loose(), good=(1,), wrong=("1",)))
    assert type(found) is tuple
    assert "wrong value 1: accepted" in found


def test_what_is_carried_and_what_can_change() -> None:
    class Inner(Enum):
        A = 1

    class Outer(Enum):
        B = Inner.A

    class Listed(Enum):
        C = []  # noqa: RUF012

    assert tried(lambda: ChoiceField(choices=Outer).validate(Outer.B)) == Accepted(
        Outer.B
    )
    assert said(lambda: ChoiceField(choices=Listed)) == (
        "DefinitionError: choices: must hold only what can't change"
    )
    assert tried(lambda: hash(ChoiceField(choices=Inner))) == hash((Inner,))
    assert tried(lambda: cannot_change(gone())) is False
    assert tried(lambda: cannot_change([1])) is False
    assert tried(lambda: cannot_change((1, [2]))) is False
    assert tried(lambda: makes_unchangeable(1)) is False


def test_settings_that_are_refused() -> None:
    kinds = tried(lambda: Kinds(BUILT_IN))
    assert type(kinds) is Kinds
    refused = tried(lambda: kinds.build("text", {}))
    assert type(refused) is Rejected
    assert_fixed(kinds)
    assert (
        said(
            lambda: KindWithSettings("a.b", int, lambda _: TextField(max_length=1))  # type: ignore[type-var]
        )
        == "DefinitionError: a.b: must have a record of settings"
    )
