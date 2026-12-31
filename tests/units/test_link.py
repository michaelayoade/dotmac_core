"""A field that points to a record."""

import copy
import keyword
import weakref
from collections.abc import Callable
from dataclasses import FrozenInstanceError, dataclass, replace
from enum import Enum
from functools import cache
from operator import eq, getitem, ne
from types import SimpleNamespace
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
from fixed import (
    anew,
    assert_fixed,
    gives,
    is_key,
    neighbours,
    read,
    refuses,
    said,
)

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


@cache
def declared() -> SimpleNamespace:
    """The records, DocTypes and links that the tests share: ask by ``gives``."""

    class Node(Record):
        parent: Declared[Ref["Node"] | None] = field(
            Nullable(Link("sample.node", Ref["Node"])), default=None
        )

    class Item(Record):
        node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))

    class Wife(Record):
        husband: Declared[Ref["Husband"]] = field(
            Link("sample.husband", Ref["Husband"])
        )

    class Husband(Record):
        wife: Declared[Ref[Wife]] = field(Link("sample.wife", Ref[Wife]))

    class Text(Record):
        name: Declared[str] = field(TextField(max_length=9))

    node = define("sample.node", 1, Node).doctype
    twin = define("sample.twin", 1, Node).doctype
    wife = define("sample.wife", 1, Wife).doctype
    husband = define("sample.husband", 1, Husband).doctype
    seven = UUID(int=7)
    one = Ref(node, seven)
    #: The same record class under another key.
    other = Ref(twin, seven)
    link = Link("sample.node", Ref[Node])
    later = Link("sample.node", Ref["Node"])
    anything = Link("sample.node", Ref[Record])

    class Open(Record):
        to: Declared[Ref[Record]] = field(anything)

    optional_node_link = Nullable(Link("sample.node", Ref[Node]))
    node_link = Link("sample.node", Ref[Node])
    quoted_link = Link("sample.node", Ref["Node"])

    class SubclassFirst(Record):
        """Its name is written by nothing but the test below."""

        name: Declared[str] = field(TextField(max_length=9))

    class PlainFirst(Record):
        """Its name is written by nothing but the test below."""

        name: Declared[str] = field(TextField(max_length=9))

    @dataclass(frozen=True, init=False)
    class MoreLink(Link[Node]):
        pass

    @dataclass(frozen=True)
    class MoreNullable(Nullable[Ref[Node], LinkFault]):
        pass

    return SimpleNamespace(
        Node=Node,
        Item=Item,
        Wife=Wife,
        Husband=Husband,
        Text=Text,
        Open=Open,
        SubclassFirst=SubclassFirst,
        PlainFirst=PlainFirst,
        MoreLink=MoreLink,
        MoreNullable=MoreNullable,
        NODE=node,
        TWIN=twin,
        WIFE=wife,
        HUSBAND=husband,
        SEVEN=seven,
        ONE=one,
        OTHER=other,
        LINK=link,
        LATER=later,
        ANY=anything,
        OPTIONAL_NODE_LINK=optional_node_link,
        NODE_LINK=node_link,
        QUOTED_LINK=quoted_link,
    )


Many = TypeVarTuple("Many")
One = TypeVar("One", bound=Record)


def alias_of() -> type:
    """What Python itself makes of ``Ref[...]``, to make other forms of it."""
    return type(gives(getitem, Ref, gives(declared).Node))


def refused(value: object) -> object:
    w = gives(declared)
    answer = gives(w.LINK.validate, value)
    assert isinstance(answer, Rejected)
    return answer.errors


def test_a_link_to_itself_may_be_left_empty() -> None:
    w = gives(declared)
    assert w.Node().parent is None
    assert w.Node(parent=None).parent is None
    answer = gives(w.Node, parent=w.ONE)
    assert answer.parent is w.ONE


def test_two_classes_may_point_to_each_other() -> None:
    w = gives(declared)
    husband = gives(Ref, w.HUSBAND, w.SEVEN)
    wife = gives(Ref, w.WIFE, w.SEVEN)
    married = gives(w.Wife, husband=husband)
    assert married.husband is husband
    wed = gives(w.Husband, wife=wife)
    assert wed.wife is wife


