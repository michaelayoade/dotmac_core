"""The native road: a record declared as a class."""

import importlib.util
import sys
import typing
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from inspect import get_annotations
from typing import override
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, tried

from dotmac_core import schema
from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declaration, Declared, field, is_declared
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.schema import (
    Member,
    Record,
    Refused,
    Schema,
    UnknownField,
    schema_of,
)
from dotmac_core.text_field import IsEmpty, TextField
from dotmac_core.uuid_field import UuidField
from dotmac_core.values import Value, Values

NAME = TextField(max_length=9)


class Example(Record):
    """The description of the class is allowed."""

    size: Declared[int] = field(IntegerField())
    name: Declared[str] = field(NAME)
    note: Declared[str | None] = field(Nullable(NAME))
    text: Declared[str] = field(NAME, default="x")
    both: Declared[str | None] = field(Nullable(NAME), default="y")


def test_a_schema_holds_the_fields_as_they_were_written() -> None:
    assert schema_of(Example) == Schema(
        name="Example",
        members=(
            Member("size", IntegerField()),
            Member("name", NAME),
            Member("note", Nullable(NAME)),
            Member("text", NAME, default="x"),
            Member("both", Nullable(NAME), default="y"),
        ),
    )
    assert schema_of(Example).members[1].field is NAME


def test_on_the_class_a_name_is_its_declaration() -> None:
    assert isinstance(Example.name, Declaration)
    assert Example.name.field is NAME
    assert Example.name.default is MISSING
    assert Example.text.default == "x"


def test_a_kind_says_whether_a_value_of_its_type_obeys() -> None:
    assert NAME.accepts("a")
    assert not NAME.accepts("")
    assert Nullable(NAME).accepts(None)


def test_the_type_checkers_are_told_how_a_record_is_made() -> None:
    told = Record.__dataclass_transform__
    assert told["field_specifiers"] == (field,)
    assert told["kw_only_default"]
    assert told["frozen_default"]


def test_a_field_may_be_reused_in_many_records() -> None:
    class Other(Record):
        name: Declared[str] = field(NAME)
        more: Declared[str] = field(NAME)

    assert schema_of(Other).members == (Member("name", NAME), Member("more", NAME))
    assert schema_of(Example).name == "Example"


# Wrong definitions: each is a class statement of its own.


class Custom(FieldType[str, str]):
    """A kind that can be changed."""

    limit = 1

    @property
    def value_type(self) -> type[str]:
        return str

    def validate(self, value: object) -> Accepted[str] | Rejected[str]:
        return Accepted("a") if value else Rejected(("no",))


class Holder:
    """Nothing special."""


def helper() -> Declared[str]:
    return field(NAME)


PREPARED = field(NAME)
#: The body of a class that no class statement fills.
BODY = {"__annotations__": {"name": Declared[str]}, "name": field(NAME)}
MAKER = type(Record)


def no_field() -> None:
    class Wrong(Record):
        """Only words."""


def no_type() -> None:
    class Wrong(Record):
        name = field(NAME)


def only_a_type() -> None:
    class Wrong(Record):
        name: Declared[str]


def plain_value() -> None:
    class Wrong(Record):
        name: str = "a"


def without_a_class_statement() -> None:
    MAKER("Wrong", (Record,), BODY)


def without_factory() -> None:
    class Wrong(Record):
        name: Declared[str] = NAME


def other_type() -> None:
    class Wrong(Record):
        name: Declared[int] = field(NAME)


def wider_type() -> None:
    class Wrong(Record):
        name: Declared[str | None] = field(NAME)


def wider_type_with_default() -> None:
    class Wrong(Record):
        name: Declared[str | None] = field(NAME, default="x")


OPTIONAL_NAME = Nullable(NAME)
NUMBER = IntegerField()
CUSTOM = Custom()
OPTIONAL_CUSTOM = Nullable(Custom())
SHORT_TEXT = TextField(max_length=9)


def narrower_type() -> None:
    class Wrong(Record):
        name: Declared[str] = field(OPTIONAL_NAME)


def bare_type() -> None:
    class Wrong(Record):
        name: Declared = field(NAME)


def not_declared() -> None:
    class Wrong(Record):
        name: str = field(NAME)


def other_brackets() -> None:
    class Wrong(Record):
        name: list[str] = field(NAME)


def not_declared_as_text() -> None:
    class Wrong(Record):
        name: "Other[str]" = field(NAME)


def prepared_elsewhere() -> None:
    class Wrong(Record):
        name: Declared[str] = PREPARED


def by_a_helper() -> None:
    class Wrong(Record):
        name: Declared[str] = helper()


