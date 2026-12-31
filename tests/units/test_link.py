"""A field that points to a record."""

import copy
import keyword
import weakref
from collections.abc import Callable
from dataclasses import FrozenInstanceError, dataclass, replace
from enum import Enum
from operator import getitem
from typing import (
    Annotated,
    Any,
    ClassVar,
    ForwardRef,
    TypeVar,
    TypeVarTuple,
    final,
    get_args,
    override,
)
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, gives, read, said

from dotmac_core.conformance import problems
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.link import (
    Link,
    LinkFault,
    OnDelete,
    WrongTarget,
    link_of,
    may_be_null,
)
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Refused,
    Schema,
    schema_of,
)
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import Spelling


class Node(Record):
    parent: Declared[Ref["Node"] | None] = field(
        Nullable(Link("sample.node", Ref["Node"])), default=None
    )


class Item(Record):
    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))


class Wife(Record):
    husband: Declared[Ref["Husband"]] = field(Link("sample.husband", Ref["Husband"]))


class Husband(Record):
    wife: Declared[Ref[Wife]] = field(Link("sample.wife", Ref[Wife]))


class Text(Record):
    name: Declared[str] = field(TextField(max_length=9))


NODE = define("sample.node", 1, Node).doctype
TWIN = define("sample.twin", 1, Node).doctype
WIFE = define("sample.wife", 1, Wife).doctype
HUSBAND = define("sample.husband", 1, Husband).doctype
SEVEN = UUID(int=7)
ONE = Ref(NODE, SEVEN)
#: The same record class under another key.
OTHER = Ref(TWIN, SEVEN)
LINK = Link("sample.node", Ref[Node])
LATER = Link("sample.node", Ref["Node"])
ANY = Link("sample.node", Ref[Record])


def refused(value: object) -> object:
    answer = LINK.validate(value)
    assert isinstance(answer, Rejected)
    return answer.errors


def test_a_link_to_itself_may_be_left_empty() -> None:
    assert Node().parent is None
    assert Node(parent=None).parent is None
    assert Node(parent=ONE).parent is ONE


def test_two_classes_may_point_to_each_other() -> None:
    husband = Ref(HUSBAND, SEVEN)
    wife = Ref(WIFE, SEVEN)
    assert Wife(husband=husband).husband is husband
    assert Husband(wife=wife).wife is wife


def test_it_takes_data_and_fields_from_elsewhere() -> None:
    answer = record_from(Item, {"node": ONE})
    assert isinstance(answer, Accepted)
    assert answer.value.node is ONE
    made = Schema("Made", (Member("to", ANY),))
    schema = schema_of(Text).extended("hr", schema_of(Item)).extended("x", made)
    given: dict[str, object] = {"name": "a", "hr.node": ONE, "x.to": ONE}
    full = record_from(Text, given, schema)
    assert isinstance(full, Accepted)
    assert values_of(full.value).of("x.to") is ONE
    wrong = record_from(Text, {**given, "x.to": OTHER}, schema)
    assert wrong == Rejected((Refused("x.to", (WrongTarget("sample.node"),)),))


@pytest.mark.parametrize("link", [LINK, LATER, ANY], ids=["class", "name", "any"])
def test_it_keeps_the_rules_of_every_kind(link: FieldType[object, object]) -> None:
    assert problems(link, good=(ONE,), wrong=(OTHER, SEVEN)) == ()


def test_it_says_what_it_was_given() -> None:
    assert (LINK.target, LINK.to, LINK.on_delete) == (
        "sample.node",
        Node,
        OnDelete.RESTRICT,
    )
    assert LATER.to == "Node"
    assert ANY.to is Record
    assert LINK.value_type is Ref
    assert LINK.written_type == Ref[Node]
    assert LATER.written_type == Ref["Node"]
    assert Link("sample.node", Ref[Node], on_delete=OnDelete.RESTRICT) == LINK


def test_there_is_one_rule_for_deleting() -> None:
    assert [(one.name, one.value) for one in OnDelete] == [("RESTRICT", "restrict")]


def test_it_is_equal_by_all_three() -> None:
    same = Link("sample.node", Ref[Node])
    assert same == LINK
    assert hash(same) == hash(LINK)
    assert Link("sample.twin", Ref[Node]) != LINK
    assert LATER != LINK
    assert ANY != LINK
    assert Link("sample.node", Ref["Node"]) == LATER