def test_it_takes_data_and_fields_from_elsewhere() -> None:
    w = gives(declared)
    answer = gives(record_from, w.Item, {"node": w.ONE})
    assert isinstance(answer, Accepted)
    assert answer.value.node is w.ONE
    made = gives(Schema, "Made", (gives(Member, "to", w.ANY),))
    schema = gives(
        gives(
            gives(schema_of, w.Text).extended, "hr", gives(schema_of, w.Item)
        ).extended,
        "x",
        made,
    )
    given: dict[str, object] = {"name": "a", "hr.node": w.ONE, "x.to": w.ONE}
    full = gives(record_from, w.Text, given, schema)
    assert isinstance(full, Accepted)
    answer = gives(gives(values_of, full.value).of, "x.to")
    assert answer is w.ONE
    wrong = gives(record_from, w.Text, {**given, "x.to": w.OTHER}, schema)
    answer = gives(
        eq,
        wrong,
        gives(
            Rejected, (gives(Refused, "x.to", (gives(WrongTarget, "sample.node"),)),)
        ),
    )
    assert answer


@pytest.mark.parametrize(
    "which", ["LINK", "LATER", "ANY"], ids=["class", "name", "any"]
)
def test_it_keeps_the_rules_of_every_kind(which: str) -> None:
    w = gives(declared)
    link = getattr(gives(declared), which)
    answer = gives(
        eq,
        gives(
            problems,
            link,
            good=(w.ONE,),
            wrong=(w.OTHER, w.SEVEN),
            not_made_again=(Ref,),
        ),
        (),
    )
    assert answer


def test_it_says_what_it_was_given() -> None:
    w = gives(declared)
    answer = read(w.LINK, "target")
    answer_2 = read(w.LINK, "to")
    answer_3 = read(w.LINK, "on_delete")
    assert (answer, answer_2, answer_3) == ("sample.node", w.Node, OnDelete.RESTRICT)
    answer = read(w.LATER, "to")
    assert answer == "Node"
    answer = read(w.ANY, "to")
    assert answer is Record
    answer = read(w.LINK, "value_type")
    assert answer is Ref
    answer = read(w.LINK, "written_type")
    assert answer == Ref[w.Node]
    answer = read(w.LATER, "written_type")
    assert answer == Ref["Node"]
    answer = gives(
        eq, gives(Link, "sample.node", Ref[w.Node], on_delete=OnDelete.RESTRICT), w.LINK
    )
    assert answer


def test_there_is_one_rule_for_deleting() -> None:
    assert [(one.name, one.value) for one in OnDelete] == [("RESTRICT", "restrict")]


def test_it_is_equal_by_all_three() -> None:
    w = gives(declared)
    same = gives(Link, "sample.node", Ref[w.Node])
    answer = gives(eq, same, w.LINK)
    assert answer
    answer = gives(hash, same)
    answer_2 = gives(hash, w.LINK)
    assert answer == answer_2
    answer = gives(ne, gives(Link, "sample.twin", Ref[w.Node]), w.LINK)
    assert answer
    assert w.LATER != w.LINK
    assert w.ANY != w.LINK
    answer = gives(eq, gives(Link, "sample.node", Ref["Node"]), w.LATER)
    assert answer


def test_it_never_changes() -> None:
    w = gives(declared)
    assert_fixed(w.LINK)
    assert_fixed(gives(WrongTarget, "sample.node"))
    assert copy.copy(w.LINK) == w.LINK
    assert copy.deepcopy(w.LINK) == w.LINK
    refuses(TypeError, replace, w.LINK, target="sample.twin")
    written = gives(getitem, Ref, w.Text)
    refuses(TypeError, replace, w.LINK, written=written)