def from_another_record() -> None:
    class Wrong(Record):
        name: Declared[str] = Example.name


def twice_in_one() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)
        more: Declared[str] = name


def from_a_namesake() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)

    first = Wrong

    class Wrong(Record):
        name: Declared[str] = first.name


def from_the_same_statement() -> None:
    kept = None
    for _ in (1, 2):

        class Wrong(Record):
            name: Declared[str] = kept or field(NAME)

        kept = Wrong.name


def declared_again() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)
        name: Declared[str] = field(NAME, default="x")


def declared_over_something() -> None:
    class Wrong(Record):
        name = 1
        name: Declared[str] = field(NAME)


def something_over_declared() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)
        name = 1


def pythons_own_name() -> None:
    class Wrong(Record):
        __doc__: Declared[str] = field(NAME)
        name: Declared[str] = field(NAME)


def pythons_own_name_without_type() -> None:
    class Wrong(Record):
        __doc__ = field(NAME)
        name: Declared[str] = field(NAME)


def declared_slots() -> None:
    class Wrong(Record):
        __slots__: Declared[str] = field(NAME)


def pythons_own_name_by_a_detour() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)
        locals().update(__doc__=field(NAME))


def pythons_own_name_with_a_type() -> None:
    class Wrong(Record):
        """Words."""

        __doc__: str
        name: Declared[str] = field(NAME)


def bare_type_as_text() -> None:
    class Wrong(Record):
        name: "Declared" = field(NAME)


def wrong_default() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME, default="")


def null_default() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME, default=None)


def truth_as_number() -> None:
    class Wrong(Record):
        name: Declared[int] = field(NUMBER, default=True)


def unknown_kind() -> None:
    class Wrong(Record):
        name: Declared[str] = field(CUSTOM)


def unknown_kind_inside() -> None:
    class Wrong(Record):
        name: Declared[str | None] = field(OPTIONAL_CUSTOM)


def no_kind() -> None:
    class Wrong(Record):
        name: Declared[str] = field("text")


def underscore() -> None:
    class Wrong(Record):
        _name: Declared[str] = field(NAME)


def not_ascii() -> None:
    class Wrong(Record):
        größe: Declared[str] = field(NAME)


def another_value() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)
        limit = 5


def a_method() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)

        def act(self) -> None: ...


def own_making() -> None:
    class Wrong(Record):
        name: Declared[str] = field(NAME)

        def __init__(self) -> None: ...


def slots() -> None:
    class Wrong(Record):
        __slots__ = ()
        name: Declared[str] = field(NAME)


def on_another_record() -> None:
    class Wrong(Example):
        more: Declared[str] = field(NAME)


def with_a_second_base() -> None:
    class Wrong(Record, Holder):
        more: Declared[str] = field(NAME)


def with_a_second_base_of_python() -> None:
    class Wrong(Record, list):
        more: Declared[str] = field(NAME)


DECLARED = "must be declared with field(...)"
HERE = "must be made by field(...) in this class itself"
ONCE = "must be there once"
AGAIN = "must not be used a second time"
TEXT = "must have its type written as Declared[str]"
NULL = "must have its type written as Declared[str | None]"
DEFAULT = "the default must be a value that the field accepts"
KIND = "must be a field that can't change"
NAMED = "must be ASCII letters, digits and _, starting with a letter"
STANDS = "must stand directly on Record"