def test_it_never_changes() -> None:
    assert_fixed(LINK)
    assert_fixed(WrongTarget("sample.node"))
    assert copy.copy(LINK) == LINK
    assert copy.deepcopy(LINK) == LINK
    with pytest.raises(TypeError):
        replace(LINK, target="sample.twin")
    written = Ref[Text]
    with pytest.raises(TypeError):
        replace(LINK, written=written)


@pytest.mark.parametrize(
    ("kind", "link", "null"),
    [
        (LINK, LINK, False),
        (Nullable(LINK), LINK, True),
        (TextField(max_length=9), None, False),
        (Nullable(TextField(max_length=9)), None, True),
    ],
    ids=["plain", "nullable", "text", "nullable text"],
)
def test_what_can_be_asked_of_a_member(
    kind: FieldType[object, object], link: object, null: object
) -> None:
    member = Member("one", kind)
    assert link_of(member) is link
    assert may_be_null(member) is null


@pytest.mark.parametrize("revision", [1, 2], ids=["same", "later"])
def test_another_revision_or_more_fields_change_nothing(revision: int) -> None:
    schema = schema_of(Node).extended("hr", schema_of(Text))
    later = define("sample.node", revision, Node, schema=schema).doctype
    assert Item(node=Ref(later, SEVEN)).node == ONE


def test_an_unknown_key_is_fine_here() -> None:
    assert Link("nowhere.nothing", Ref["Nothing"]).to == "Nothing"


@final
@dataclass(frozen=True)
class Counted(FieldType[str, Absence]):
    """A kind from outside that counts what it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[str]:
        self.asked.append("value_type")
        return str

    @property
    @override
    def basic(self) -> "Counted":
        self.asked.append("basic")
        return self

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
        self.asked.append(value)
        return Accepted(value) if type(value) is str else absence(value)


def test_asking_about_a_link_asks_no_kind_anything() -> None:
    members = (Member("one", Counted()), Member("two", Nullable(Counted())))
    Counted.asked.clear()
    assert [(link_of(one), may_be_null(one)) for one in members] == [
        (None, False),
        (None, True),
    ]
    assert Counted.asked == []


@pytest.mark.parametrize(
    "value",
    [OTHER, Ref(WIFE, SEVEN)],
    ids=["the same class", "another class"],
)
def test_a_reference_to_another_doctype_is_refused(value: object) -> None:
    assert refused(value) == (WrongTarget("sample.node"),)
    with pytest.raises(RecordError):
        Item(node=value)
    fault = Refused("node", (WrongTarget("sample.node"),))
    assert record_from(Item, {"node": value}) == Rejected((fault,))
    with pytest.raises(DefinitionError) as wrong:
        Member("node", LINK, default=value)
    assert str(wrong.value) == (
        "node: the default must be a value that the field accepts"
    )


class Gone:
    """Something that can be gone."""


class Unshown:
    """Fails when it is asked for its text."""

    @override
    def __str__(self) -> str:
        raise RuntimeError

    @override
    def __repr__(self) -> str:
        raise RuntimeError


class StandIn:
    """Says that it is what it isn't."""

    def __init__(self, claimed: object) -> None:
        self.claimed = claimed

    @property
    @override
    def __class__(self) -> type:
        return type(self.claimed)


def gone() -> object:
    return weakref.proxy(Gone())


#: Made when needed: pytest can't hold the one that is gone.
ODD: dict[str, Callable[[], object]] = {
    "gone": gone,
    "long": lambda: 10**5000,
    "unshown": Unshown,
}


@pytest.mark.parametrize(
    "make",
    [
        lambda: SEVEN,
        lambda: "sample.node",
        Node,
        lambda: NODE.schema,
        lambda: ONE.at(NODE, 1, Node()),
        lambda: StandIn(ONE),
        *ODD.values(),
    ],
    ids=["uuid", "text", "record", "schema", "snapshot", "stand-in", *ODD],
)
def test_what_is_no_reference_is_refused(make: Callable[[], object]) -> None:
    assert refused(make()) == (WrongType(),)


def test_nothing_is_not_a_reference() -> None:
    assert refused(None) == (IsNull(),)
    with pytest.raises(RecordError) as missing:
        Item()
    assert missing.value.errors == (Refused("node", (IsMissing(),)),)


class Another(Enum):
    RESTRICT = "restrict"