@pytest.mark.parametrize(
    ("kind", "link", "null"),
    [
        (lambda w: w.LINK, True, False),
        (lambda w: gives(Nullable, w.LINK), True, True),
        (lambda _: gives(TextField, max_length=9), False, False),
        (lambda _: gives(Nullable, gives(TextField, max_length=9)), False, True),
    ],
    ids=["plain", "nullable", "text", "nullable text"],
)
def test_what_can_be_asked_of_a_member(
    kind: Callable[[SimpleNamespace], object],
    link: bool,  # noqa: FBT001
    null: bool,  # noqa: FBT001
) -> None:
    w = gives(declared)
    member = gives(Member, "one", kind(w))
    found = gives(link_of, member)
    assert found is (w.LINK if link else None)
    answer = gives(may_be_null, member)
    assert answer is null


@pytest.mark.parametrize("revision", [1, 2], ids=["same", "later"])
def test_another_revision_or_more_fields_change_nothing(revision: int) -> None:
    w = gives(declared)
    schema = gives(gives(schema_of, w.Node).extended, "hr", gives(schema_of, w.Text))
    later = gives(define, "sample.node", revision, w.Node, schema=schema).doctype
    answer = gives(Ref, later, w.SEVEN)
    assert w.Item(node=answer).node == w.ONE


def test_an_unknown_key_is_fine_here() -> None:
    answer = gives(
        eq, read(gives(Link, "nowhere.nothing", Ref["Nothing"]), "to"), "Nothing"
    )
    assert answer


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
    members = (
        gives(Member, "one", Counted()),
        gives(Member, "two", gives(Nullable, Counted())),
    )
    Counted.asked.clear()
    found = [(gives(link_of, one), gives(may_be_null, one)) for one in members]
    assert found == [(None, False), (None, True)]
    assert Counted.asked == []


@pytest.mark.parametrize(
    "which",
    ["other", "wife"],
    ids=["the same class", "another class"],
)
def test_a_reference_to_another_doctype_is_refused(which: str) -> None:
    w = gives(declared)
    value = w.OTHER if which == "other" else gives(Ref, w.WIFE, w.SEVEN)
    answer = gives(eq, refused(value), (gives(WrongTarget, "sample.node"),))
    assert answer
    refuses(RecordError, w.Item, node=value)
    fault = gives(Refused, "node", (gives(WrongTarget, "sample.node"),))
    answer = gives(
        eq, gives(record_from, w.Item, {"node": value}), gives(Rejected, (fault,))
    )
    assert answer
    wrong = refuses(DefinitionError, Member, "node", w.LINK, default=value)
    words = str(wrong)
    assert words == "node: the default must be a value that the field accepts"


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
        lambda: gives(declared).SEVEN,
        lambda: "sample.node",
        lambda: gives(gives(declared).Node),
        lambda: gives(declared).NODE.schema,
        lambda: gives(
            gives(declared).ONE.at, gives(declared).NODE, 1, gives(gives(declared).Node)
        ),
        lambda: StandIn(gives(declared).ONE),
        lambda: Ref,
        lambda: "",
        lambda: 0,
        lambda: False,
        tuple,
        *ODD.values(),
    ],
    ids=[
        "uuid",
        "text",
        "record",
        "schema",
        "snapshot",
        "stand-in",
        "the class Ref itself",
        "empty text",
        "nought",
        "false",
        "an empty tuple",
        *ODD,
    ],
)
def test_what_is_no_reference_is_refused(make: Callable[[], object]) -> None:
    answer = gives(eq, refused(make()), (gives(WrongType),))
    assert answer


def test_nothing_is_not_a_reference() -> None:
    w = gives(declared)
    answer = gives(eq, refused(None), (gives(IsNull),))
    assert answer
    missing = refuses(RecordError, w.Item)
    answer = gives(eq, missing.errors, (gives(Refused, "node", (gives(IsMissing),)),))
    assert answer


class Another(Enum):
    RESTRICT = "restrict"


def wrong_link(target: object, written: object, on_delete: object) -> str:
    wrong = refuses(DefinitionError, Link, target, written, on_delete=on_delete)
    return str(wrong)