@pytest.mark.parametrize(
    ("define", "message"),
    [
        (no_field, "Wrong: must have a field"),
        (no_type, f"name: {TEXT}"),
        (only_a_type, f"name: {DECLARED}"),
        (plain_value, f"name: {DECLARED}"),
        (without_a_class_statement, f"name: {HERE}"),
        (without_factory, f"name: {DECLARED}"),
        (other_type, f"name: {TEXT}"),
        (wider_type, f"name: {TEXT}"),
        (wider_type_with_default, f"name: {TEXT}"),
        (narrower_type, f"name: {NULL}"),
        (bare_type, f"name: {TEXT}"),
        (not_declared, f"name: {TEXT}"),
        (other_brackets, f"name: {TEXT}"),
        (not_declared_as_text, f"name: {TEXT}"),
        (prepared_elsewhere, f"name: {HERE}"),
        (by_a_helper, f"name: {HERE}"),
        (from_another_record, f"name: {HERE}"),
        (twice_in_one, f"more: {AGAIN}"),
        (from_a_namesake, f"name: {HERE}"),
        (from_the_same_statement, f"name: {HERE}"),
        (declared_again, f"name: {ONCE}"),
        (declared_over_something, f"name: {ONCE}"),
        (something_over_declared, f"name: {ONCE}"),
        (pythons_own_name, f"__doc__: {NAMED}"),
        (pythons_own_name_without_type, f"__doc__: {NAMED}"),
        (declared_slots, f"__slots__: {NAMED}"),
        (pythons_own_name_by_a_detour, f"__doc__: {NAMED}"),
        (pythons_own_name_with_a_type, f"__doc__: {DECLARED}"),
        (bare_type_as_text, f"name: {TEXT}"),
        (wrong_default, f"name: {DEFAULT}"),
        (null_default, f"name: {DEFAULT}"),
        (truth_as_number, f"name: {DEFAULT}"),
        (unknown_kind, f"name: {KIND}"),
        (unknown_kind_inside, f"name: {KIND}"),
        (no_kind, "name: must be a field"),
        (underscore, f"_name: {NAMED}"),
        (not_ascii, f"größe: {NAMED}"),
        (another_value, f"limit: {DECLARED}"),
        (a_method, f"act: {DECLARED}"),
        (own_making, f"__init__: {DECLARED}"),
        (slots, f"__slots__: {DECLARED}"),
        (on_another_record, f"Wrong: {STANDS}"),
        (with_a_second_base, f"Wrong: {STANDS}"),
        (with_a_second_base_of_python, f"Wrong: {STANDS}"),
    ],
    ids=lambda one: getattr(one, "__name__", ""),
)
def test_a_wrong_definition_is_refused(
    define: Callable[[], None], message: str
) -> None:
    refused = tried(define)
    assert isinstance(refused, DefinitionError)
    assert str(refused) == message


def test_the_written_type_may_be_text() -> None:
    class Made(Record):
        name: "Declared[str]" = field(NAME)
        note: "declared.Declared[a.B | None]" = field(Nullable(NAME))

    assert [one.name for one in schema_of(Made).members] == ["name", "note"]


def test_what_python_adds_to_a_class_is_no_member() -> None:
    class Made(Record):
        __firstlineno__ = 1
        __static_attributes__ = ()
        name: Declared[str] = field(NAME)

    assert schema_of(Made).members == (Member("name", NAME),)


def test_a_finished_definition_stays_as_it_is() -> None:
    said = r"^a finished record stays as it is$"
    before = Example.name
    with pytest.raises(AttributeError, match=said):
        Example.name = NAME
    with pytest.raises(AttributeError, match=said):
        Example.more = NAME
    with pytest.raises(AttributeError, match=said):
        del Example.name
    assert Example.name is before
    with pytest.raises(AttributeError, match=said):
        Example.__dataclass_transform__ = None


def test_changing_the_written_types_afterwards_changes_nothing() -> None:
    class Made(Record):
        name: Declared[str] = field(NAME)

    before = Schema("Made", (Member("name", NAME),))
    get_annotations(Made)["name"] = int
    assert schema_of(Made) == before
    assert schema_of(Made).validate({"name": "a"}) == before.validate({"name": "a"})


@pytest.mark.parametrize(
    "name", ["__init__", "__schema__", "more", "__dataclass_transform__"]
)
def test_record_itself_stays_as_it_is(name: str) -> None:
    said = r"^a finished record stays as it is$"
    with pytest.raises(AttributeError, match=said):
        setattr(Record, name, None)
    with pytest.raises(AttributeError, match=said):
        delattr(Record, name)


# Values.

GOOD = {"size": 1, "name": "a", "note": "n"}


def test_values_that_obey_come_in_the_order_of_the_schema() -> None:
    given = {"both": "b", "text": "t", "note": "n", "name": "a", "size": 1}
    assert schema_of(Example).validate(given) == Accepted(
        Values(
            (
                Value("size", 1, given=True),
                Value("name", "a", given=True),
                Value("note", "n", given=True),
                Value("text", "t", given=True),
                Value("both", "b", given=True),
            )
        )
    )


@pytest.mark.parametrize(
    ("given", "text", "both"),
    [
        ({}, ("x", False), ("y", False)),
        ({"text": MISSING, "both": MISSING}, ("x", False), ("y", False)),
        ({"both": None}, ("x", False), (None, True)),
        ({"text": "x", "both": "y"}, ("x", True), ("y", True)),
        ({"text": "t", "both": "b"}, ("t", True), ("b", True)),
    ],
)
def test_missing_null_and_default_stay_apart(
    given: dict[str, object], text: tuple[object, bool], both: tuple[object, bool]
) -> None:
    outcome = schema_of(Example).validate(GOOD | given)
    assert isinstance(outcome, Accepted)
    found = {one.name: (one.value, one.given) for one in outcome.value.items}
    assert found["text"] == text
    assert found["both"] == both