def wrong_link(target: object, written: object, on_delete: object) -> str:
    with pytest.raises(DefinitionError) as wrong:
        Link(target, written, on_delete=on_delete)
    return str(wrong.value)


@pytest.mark.parametrize(
    ("target", "shown"),
    [
        ("node", "node"),
        ("a.b.c", "a.b.c"),
        ("", ""),
        (None, "None"),
        (10**5000, "int"),
        (Unshown(), "Unshown"),
    ],
    ids=["one part", "three parts", "empty", "none", "long", "unshown"],
)
def test_a_wrong_target_is_refused(target: object, shown: str) -> None:
    said = wrong_link(target, Ref[Node], OnDelete.RESTRICT)
    assert said == f"{shown}: must be an owner and a name"


def test_a_target_that_is_gone_is_refused() -> None:
    said = wrong_link(gone(), Ref[Node], OnDelete.RESTRICT)
    assert said == "ProxyType: must be an owner and a name"


@pytest.mark.parametrize(
    "make",
    [
        lambda: Ref,
        lambda: Node,
        lambda: Ref[int],
        lambda: Ref["a.Node"],
        lambda: Ref["list[Node]"],
        lambda: Ref[Node | Text],
        lambda: list[Node],
        lambda: Declared[Node],
        lambda: "Ref[Node]",
        lambda: None,
        lambda: StandIn(Ref[Node]),
        *ODD.values(),
    ],
    ids=[
        "bare",
        "a record",
        "int",
        "a path",
        "brackets between quotes",
        "two classes",
        "a list",
        "another alias",
        "text",
        "none",
        "stand-in",
        *ODD,
    ],
)
def test_what_is_not_written_as_a_ref_is_refused(make: Callable[[], object]) -> None:
    said = wrong_link("sample.node", make(), OnDelete.RESTRICT)
    assert said == "sample.node: must be written as Ref[...]"


@pytest.mark.parametrize(
    "make",
    [
        lambda: "restrict",
        lambda: "cascade",
        lambda: None,
        lambda: Another.RESTRICT,
        *ODD.values(),
    ],
    ids=["its text", "cascade", "none", "another enumeration", *ODD],
)
def test_another_rule_for_deleting_is_refused(make: Callable[[], object]) -> None:
    said = wrong_link("sample.node", Ref[Node], make())
    assert said == "sample.node: must have a supported rule for deleting"


Many = TypeVarTuple("Many")
One = TypeVar("One", bound=Record)
#: What Python itself makes of ``Ref[...]``, to make other forms of it.
Alias = type(Ref[Node])


@pytest.mark.parametrize(
    "make",
    [
        lambda: Ref[*Many][Node, Text],
        lambda: Ref[*Many][()],
        lambda: Ref[*Many],
        lambda: Alias(Ref, (Node, Text)),
        lambda: Alias(Ref, ()),
        lambda: Alias(list, (Node,)),
        lambda: Ref[*tuple[Node]],
        lambda: Ref[One],
        lambda: Ref[Annotated[Node, "a"]],
        lambda: Annotated[Ref[Node], "a"],
        lambda: Ref[Node | None],
        lambda: Ref[Ref[Node]],
        lambda: Ref[type[Node]],
        lambda: Ref[Any],
        lambda: Ref[None],
        lambda: Ref[...],
        lambda: Ref[ForwardRef("Node", module="elsewhere")],
    ],
    ids=[
        "two parts",
        "no part",
        "parts not said",
        "made with two",
        "made with none",
        "another class of alias",
        "an unpacked tuple",
        "a type variable",
        "annotated inside",
        "annotated outside",
        "null inside",
        "a ref inside",
        "a class of a class",
        "anything",
        "none",
        "dots",
        "a name of another module",
    ],
)
def test_another_shape_of_ref_is_refused(make: Callable[[], object]) -> None:
    said = wrong_link("sample.node", make(), OnDelete.RESTRICT)
    assert said == "sample.node: must be written as Ref[...]"


@pytest.mark.parametrize(
    "make",
    [lambda: Ref[*Many][Node], lambda: Ref[One][Node]],
    ids=["one part", "a variable filled in"],
)
def test_what_python_makes_into_the_plain_ref_is_taken(
    make: Callable[[], object],
) -> None:
    assert Link("sample.node", make()) == LINK


class Open(Record):
    to: Declared[Ref[Record]] = field(ANY)