@pytest.mark.parametrize(
    ("target", "shown"),
    [
        ("node", "node"),
        ("a.b.c", "a.b.c"),
        ("", ""),
        (None, "None"),
        (10**5000, "int"),
        (Unshown(), "Unshown"),
        (" sample.node", " sample.node"),
        ("sample.node ", "sample.node "),
        ("sample.\u212a", "sample.\u212a"),
    ],
    ids=[
        "one part",
        "three parts",
        "empty",
        "none",
        "long",
        "unshown",
        "space before",
        "space after",
        "kelvin",
    ],
)
def test_a_wrong_target_is_refused(target: object, shown: str) -> None:
    w = gives(declared)
    said = wrong_link(target, Ref[w.Node], OnDelete.RESTRICT)
    assert said == f"{shown}: must be an owner and a name"


def test_a_target_that_is_gone_is_refused() -> None:
    w = gives(declared)
    said = wrong_link(gone(), Ref[w.Node], OnDelete.RESTRICT)
    assert said == "ProxyType: must be an owner and a name"


def equal_to_ref() -> Any:  # noqa: ANN401 - a class that only says it is Ref
    """Give a generic class that answers yes when asked whether it is ``Ref``."""

    class Meta(type):
        def __eq__(cls, other: object) -> bool:
            return other is cls or other is Ref

        __hash__ = type.__hash__

    class Other[T](metaclass=Meta):
        pass

    return Other