def test_null_must_be_said_and_a_default_is_no_null() -> None:
    schema = schema_of(Example)
    assert schema.validate({"size": 1, "name": "a"}) == Rejected(
        (Refused("note", (IsMissing(),)),)
    )
    assert schema.validate(GOOD | {"text": None}) == Rejected(
        (Refused("text", (IsNull(),)),)
    )
    outcome = schema.validate(GOOD | {"note": None})
    assert isinstance(outcome, Accepted)
    assert outcome.value.items[2] == Value("note", None, given=True)


def test_everything_wrong_is_told_at_once() -> None:
    given = {"more": 1, "note": "", "text": None, "size": "1", "other": None}
    assert schema_of(Example).validate(given) == Rejected(
        (
            Refused("size", (WrongType(),)),
            Refused("name", (IsMissing(),)),
            Refused("note", (IsEmpty(),)),
            Refused("text", (IsNull(),)),
            UnknownField("more"),
            UnknownField("other"),
        )
    )


def test_a_schema_shows_what_it_holds() -> None:
    members = schema_of(Example).members
    assert [
        (one.name, one.value_type, one.required, one.takes_null, one.default)
        for one in members
    ] == [
        ("size", int, True, False, MISSING),
        ("name", str, True, False, MISSING),
        ("note", str, True, True, MISSING),
        ("text", str, False, False, "x"),
        ("both", str, False, True, "y"),
    ]
    assert [one.basic for one in members[1:]] == [NAME] * 4
    assert members[2].basic.max_length == 9


def test_a_default_of_null_is_a_default() -> None:
    member = Member("text", Nullable(NAME), default=None)
    assert member.default is None
    assert not member.required


class State(Enum):
    OPEN = "open"


@pytest.mark.parametrize(
    ("kind", "value_type", "value"),
    [
        (NAME, str, "a"),
        (IntegerField(), int, 0),
        (DecimalField(max_digits=1, decimal_places=0), Decimal, Decimal(1)),
        (BooleanField(), bool, False),
        (DateField(), date, date(2026, 1, 1)),
        (DateTimeField(), datetime, datetime(2026, 1, 1, tzinfo=UTC)),
        (UuidField(), UUID, UUID(int=0)),
        (ChoiceField(choices=State), State, State.OPEN),
    ],
    ids=lambda one: type(one).__name__,
)
def test_every_kind_works_in_every_form(
    kind: object, value_type: type, value: object
) -> None:
    for around in (kind, Nullable(kind)):
        plain = Member("name", around)
        preset = Member("name", around, default=value)
        for one in (plain, preset):
            assert one.value_type is value_type
            assert one.basic is kind
            assert one.validate(value) == Accepted(value)
        assert plain.validate(MISSING) == Rejected((IsMissing(),))
        assert preset.validate(MISSING) == Accepted(value)


def test_a_schema_keeps_the_choices_it_was_declared_with() -> None:
    door = Enum("Door", {"OPEN": "open"})
    for kind in (ChoiceField(choices=door), Nullable(ChoiceField(choices=door))):
        required = Schema("Made", (Member("door", kind),))
        preset = Schema("Made", (Member("door", kind, default=door["OPEN"]),))
        door._member_map_["MORE"] = MISSING
        assert required.validate({}) == Rejected((Refused("door", (IsMissing(),)),))
        assert required.validate({"door": MISSING}) == required.validate({})
        assert preset.validate({}) == Accepted(
            Values((Value("door", door["OPEN"], given=False),))
        )
        del door._member_map_["MORE"]


# What isn't there yet, and what never changes.


def test_record_itself_has_no_schema() -> None:
    with pytest.raises(DefinitionError) as refused:
        schema_of(Record)
    assert str(refused.value) == "Record: must have a field"


def test_trying_to_reuse_a_declaration_leaves_it_as_it_was() -> None:
    with pytest.raises(DefinitionError):

        class Wrong(Record):
            other: Declared[str] = Example.name

    assert Example(size=1, name="a", note=None).name == "a"


def test_a_declaration_gives_and_takes_no_value_through_an_object() -> None:
    class Holder:
        name = field(NAME)

    holder = Holder()
    with pytest.raises(AttributeError, match=r"^only a record holds values$"):
        _ = holder.name
    holder_made = Holder()
    with pytest.raises(AttributeError, match=r"^a value can't be set$"):
        holder_made.name = "a"


def test_a_default_is_always_named() -> None:
    with pytest.raises(TypeError):
        field(NAME, "x")