@pytest.mark.parametrize(
    "value",
    [OTHER, Ref(WIFE, SEVEN)],
    ids=["the same class", "another class"],
)
def test_a_link_to_any_class_still_asks_the_key(value: object) -> None:
    assert Open(to=ONE).to is ONE
    fault = Refused("to", (WrongTarget("sample.node"),))
    with pytest.raises(RecordError) as built:
        Open(to=value)
    assert built.value.errors == (fault,)
    assert record_from(Open, {"to": value}) == Rejected((fault,))
    with pytest.raises(DefinitionError) as wrong:
        Member("to", ANY, default=value)
    assert str(wrong.value) == "to: the default must be a value that the field accepts"


@pytest.mark.parametrize("name", keyword.kwlist)
def test_a_keyword_between_quotes_is_no_class(name: str) -> None:
    if name not in ("False", "None", "True"):
        with pytest.raises(SyntaxError):  # Python doesn't write it itself
            Ref[name]
        return
    said = wrong_link("sample.node", Ref[name], OnDelete.RESTRICT)
    assert said == "sample.node: must be written as Ref[...]"


OPTIONAL_NODE_LINK = Nullable(Link("sample.node", Ref[Node]))
NODE_LINK = Link("sample.node", Ref[Node])
QUOTED_LINK = Link("sample.node", Ref["Node"])


def required_and_null() -> None:
    class Wrong(Record):
        node: Declared[Ref[Node]] = field(OPTIONAL_NODE_LINK)


def another_class() -> None:
    class Wrong(Record):
        node: Declared[Ref[Text]] = field(NODE_LINK)


def quotes_outside() -> None:
    class Wrong(Record):
        node: Declared[Ref["Node"]] = field(NODE_LINK)


def quotes_inside() -> None:
    class Wrong(Record):
        node: Declared[Ref[Node]] = field(QUOTED_LINK)


@pytest.mark.parametrize(
    "declare", [required_and_null, another_class, quotes_outside, quotes_inside]
)
def test_a_declaration_says_the_same_ref(declare: Callable[[], None]) -> None:
    with pytest.raises(DefinitionError) as wrong:
        declare()
    assert str(wrong.value).startswith("node: must have its type written as ")


@pytest.mark.parametrize(
    "make",
    [
        lambda: LINK,
        lambda: "node",
        lambda: None,
        lambda: StandIn(Member),
        *ODD.values(),
    ],
    ids=["a link", "text", "none", "stand-in", *ODD],
)
def test_what_is_no_member_is_refused(make: Callable[[], object]) -> None:
    for ask in (link_of, may_be_null):
        member = make()
        with pytest.raises(DefinitionError) as wrong:
            ask(member)
        assert str(wrong.value) == "member: must be a Member"