@pytest.mark.parametrize(
    "make",
    [
        lambda: Ref,
        lambda: gives(declared).Node,
        lambda: Ref[int],
        lambda: Ref["a.Node"],
        lambda: Ref["list[Node]"],
        lambda: Ref[gives(declared).Node | gives(declared).Text],
        lambda: list[gives(declared).Node],
        lambda: Declared[gives(declared).Node],
        lambda: "Ref[Node]",
        lambda: None,
        lambda: StandIn(Ref[gives(declared).Node]),
        lambda: equal_to_ref()[gives(declared).Node],
        # The same, as an alias of the class that ``Ref[...]`` itself has.
        lambda: gives(alias_of(), equal_to_ref(), (gives(declared).Node,)),
        lambda: Ref[[gives(declared).Node]],
        lambda: Ref["Node "],
        lambda: Ref["Node\n"],
        lambda: Ref["(Node)"],
        lambda: Ref["Node  # a"],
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
        "equal to Ref, but not it",
        "equal to Ref, in its own kind of alias",
        "a list in the brackets",
        "a space after",
        "a line after",
        "a name in round brackets",
        "a comment after",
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
    w = gives(declared)
    said = wrong_link("sample.node", Ref[w.Node], make())
    assert said == "sample.node: must have a supported rule for deleting"


@pytest.mark.parametrize(
    "make",
    [
        lambda: Ref[*Many][gives(declared).Node, gives(declared).Text],
        lambda: Ref[*Many][()],
        lambda: Ref[*Many],
        lambda: gives(alias_of(), Ref, (gives(declared).Node, gives(declared).Text)),
        lambda: gives(alias_of(), Ref, ()),
        lambda: gives(alias_of(), list, (gives(declared).Node,)),
        lambda: Ref[*tuple[gives(declared).Node]],
        lambda: Ref[One],
        lambda: Ref[Annotated[gives(declared).Node, "a"]],
        lambda: Annotated[Ref[gives(declared).Node], "a"],
        lambda: Ref[gives(declared).Node | None],
        lambda: Ref[Ref[gives(declared).Node]],
        lambda: Ref[type[gives(declared).Node]],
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
    [lambda: Ref[*Many][gives(declared).Node], lambda: Ref[One][gives(declared).Node]],
    ids=["one part", "a variable filled in"],
)
def test_what_python_makes_into_the_plain_ref_is_taken(
    make: Callable[[], object],
) -> None:
    w = gives(declared)
    answer = gives(eq, gives(Link, "sample.node", make()), w.LINK)
    assert answer


@pytest.mark.parametrize(
    "which",
    ["other", "wife"],
    ids=["the same class", "another class"],
)
def test_a_link_to_any_class_still_asks_the_key(which: str) -> None:
    w = gives(declared)
    value = w.OTHER if which == "other" else gives(Ref, w.WIFE, w.SEVEN)
    answer = read(gives(w.Open, to=w.ONE), "to")
    assert answer is w.ONE
    fault = gives(Refused, "to", (gives(WrongTarget, "sample.node"),))
    built = refuses(RecordError, w.Open, to=value)
    answer = gives(eq, built.errors, (fault,))
    assert answer
    answer = gives(
        eq, gives(record_from, w.Open, {"to": value}), gives(Rejected, (fault,))
    )
    assert answer
    wrong = refuses(DefinitionError, Member, "to", w.ANY, default=value)
    words = str(wrong)
    assert words == "to: the default must be a value that the field accepts"


@pytest.mark.parametrize("name", keyword.kwlist)
def test_a_keyword_between_quotes_is_no_class(name: str) -> None:
    if name not in ("False", "None", "True"):
        refuses(SyntaxError, getitem, Ref, name)  # Python doesn't write it itself
        return
    said = wrong_link("sample.node", Ref[name], OnDelete.RESTRICT)
    assert said == "sample.node: must be written as Ref[...]"


def declaring(written: object, kind: object) -> None:
    class Wrong(Record):
        node: Declared[written] = field(kind)


@pytest.mark.parametrize(
    ("written", "kind"),
    [
        (lambda w: gives(getitem, Ref, w.Node), lambda w: w.OPTIONAL_NODE_LINK),
        (lambda w: gives(getitem, Ref, w.Text), lambda w: w.NODE_LINK),
        (lambda _: gives(getitem, Ref, "Node"), lambda w: w.NODE_LINK),
        (lambda w: gives(getitem, Ref, w.Node), lambda w: w.QUOTED_LINK),
    ],
    ids=["required and null", "another class", "quotes outside", "quotes inside"],
)
def test_a_declaration_says_the_same_ref(
    written: Callable[[SimpleNamespace], object],
    kind: Callable[[SimpleNamespace], object],
) -> None:
    w = gives(declared)
    wrong = refuses(DefinitionError, declaring, written(w), kind(w))
    words = str(wrong)
    assert words.startswith("node: must have its type written as ")


@pytest.mark.parametrize(
    "make",
    [
        lambda: gives(declared).LINK,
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
        answer = said(ask, member)
        assert answer == "DefinitionError: member: must be a Member"


def test_a_link_says_the_ref_that_was_written_to_it() -> None:
    def good() -> type[Record]:
        class Good(Record):
            name: Declared[str] = field(TextField(max_length=9))

        return Good

    Good = gives(good)  # noqa: N806 - a class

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
    link = gives(Link, "sample.good", original)
    for number in range(300):  # until Python has forgotten ``Ref[Good]``
        Ref[f"Forgotten{number}"]
    assert get_args(Ref[Other])[0] is Other
    answer = read(link, "written_type")
    assert answer is original
    answer = read(copy.copy(link), "written_type")
    assert answer is original
    answer = read(copy.deepcopy(link), "written_type")
    assert answer is original
    for number in range(300):
        Ref[f"Forgotten{number}"]


def test_only_a_link_keeps_a_spelling() -> None:
    answer = said(Spelling)
    assert answer == "TypeError: only Link makes a spelling"


def test_a_spelling_stays_and_is_not_shown() -> None:
    link = gives(Link, "sample.node", Ref[Record])
    spelling = getattr(link, "_written")  # noqa: B009 - it has no public name
    refuses(FrozenInstanceError, setattr, spelling, "alias", int)
    assert not hasattr(spelling, "__dict__")
    answer = gives(repr, link)
    assert "Spelling" not in answer


class Word(str):
    """An honest subclass of a text."""

    __slots__ = ()


def test_a_name_between_quotes_is_exactly_a_text() -> None:
    # What Python stands for a name can still be made by hand.
    later = Ref[ForwardRef(Word("ByHand"))]
    words = wrong_link("sample.node", later, OnDelete.RESTRICT)
    assert words == "sample.node: must be written as Ref[...]"


def innocent(name: str) -> None:
    """Write ``Ref["..."]`` as a module that knows nothing of the other does."""
    written = gives(getitem, Ref, name)
    plain = gives(Link, "sample.node", written)
    answer = gives(eq, (type(read(plain, "to")), read(plain, "to")), (str, name))
    assert answer
    optional = gives(Nullable, plain)
    assert optional.field is plain
    one = gives(Member, "one", plain)
    two = gives(Member, "two", optional, default=None)
    answer = gives(link_of, two)
    assert answer is plain
    answer = gives(eq, gives(Schema, "Innocent", (one, two)).members, (one, two))
    assert answer


def test_no_form_of_a_name_disturbs_a_later_writer() -> None:
    """``Ref["X",]``, ``Ref[T]["X"]`` and a ``ForwardRef`` made by hand."""
    words = "DefinitionError: Ref: must be written with a record class or its name"
    generic = gives(getitem, Ref, TypeVar("T"))
    answer = said(getitem, Ref, (Word("CommaName"),))
    assert answer == words
    # A name made by hand, and one that Python fills in: the writer alone is refused.
    refused_link = "DefinitionError: sample.node: must be written as Ref[...]"
    for mine in (
        gives(getitem, Ref, gives(ForwardRef, Word("HandName"))),
        gives(getitem, generic, Word("GenericName")),
    ):
        answer = said(Link, "sample.node", mine)
        assert answer == refused_link
    later = (
        ("CommaName", gives(getitem, Ref, ("CommaName",))),
        ("GenericName", gives(getitem, generic, "GenericName")),
        ("HandName", gives(getitem, Ref, gives(ForwardRef, "HandName"))),
    )
    for name, written in later:
        link = gives(Link, "sample.node", written)
        answer = gives(eq, (type(read(link, "to")), read(link, "to")), (str, name))
        assert answer


def test_another_way_of_writing_a_name_disturbs_no_innocent_one() -> None:
    words = "DefinitionError: Ref: must be written with a record class or its name"
    answer = said(getitem, Ref, Word("SubclassFirst"))
    assert answer == words
    innocent("SubclassFirst")

    def first() -> type[Record]:
        class First(Record):
            one: Declared[Ref["SubclassFirst"]] = field(  # noqa: F821
                Link("sample.node", Ref["SubclassFirst"])
            )
            two: Declared[Ref["SubclassFirst"] | None] = field(  # noqa: F821
                Nullable(Link("sample.node", Ref["SubclassFirst"])),
                default=None,
            )

        return First

    First = gives(first)  # noqa: N806 - a class

    innocent("PlainFirst")
    answer = said(getitem, Ref, Word("PlainFirst"))
    assert answer == words
    innocent("PlainFirst")

    def second() -> type[Record]:
        class Second(Record):
            one: Declared[Ref["PlainFirst"]] = field(  # noqa: F821
                Link("sample.node", Ref["PlainFirst"])
            )
            two: Declared[Ref["PlainFirst"] | None] = field(  # noqa: F821
                Nullable(Link("sample.node", Ref["PlainFirst"])),
                default=None,
            )

        return Second

    Second = gives(second)  # noqa: N806 - a class

    found = [member.name for member in gives(schema_of, First).members]
    assert found == ["one", "two"]
    found = [member.name for member in gives(schema_of, Second).members]
    assert found == ["one", "two"]


@pytest.mark.parametrize(
    "kind",
    [
        lambda w: gives(w.MoreLink, "sample.node", gives(getitem, Ref, w.Node)),
        lambda w: gives(w.MoreNullable, w.LINK),
    ],
    ids=["link", "nullable"],
)
def test_a_class_built_on_a_link_or_nullable_is_none(
    kind: Callable[[SimpleNamespace], object],
) -> None:
    w = gives(declared)
    member = gives(Member, "node", kind(w))
    answer = gives(link_of, member)
    assert answer is None
    answer = gives(may_be_null, member)
    assert not answer


def test_a_key_made_at_runtime_is_the_same_target() -> None:
    w = gives(declared)
    other = gives(define, anew("sample.node"), 1, w.Node).doctype
    ref = gives(Ref, other, w.SEVEN)
    answer = gives(eq, gives(w.LINK.validate, ref), gives(Accepted, ref))
    assert answer


@pytest.mark.parametrize(
    "name",
    [
        "Étage",
        "名",
        "match",
        "type",
        "case",
        "_",
        "N1",
        "\uff49\uff46",
        "if\u00e9",
    ],
)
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


def test_a_rule_for_deleting_is_not_its_text() -> None:
    answer = gives(eq, OnDelete.RESTRICT, "restrict")
    assert answer is False


def test_a_link_has_the_faults_of_a_missing_value_and_of_its_own() -> None:
    value = read(LinkFault, "__value__")
    parts = gives(get_args, value)
    assert parts == (Absence, WrongTarget)


def test_a_record_class_may_have_a_class_of_its_own() -> None:
    def made() -> type[Record]:
        class Meta(type(Record)):
            pass

        class Leaf(Record, metaclass=Meta):
            name: Declared[str] = field(TextField(max_length=9))

        return Leaf

    record = gives(made)
    written = gives(getitem, Ref, record)
    link = gives(Link, "sample.node", written)
    held = read(link, "to")
    assert held is record


@pytest.mark.parametrize(
    "name", ["\u212aid", "\ufb01le", "Kid"], ids=["kelvin", "joined", "plain"]
)
def test_a_name_is_kept_as_it_was_written(name: str) -> None:
    """Python reads the first two as ``Kid`` and ``file``; a link does not."""
    link = gives(Link, "sample.node", gives(getitem, Ref, name))
    held = read(link, "to")
    assert held == name


def test_names_that_python_reads_alike_are_two_links() -> None:
    kelvin = gives(Link, "sample.node", gives(getitem, Ref, "\u212aid"))
    plain = gives(Link, "sample.node", gives(getitem, Ref, "Kid"))
    answer = gives(ne, kelvin, plain)
    assert answer is True


@pytest.mark.parametrize("target", ["from.class", "None.if", "sample.tree"])
def test_the_target_need_not_be_a_name_of_the_class(target: str) -> None:
    """Whether it is there, and has this class, is for K08b."""
    for written in (gives(declared).Node, "Node"):
        link = gives(Link, target, gives(getitem, Ref, written))
        held = read(link, "target")
        assert held == target


def test_the_ref_is_never_left_out() -> None:
    answer = said(Link, "sample.node")
    assert answer.startswith("TypeError: ")


def test_the_class_of_a_referred_record_is_not_seen_when_it_runs() -> None:
    w = gives(declared)
    other = gives(define, "sample.node", 1, w.Text).doctype
    ref = gives(Ref, other, w.SEVEN)
    answer = gives(w.LINK.validate, ref)
    assert type(answer) is Accepted
    assert answer.value is ref


def test_an_added_member_has_its_link_too() -> None:
    w = gives(declared)
    own = gives(schema_of, w.Text)
    wide = gives(own.extended, "hr", gives(schema_of, w.Item))
    added = gives(getitem, read(wide, "members"), -1)
    assert (added.name, added.source) == ("node", "hr")
    found = gives(link_of, added)
    answer = gives(eq, found, w.NODE_LINK)
    assert answer is True


@pytest.mark.parametrize("name", ["Link", "Nullable"])
def test_a_kind_is_not_known_by_its_name(name: str) -> None:
    def made() -> FieldType[str, Absence]:
        return dataclass(frozen=True)(type(name, (Counted,), {}))()

    member = gives(Member, "one", gives(made))
    found = gives(link_of, member)
    assert found is None
    answer = gives(may_be_null, member)
    assert answer is False


def test_a_target_one_character_away_is_another_or_none() -> None:
    w = gives(declared)
    right = "s01.node_01"
    written = gives(getitem, Ref, w.Node)
    link = gives(Link, right, written)
    fault = gives(Rejected, (gives(WrongTarget, right),))
    wrong = []
    for near in neighbours(right):
        if not is_key(near):
            answer = said(Link, near, written)
            if not answer.startswith("DefinitionError: "):
                wrong.append((near, answer))
            continue
        kind = gives(define, near, 1, w.Node).doctype
        judged = gives(link.validate, gives(Ref, kind, w.SEVEN))
        other = gives(Link, near, written)
        same = gives(eq, other, link)
        if gives(ne, judged, fault) or same or read(other, "target") != near:
            wrong.append((near, "taken for it"))
    assert wrong == []