@pytest.mark.parametrize(
    "answer",
    [
        schema_of(Example),
        schema_of(Example).members[0],
        Example.name,
        Values(()),
        Value("a", 1, given=True),
        Refused("a", ()),
        UnknownField("a"),
    ],
    ids=lambda one: type(one).__name__,
)
def test_nothing_can_be_changed(answer: object) -> None:
    assert_fixed(answer)


def _claiming(other: type[object], base: type[type]) -> type[type]:
    """Give a metaclass whose classes call themselves ``other``."""

    class Meta(base):
        def __eq__(cls, one: object) -> bool:  # noqa: N805 - a metaclass
            return cls is one or one is other

        @override
        def __hash__(cls) -> int:  # noqa: N805 - a metaclass
            return hash(other)

    return Meta


def test_what_only_claims_to_be_a_field_stays_outside() -> None:
    @dataclass(frozen=True)
    class Plain:
        value_type = int
        written_type = int

    class Genuine(FieldType[int, str], metaclass=_claiming(Plain, type(FieldType))):
        pass

    # Python now remembers the answer about ``Genuine`` for ``Plain`` too.
    assert issubclass(Genuine, FieldType)
    plain_made = Plain()
    with pytest.raises(DefinitionError) as refused:
        Member("x", plain_made)
    assert str(refused.value) == "x: must be a field"
    plain_3 = Plain()
    with pytest.raises(DefinitionError) as refused:
        Nullable(plain_3)
    assert str(refused.value) == "field: must be a field"


def test_a_class_that_is_only_registered_is_no_field() -> None:
    @dataclass(frozen=True)
    class Registered:
        value_type = int
        written_type = int

    FieldType.register(Registered)
    registered = Registered()
    with pytest.raises(DefinitionError) as refused:
        Member("x", registered)
    assert str(refused.value) == "x: must be a field"


def test_a_record_class_that_claims_to_be_record_is_no_base() -> None:
    class Base(Record, metaclass=_claiming(Record, type(Record))):
        name: Declared[str] = field(NAME)

    with pytest.raises(DefinitionError) as refused:

        class Below(Base):
            pass

    assert str(refused.value) == "Below: must stand directly on Record"


class Word(str):
    """An honest subclass of a text."""

    __slots__ = ()


class Words(dict[str, object]):
    pass


class Members(tuple[Member, ...]):
    __slots__ = ()


class MoreMember(Member):
    pass


class MoreDeclaration(Declaration[str, str]):
    pass


def test_exactly_a_declaration() -> None:
    assert not is_declared(MoreDeclaration(TextField(max_length=1), MISSING, None))


@pytest.mark.parametrize(
    ("name", "members", "said"),
    [
        (Word("Example"), None, "Example: must be a name"),
        ("Example", Members, "Example: must have a tuple of members"),
        ("Example", MoreMember, "Example: must have a tuple of members"),
    ],
    ids=["name", "tuple", "member"],
)
def test_a_schema_takes_exact_classes(
    name: str, members: type | None, said: str
) -> None:
    own = schema_of(Example).members
    given: object = own
    if members is Members:
        given = Members(own)
    if members is MoreMember:
        given = (MoreMember("name", TextField(max_length=1)),)
    with pytest.raises(DefinitionError) as wrong:
        Schema(name, given)
    assert str(wrong.value) == said


WORDS = Words(name=Declared[str])


def test_the_written_types_are_exactly_a_dictionary() -> None:
    def make() -> None:
        class Odd(Record):
            __annotations__ = WORDS
            name = field(SHORT_TEXT)

    wrong = tried(make)
    assert isinstance(wrong, DefinitionError)
    assert wrong.setting == "name"


def test_a_source_is_found_by_an_equal_text() -> None:
    own = schema_of(Example)
    full = own.extended(
        "hr", Schema("More", (Member("grade", TextField(max_length=1)),))
    )
    assert [one.name for one in full.part(anew("hr"))] == ["grade"]


def test_the_one_name_that_python_sets_may_be_an_equal_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``Record`` is decorated once, so the module is loaded a second time.

    ``setattr`` interns the name, so the method of the class of ``Record`` is
    asked directly.
    """

    def decorator(**_: object) -> Callable[[type], type]:
        def decorate(kind: type) -> type:
            type(kind).__setattr__(kind, anew("__dataclass_transform__"), {})
            return kind

        return decorate

    monkeypatch.setattr(typing, "dataclass_transform", decorator)
    spec = importlib.util.spec_from_file_location("loaded_again", schema.__file__)
    assert spec is not None
    assert spec.loader is not None
    again = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, again)
    spec.loader.exec_module(again)
    assert vars(again.Record)["__dataclass_transform__"] == {}