def test_a_link_says_the_ref_that_was_written_to_it() -> None:
    class Good(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Meta(type):
        """Calls its class the same as ``Good``, so Python's memory mixes them."""

        def __eq__(cls, other: object) -> bool:
            return cls is other or other is Good

        @override
        def __hash__(cls) -> int:
            return hash(Good)

    class Other(metaclass=Meta):
        pass

    original = Ref[Good]
    link = Link("sample.good", original)
    for number in range(300):  # until Python has forgotten ``Ref[Good]``
        Ref[f"Forgotten{number}"]
    assert get_args(Ref[Other])[0] is Other
    assert link.written_type is original
    assert copy.copy(link).written_type is original
    assert copy.deepcopy(link).written_type is original
    for number in range(300):
        Ref[f"Forgotten{number}"]


def test_only_a_link_keeps_a_spelling() -> None:
    with pytest.raises(TypeError, match=r"^only Link makes a spelling$"):
        Spelling()


def test_a_spelling_stays_and_is_not_shown() -> None:
    link = Link("sample.node", Ref[Record])
    spelling = getattr(link, "_written")  # noqa: B009 - it has no public name
    with pytest.raises(FrozenInstanceError):
        spelling.alias = int
    assert not hasattr(spelling, "__dict__")
    assert "Spelling" not in repr(link)


class Word(str):
    """An honest subclass of a text."""

    __slots__ = ()


@dataclass(frozen=True, init=False)
class MoreLink(Link[Node]):
    pass


@dataclass(frozen=True)
class MoreNullable(Nullable[Ref[Node], LinkFault]):
    pass


def test_a_name_between_quotes_is_exactly_a_text() -> None:
    # What Python stands for a name can still be made by hand.
    later = Ref[ForwardRef(Word("ByHand"))]
    words = wrong_link("sample.node", later, OnDelete.RESTRICT)
    assert words == "sample.node: must be written as Ref[...]"


class SubclassFirst(Record):
    """Its name is written by nothing but the test below."""

    name: Declared[str] = field(TextField(max_length=9))


class PlainFirst(Record):
    """Its name is written by nothing but the test below."""

    name: Declared[str] = field(TextField(max_length=9))


def innocent(name: str) -> None:
    """Write ``Ref["..."]`` as a module that knows nothing of the other does."""
    written = gives(getitem, Ref, name)
    plain = gives(Link, "sample.node", written)
    assert (type(plain.to), plain.to) == (str, name)
    optional = gives(Nullable, plain)
    assert optional.field is plain
    one = gives(Member, "one", plain)
    two = gives(Member, "two", optional, default=None)
    assert gives(link_of, two) is plain
    assert gives(Schema, "Innocent", (one, two)).members == (one, two)


def test_the_forms_that_python_keeps_apart_refuse_only_the_later_writer() -> None:
    """A known limit of D-095: nothing wrong is accepted."""
    comma = gives(getitem, Ref, (Word("CommaName"),))
    generic = gives(getitem, Ref, TypeVar("T"))
    applied = gives(getitem, generic, Word("GenericName"))
    later = (
        (comma, gives(getitem, Ref, ("CommaName",))),
        (applied, gives(getitem, generic, "GenericName")),
    )
    for first, second in later:
        assert second is first
        words = "DefinitionError: sample.node: must be written as Ref[...]"
        assert said(Link, "sample.node", second) == words
    for name in ("CommaName", "GenericName"):
        link = gives(Link, "sample.node", gives(getitem, Ref, name))
        assert (type(link.to), link.to) == (str, name)


def test_another_way_of_writing_a_name_disturbs_no_innocent_one() -> None:
    words = "DefinitionError: Ref: must be written with a record class or its name"
    assert said(getitem, Ref, Word("SubclassFirst")) == words
    innocent("SubclassFirst")

    class First(Record):
        one: Declared[Ref["SubclassFirst"]] = field(
            Link("sample.node", Ref["SubclassFirst"])
        )
        two: Declared[Ref["SubclassFirst"] | None] = field(
            Nullable(Link("sample.node", Ref["SubclassFirst"])), default=None
        )

    innocent("PlainFirst")
    assert said(getitem, Ref, Word("PlainFirst")) == words
    innocent("PlainFirst")

    class Second(Record):
        one: Declared[Ref["PlainFirst"]] = field(Link("sample.node", Ref["PlainFirst"]))
        two: Declared[Ref["PlainFirst"] | None] = field(
            Nullable(Link("sample.node", Ref["PlainFirst"])), default=None
        )

    assert [member.name for member in schema_of(First).members] == ["one", "two"]
    assert [member.name for member in schema_of(Second).members] == ["one", "two"]


@pytest.mark.parametrize(
    "kind",
    [MoreLink("sample.node", Ref[Node]), MoreNullable(LINK)],
    ids=["link", "nullable"],
)
def test_a_class_built_on_a_link_or_nullable_is_none(
    kind: FieldType[object, object],
) -> None:
    member = Member("node", kind)
    assert link_of(member) is None
    assert not may_be_null(member)


def test_a_key_made_at_runtime_is_the_same_target() -> None:
    other = define(anew("sample.node"), 1, Node).doctype
    ref = Ref(other, SEVEN)
    assert LINK.validate(ref) == Accepted(ref)


@pytest.mark.parametrize("name", ["Étage", "名", "match", "type", "case", "_", "N1"])
def test_every_name_a_class_may_have_is_taken(name: str) -> None:
    """Between quotes stands a class name of Python, not one of K04."""
    written = gives(getitem, Ref, name)
    link = gives(Link, "sample.node", written)
    held = read(link, "to")
    assert (type(held), held) == (str, name)


def test_a_bare_link_refuses_null() -> None:
    link = gives(Link, "sample.node", gives(getitem, Ref, "Node"))
    answer = gives(link.validate, None)
    assert type(answer) is Rejected
    assert [type(one) for one in answer.errors] == [IsNull]


def test_the_rule_for_deleting_is_said_by_name_only() -> None:
    written = gives(getitem, Ref, "Node")
    answer = said(Link, "sample.node", written, OnDelete.RESTRICT)
    assert answer.startswith("TypeError: ")
