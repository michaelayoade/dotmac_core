"""The DocTypes of one application, by owner, found by key or by class."""

import weakref
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import Enum
from functools import cache
from itertools import permutations
from operator import delitem, eq, getitem, ne, setitem
from types import SimpleNamespace
from typing import ClassVar, final, override
from uuid import UUID

import pytest
from fixed import (
    anew,
    assert_fixed,
    gives,
    is_key,
    is_name,
    neighbours,
    read,
    refuses,
    said,
)
from unasked import Watch

from dotmac_core.choice_field import ChoiceField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, DocType, define
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


@pytest.fixture(autouse=True)
def _no_kind_is_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """K08a: "Nothing is asked of a kind, and nothing is read"."""
    watch = Watch(monkeypatch)
    for name in ("__post_init__", "__repr__", "__eq__", "__hash__"):
        watch.way(Owner, name)
        watch.way(Registry, name)
    for name in ("doctypes", "__getitem__", "find"):
        watch.way(Registry, name)


@cache
def declared() -> SimpleNamespace:
    """The records, DocTypes and registry that the tests share: ask by ``gives``."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=9), default="secret")

    class Item(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Point(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Twin(Record):
        name: Declared[str] = field(TextField(max_length=9), default="secret")

    node = define("sample.node", 1, Node).doctype
    item = define("sample.item", 1, Item).doctype
    point = define("measure.point", 1, Point).doctype
    sample = Owner("sample", (node, item))
    measure = Owner("measure", (point,))
    return SimpleNamespace(
        Node=Node,
        Item=Item,
        Point=Point,
        Twin=Twin,
        NODE=node,
        ITEM=item,
        POINT=point,
        SAMPLE=sample,
        MEASURE=measure,
        HERE=Registry((sample, measure)),
    )


def kind_of(
    key: str, revision: int, record: type[Record], schema: Schema | None = None
) -> DocType[Record]:
    return gives(define, key, revision, record, schema=schema).doctype


def owner_of(name: str, *kinds: DocType[Record]) -> Owner:
    return gives(Owner, name, kinds)


def registry_of(*owners: Owner) -> Registry:
    return gives(Registry, owners)


def unknown(key: str) -> Rejected[UnknownDocType]:
    error = gives(UnknownDocType, key)
    return gives(Rejected, (error,))


def accepted(kind: DocType[Record]) -> Accepted[DocType[Record]]:
    return gives(Accepted, kind)


@pytest.mark.parametrize(("record", "kind"), [("Node", "NODE"), ("Item", "ITEM")])
def test_by_class_and_by_key(record: str, kind: str) -> None:
    w = gives(declared)
    asked, expected = getattr(w, record), getattr(w, kind)
    got = gives(getitem, w.HERE, asked)
    assert type(got) is Defined
    assert got.doctype is expected
    found = gives(w.HERE.find, read(expected, "key"))
    assert isinstance(found, Accepted)
    assert found.value is expected


def test_every_order_gives_the_same_registry() -> None:
    w = gives(declared)
    for kinds in permutations((w.NODE, w.ITEM)):
        sample = owner_of("sample", *kinds)
        answer = gives(eq, sample, w.SAMPLE)
        assert answer
        answer = gives(hash, sample)
        answer2 = gives(hash, w.SAMPLE)
        assert answer == answer2
        answer = gives(eq, read(sample, "doctypes"), (w.ITEM, w.NODE))
        assert answer
        for owners in permutations((sample, w.MEASURE)):
            made = registry_of(*owners)
            answer = gives(eq, made, w.HERE)
            assert answer
            answer = gives(hash, made)
            answer2 = gives(hash, w.HERE)
            assert answer == answer2
            answer = gives(eq, made.owners, (w.MEASURE, w.SAMPLE))
            assert answer
            answer = gives(eq, read(made, "doctypes"), (w.POINT, w.ITEM, w.NODE))
            assert answer


def test_keys_are_in_order_also_where_one_owner_starts_as_another() -> None:
    w = gives(declared)

    def other_record() -> type[Record]:
        class Other(Record):
            name: Declared[str] = field(TextField(max_length=9))

        return Other

    short = owner_of("a", kind_of("a.z", 1, w.Item))
    longer = owner_of("a_b", kind_of("a_b.a", 1, gives(other_record)))
    keys = [read(one, "key") for one in read(registry_of(longer, short), "doctypes")]
    assert keys == ["a.z", "a_b.a"]


def test_an_empty_one_and_an_owner_without_doctypes() -> None:
    empty = registry_of()
    answer = gives(eq, empty.owners, ())
    assert answer
    answer = gives(eq, read(empty, "doctypes"), ())
    assert answer
    bare = registry_of(gives(Owner, "bare"))
    answer = gives(eq, read(gives(getitem, bare.owners, 0), "doctypes"), ())
    assert answer
    answer = gives(eq, read(bare, "doctypes"), ())
    assert answer
    answer = gives(ne, bare, empty)
    assert answer
    for here in (empty, bare):
        answer = gives(eq, gives(here.find, "bare.node"), unknown("bare.node"))
        assert answer


def test_a_doctype_keeps_its_extended_schema() -> None:
    w = gives(declared)
    kind = gives(TextField, max_length=9)
    member = gives(Member, "shade", kind, default="red")
    more = gives(Schema, "Made", (member,))
    own = gives(schema_of, w.Node)
    wide = gives(own.extended, "hr", more)
    full = kind_of("sample.node", 1, w.Node, wide)
    here = registry_of(owner_of("sample", full))
    held = gives(getitem, here, w.Node).doctype
    assert held.schema is full.schema
    keys = [read(one, "key") for one in held.schema.members]
    assert keys == ["name", "hr.shade"]


def test_two_registries_know_nothing_of_each_other() -> None:
    w = gives(declared)
    other = kind_of("sample.node", 2, w.Item)
    one = registry_of(owner_of("sample", w.NODE))
    two = registry_of(owner_of("sample", other))
    answer = gives(ne, one, two)
    assert answer
    answer = gives(eq, gives(one.find, "sample.node"), accepted(w.NODE))
    assert answer
    answer = gives(eq, gives(two.find, "sample.node"), accepted(other))
    assert answer
    answer = gives(getitem, two, w.Item)
    assert answer.doctype is other
    refuses(DefinitionError, getitem, two, w.Node)
    refuses(DefinitionError, getitem, one, w.Item)


def test_equal_as_doctypes_are() -> None:
    w = gives(declared)
    again = registry_of(
        owner_of("measure", kind_of("measure.point", 1, w.Point)),
        owner_of(
            "sample",
            kind_of("sample.node", 1, w.Node),
            kind_of("sample.item", 1, w.Item),
        ),
    )
    answer = gives(eq, again, w.HERE)
    assert answer
    answer = gives(hash, again)
    answer2 = gives(hash, w.HERE)
    assert answer == answer2


def test_not_equal_with_a_default_of_another_scale() -> None:
    def price() -> type[Record]:
        class Price(Record):
            name: Declared[str] = field(TextField(max_length=9))

        return Price

    record = gives(price)

    def added(value: str) -> Registry:
        kind = gives(DecimalField, max_digits=5, decimal_places=2)
        member = gives(Member, "sum", kind, default=Decimal(value))
        own = gives(schema_of, record)
        more = gives(Schema, "Made", (member,))
        schema = gives(own.extended, "hr", more)
        doctype = kind_of("sample.price", 1, record, schema)
        return registry_of(owner_of("sample", doctype))

    answer = gives(eq, added("1.00"), added("1.00"))
    assert answer
    answer = gives(ne, added("1.00"), added("1.0"))
    assert answer


@final
@dataclass(frozen=True)
class Counting(FieldType[int, Absence]):
    """A kind that keeps count of what it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[int]:
        self.asked.append("value_type")
        return int

    @property
    @override
    def basic(self) -> "Counting":
        self.asked.append("basic")
        return self

    @property
    @override
    def written_type(self) -> type[object]:
        self.asked.append("written_type")
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        self.asked.append(value)
        return Accepted(value) if type(value) is int else absence(value)


def test_no_kind_is_asked_anything() -> None:
    def counted() -> type[Record]:
        class Count(Record):
            count: Declared[int] = field(Counting(), default=2)

        return Count

    record = gives(counted)
    kind = kind_of("sample.count", 1, record)
    Counting.asked.clear()
    here = registry_of(owner_of("sample", kind))
    answer = gives(getitem, here, record)
    assert answer.doctype is kind
    answer = gives(eq, gives(here.find, "sample.count"), accepted(kind))
    assert answer
    answer = gives(here.find, "sample.other")
    assert answer
    answer = gives(eq, here, gives(Registry, here.owners))
    assert answer
    answer = gives(hash, here)
    assert answer
    answer = gives(repr, here)
    assert answer
    assert Counting.asked == []


def test_no_way_into_a_registry_asks_a_kind_also_where_it_is_refused() -> None:
    def counted() -> type[Record]:
        class Count(Record):
            count: Declared[int] = field(Counting(), default=2)

        return Count

    record, second = gives(counted), gives(counted)
    kind = kind_of("sample.count", 1, record)
    owner = owner_of("sample", kind)
    doubled = owner_of("sample", kind, kind_of("sample.count", 2, second))
    # Made apart, so equal ones are compared by what they hold, not by identity.
    apart = registry_of(owner_of("sample", kind_of("sample.count", 1, record)))
    other = registry_of(owner_of("sample", kind_of("sample.count", 2, record)))
    Counting.asked.clear()
    here = registry_of(owner)
    got = [said(Registry, (owner, owner)), said(Registry, (doubled,))]
    assert got == [
        refusal("sample: must be an owner once"),
        refusal("sample.count: must be there once"),
    ]
    by_class = gives(getitem, here, record)
    assert by_class.doctype is kind
    missing = said(getitem, here, second)
    assert missing == refusal("Count: must be in the registry")
    found = gives(here.find, "sample.count")
    right = gives(found.__eq__, accepted(kind))
    assert right is True
    lost = gives(here.find, "sample.other")
    right = gives(lost.__eq__, unknown("sample.other"))
    assert right is True
    equal = gives(here.__eq__, apart)
    assert equal is True
    differs = gives(here.__ne__, apart)
    assert differs is False
    equal = gives(here.__eq__, other)
    assert equal is False
    differs = gives(here.__ne__, other)
    assert differs is True
    one_hash, other_hash = gives(hash, here), gives(hash, apart)
    assert one_hash == other_hash
    shown = gives(repr, here)
    assert shown
    assert Counting.asked == []


@pytest.mark.parametrize(
    "answer",
    [lambda w: w.HERE, lambda w: w.SAMPLE, lambda _: gives(UnknownDocType, "a.b")],
    ids=["registry", "owner", "unknown"],
)
def test_nothing_of_it_changes(answer: Callable[[SimpleNamespace], object]) -> None:
    w = gives(declared)
    assert_fixed(answer(w))


def test_nothing_is_added_removed_or_replaced() -> None:
    w = gives(declared)
    refuses(TypeError, setitem, w.HERE, w.Node, w.NODE)
    refuses(TypeError, delitem, w.HERE, w.Node)
    refuses((TypeError, ValueError), replace, w.HERE, doctypes=())
    refuses(DefinitionError, replace, w.HERE, owners=(w.SAMPLE, w.SAMPLE))
    refuses(DefinitionError, replace, w.SAMPLE, doctypes=[w.NODE])
    answer = read(gives(replace, w.HERE, owners=(w.MEASURE,)), "doctypes")
    assert answer == (w.POINT,)
    answer = read(w.HERE, "doctypes")
    assert answer == (w.POINT, w.ITEM, w.NODE)


def test_repr_shows_names_and_keys_and_no_default() -> None:
    w = gives(declared)
    shown = gives(repr, w.HERE)
    for part in ("sample", "measure", "sample.node", "sample.item", "measure.point"):
        assert part in shown
    answer = gives(repr, w.SAMPLE)
    assert "secret" not in shown + answer
    huge = kind_of("sample.node", 10**5000, w.Node)
    answer = gives(repr, registry_of(owner_of("sample", huge)))
    assert "sample.node" in answer


def all_orders(*owners: tuple[str, tuple[DocType[Record], ...]]) -> set[str]:
    """Give every message that any order of owners and DocTypes brings."""
    messages: set[str] = set()
    for order in permutations(owners):
        for kinds in _each_order([kinds for _, kinds in order]):
            made = tuple(
                owner_of(name, *one)
                for (name, _), one in zip(order, kinds, strict=True)
            )
            messages.add(said(Registry, made))
    return messages


def _each_order(
    groups: list[tuple[DocType[Record], ...]],
) -> list[list[tuple[DocType[Record], ...]]]:
    if not groups:
        return [[]]
    first, *rest = groups
    return [
        [one, *others] for one in permutations(first) for others in _each_order(rest)
    ]


def refusal(words: str) -> str:
    return f"DefinitionError: {words}"


@pytest.mark.parametrize(
    "second",
    [
        lambda w: (w.NODE, w.ITEM),
        lambda w: (kind_of("sample.point", 1, w.Point),),
        lambda _: (),
    ],
    ids=["same", "other", "none"],
)
def test_an_owner_is_there_once(
    second: Callable[[SimpleNamespace], tuple[DocType[Record], ...]],
) -> None:
    w = gives(declared)
    messages = all_orders(("sample", (w.NODE, w.ITEM)), ("sample", second(w)))
    assert messages == {refusal("sample: must be an owner once")}


@pytest.mark.parametrize(
    "other",
    [
        lambda w: w.NODE,
        lambda w: kind_of("sample.node", 1, w.Item),
        lambda w: kind_of("sample.node", 2, w.Node),
    ],
    ids=["same", "class", "revision"],
)
def test_a_key_is_there_once(
    other: Callable[[SimpleNamespace], DocType[Record]],
) -> None:
    w = gives(declared)
    messages = all_orders(("sample", (w.NODE, other(w))))
    assert messages == {refusal("sample.node: must be there once")}


def test_two_revisions_of_a_key_are_refused_the_same_in_either_order() -> None:
    w = gives(declared)
    second = kind_of("sample.node", 2, w.Node)
    for kinds in permutations((w.NODE, second)):
        got = said(Registry, (owner_of("sample", *kinds),))
        assert got == refusal("sample.node: must be there once")


def test_a_doctype_stands_with_its_owner() -> None:
    w = gives(declared)
    messages = all_orders(("measure", (w.NODE,)))
    assert messages == {refusal("measure: must not own sample.node")}
    like = kind_of("samples.node", 1, w.Node)
    messages = all_orders(("sample", (like,)))
    assert messages == {refusal("sample: must not own samples.node")}


def test_a_class_has_one_key() -> None:
    w = gives(declared)
    other = kind_of("other.node", 1, w.Node)
    messages = all_orders(("sample", (w.NODE,)), ("other", (other,)))
    rule = "Node: must have one key, not other.node and sample.node"
    assert messages == {refusal(rule)}
    again = kind_of("sample.again", 1, w.Node)
    third = kind_of("sample.third", 1, w.Node)
    messages = all_orders(("sample", (w.NODE, third, again)))
    rule = "Node: must have one key, not sample.again and sample.node"
    assert messages == {refusal(rule)}


def test_the_lowest_name_then_the_lowest_key_is_said_first() -> None:
    w = gives(declared)
    wrong = kind_of("zeta.node", 1, w.Item)
    assert all_orders(("alpha", (wrong,)), ("beta", ()), ("beta", ())) == {
        refusal("alpha: must not own zeta.node")
    }
    assert all_orders(("alpha", ()), ("alpha", ()), ("beta", (wrong,))) == {
        refusal("alpha: must be an owner once")
    }
    pair = (kind_of("a.x", 1, w.Node), kind_of("a.y", 1, w.Node))
    assert all_orders(("a", pair), ("b", (wrong,))) == {
        refusal("Node: must have one key, not a.x and a.y")
    }
    # A key twice comes before what one of the two would bring along.
    earlier = kind_of("a.a", 1, w.Item)
    twice = (kind_of("b.x", 1, w.Item), kind_of("b.x", 1, w.Point))
    assert all_orders(("a", (earlier,)), ("b", twice)) == {
        refusal("b.x: must be there once")
    }


class Thing:
    """Something that can be gone."""


class Unshown:
    """Fails when it is asked for its text."""

    @override
    def __str__(self) -> str:
        raise RuntimeError

    @override
    def __repr__(self) -> str:
        raise RuntimeError


class Silent(type):
    """Makes classes that fail when they are asked for their text."""

    @override
    def __repr__(cls) -> str:
        raise RuntimeError


class Mute(metaclass=Silent):
    """A class that can't be shown."""


class Text(str):
    """A class of text of one's own."""

    __slots__ = ()


class StandIn:
    """Says that it is what it isn't."""

    def __init__(self, claimed: type) -> None:
        self.claimed = claimed

    @property
    @override
    def __class__(self) -> type:
        return self.claimed


def gone() -> object:
    return weakref.proxy(Thing())


#: What is wrong everywhere, made when needed: pytest can't hold the gone one.
WRONG: dict[str, Callable[[], object]] = {
    "none": lambda: None,
    "list": list,
    "class": lambda: gives(declared).Node,
    "text": lambda: "sample",
    "gone": gone,
    "long": lambda: 10**5000,
    "unshown": Unshown,
    "mute": lambda: Mute,
}


@pytest.mark.parametrize(
    "make",
    [
        *WRONG.values(),
        lambda: (None,),
        lambda: (gives(declared).NODE,),
        lambda: [gives(declared).SAMPLE],
    ],
)
def test_what_is_no_tuple_of_owners_is_refused(make: Callable[[], object]) -> None:
    given = make()
    answer = said(Registry, given)
    assert answer == refusal("owners: must be a tuple of owners")


@pytest.mark.parametrize(
    "make",
    [
        lambda: (gives(declared).SAMPLE, StandIn(Owner)),
        lambda: (gone(),),
        lambda: ([gives(declared).SAMPLE],),
    ],
)
def test_nothing_else_stands_among_owners(make: Callable[[], object]) -> None:
    given = make()
    answer = said(Registry, given)
    assert answer == refusal("owners: must be a tuple of owners")


@pytest.mark.parametrize(
    "make",
    [
        lambda: None,
        lambda: [gives(declared).NODE],
        lambda: gives(declared).NODE,
        lambda: "sample.node",
        lambda: (None,),
        lambda: (gives(declared).NODE, gives(declared).Node),
        lambda: ([gives(declared).NODE],),
        lambda: ("sample.node",),
        lambda: (gone(),),
        lambda: (Unshown(),),
        lambda: (StandIn(DocType),),
        lambda: (Mute,),
    ],
)
def test_an_owner_has_a_tuple_of_doctypes(make: Callable[[], object]) -> None:
    given = make()
    words = refusal("sample: must have a tuple of DocTypes")
    answer = said(Owner, "sample", given)
    assert answer == words


@pytest.mark.parametrize(
    ("make", "shown"),
    [
        (lambda: "", ""),
        (lambda: "a.b", "a.b"),
        (lambda: "_a", "_a"),
        (lambda: None, "None"),
        (lambda: Text("sample"), "sample"),
        (gone, "ProxyType"),
        (lambda: 10**5000, "int"),
        (Unshown, "Unshown"),
    ],
)
def test_an_owner_has_a_name(make: Callable[[], object], shown: str) -> None:
    rule = "must be ASCII letters, digits and _, starting with a letter"
    given = make()
    answer = said(Owner, given)
    assert answer == refusal(f"{shown}: {rule}")


def _twin() -> type[Record]:
    """Give a record with the name and fields of ``Node``: another class."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=9), default="secret")

    return Node


@pytest.mark.parametrize(
    ("make", "shown"),
    [
        (lambda: gives(_twin), "Node"),
        (lambda: gives(declared).Twin, "Twin"),
        (lambda: Record, "Record"),
        (lambda: int, "int"),
        (lambda: 0, "0"),
        (lambda: None, "None"),
        (lambda: "sample.node", "sample.node"),
        (gone, "ProxyType"),
        (lambda: 10**5000, "int"),
        (Unshown, "Unshown"),
        (lambda: Mute, "Mute"),
        (lambda: StandIn(type), "StandIn"),
        (lambda: gives(declared).NODE, "DocType"),
    ],
)
def test_a_class_that_is_not_there(make: Callable[[], object], shown: str) -> None:
    given = make()
    words = refusal(f"{shown}: must be in the registry")
    answer = said(getitem, gives(declared).HERE, given)
    assert answer == words


@pytest.mark.parametrize(
    ("make", "key"),
    [
        (lambda: "sample.other", "sample.other"),
        (lambda: "sample", "sample"),
        (lambda: "", ""),
        (lambda: None, ""),
        (lambda: 10**5000, ""),
        (list, ""),
        (lambda: Text("sample.node"), ""),
        (lambda: StandIn(str), ""),
        (gone, ""),
        (Unshown, ""),
        (lambda: b"sample.node", ""),
        (lambda: gives(Ref, gives(declared).NODE, UUID(int=1)), ""),
        (lambda: "sample-node", "sample-node"),
        (lambda: "sampleXnode", "sampleXnode"),
        (lambda: "Sample.node", "Sample.node"),
        (lambda: "sample.node ", "sample.node "),
        (lambda: "sample.node\n", "sample.node\n"),
        (lambda: "sample.nod", "sample.nod"),
        (lambda: "sample.\uff4eode", "sample.\uff4eode"),
        (lambda: "\ud800", "\ud800"),
        (lambda: "sample.\x00", "sample.\x00"),
        (lambda: gives(declared).Node, ""),
        (lambda: " sample.node", " sample.node"),
        (lambda: "sample.\u212a", "sample.\u212a"),
        (lambda: "node", "node"),
    ],
)
def test_an_unknown_key_is_an_answer(make: Callable[[], object], key: str) -> None:
    w = gives(declared)
    answer = gives(eq, gives(w.HERE.find, make()), unknown(key))
    assert answer


def _of_metaclass(*, alike: bool) -> tuple[type[Record], type[Record]]:
    """Give two records whose classes can't be hashed, or claim to be one."""

    @dataclass(init=False, unsafe_hash=alike)
    class Meta(type(Record)):
        pass

    class One(Record, metaclass=Meta):
        name: Declared[str] = field(TextField(max_length=9))

    class Two(Record, metaclass=Meta):
        name: Declared[str] = field(TextField(max_length=9))

    return One, Two


@pytest.mark.parametrize("alike", [False, True], ids=["unhashable", "equal"])
def test_classes_are_told_apart_by_identity(*, alike: bool) -> None:
    first, second = gives(_of_metaclass, alike=alike)
    one, two = kind_of("sample.one", 1, first), kind_of("sample.two", 1, second)
    assert one.record is not two.record
    answer = gives(eq, one.record, two.record)
    assert answer
    here = registry_of(owner_of("sample", one, two))
    answer = gives(getitem, here, one.record)
    assert answer.doctype is one
    answer = gives(getitem, here, two.record)
    assert answer.doctype is two
    again = kind_of("sample.again", 1, one.record)
    owner = owner_of("sample", one, two, again)
    rule = "One: must have one key, not sample.again and sample.one"
    answer = said(Registry, (owner,))
    assert answer == refusal(rule)


class Several(tuple[DocType[Record], ...]):
    """An honest subclass, which is not exactly a tuple."""

    __slots__ = ()


def test_the_doctypes_of_an_owner_are_exactly_a_tuple() -> None:
    several = Several((gives(declared).NODE,))
    words = refusal("sample: must have a tuple of DocTypes")
    answer = said(Owner, "sample", several)
    assert answer == words


def test_a_key_read_from_data_is_found() -> None:
    w = gives(declared)
    answer = gives(eq, gives(w.HERE.find, anew("sample.node")), accepted(w.NODE))
    assert answer


def test_the_order_is_that_of_the_texts() -> None:
    """Not of numbers in them, nor of their parts at ``_``: as Python orders text."""
    w = gives(declared)

    def kinds(owner: str) -> tuple[DocType[Record], ...]:
        def record() -> type[Record]:
            class Page(Record):
                name: Declared[str] = field(TextField(max_length=9))

            return Page

        keys = ("x_b", "x2", "xB", "x10")
        return tuple(kind_of(f"{owner}.{key}", 1, gives(record)) for key in keys)

    owners = [owner_of(name, *kinds(name)) for name in ("a_b", "a2", "aB", "a10")]
    here = registry_of(*owners, w.MEASURE)
    names = [one.name for one in here.owners]
    assert names == ["a10", "a2", "aB", "a_b", "measure"]
    keys = [read(one, "key") for one in read(owners[0], "doctypes")]
    assert keys == ["a_b.x10", "a_b.x2", "a_b.xB", "a_b.x_b"]
    keys = [read(one, "key") for one in read(here, "doctypes")]
    ends = ("x10", "x2", "xB", "x_b")
    wanted = [f"{name}.{end}" for name in names[:4] for end in ends]
    assert keys == [*wanted, "measure.point"]


def test_a_record_with_a_field_called_id_is_owned_like_any_other() -> None:
    def numbered() -> type[Record]:
        class Page(Record):
            id: Declared[str] = field(TextField(max_length=9))

        return Page

    record = gives(numbered)
    kind = kind_of("sample.page", 1, record)
    here = registry_of(owner_of("sample", kind))
    held = gives(getitem, here, record)
    assert held.doctype is kind


def test_the_name_of_a_class_is_not_a_class() -> None:
    w = gives(declared)
    answer = said(getitem, w.HERE, "Node")
    assert answer == refusal("Node: must be in the registry")
    found = gives(w.HERE.find, "Node")
    wanted = unknown("Node")
    same = gives(eq, found, wanted)
    assert same is True


def test_a_class_inside_a_class_is_named_by_its_own_name() -> None:
    def inside() -> type[Record]:
        class Area:
            class Inside(Record):
                name: Declared[str] = field(TextField(max_length=9))

        return Area.Inside

    record = gives(inside)
    pair = (kind_of("sample.a", 1, record), kind_of("sample.b", 1, record))
    answer = said(Registry, (owner_of("sample", *pair),))
    rule = "Inside: must have one key, not sample.a and sample.b"
    assert answer == refusal(rule)
    answer = said(getitem, registry_of(), record)
    assert answer == refusal("Inside: must be in the registry")


def test_a_text_that_no_byte_string_holds_is_still_an_answer() -> None:
    error = gives(UnknownDocType, "\ud800")
    held = read(error, "key")
    assert held == "\ud800"


def test_an_added_field_may_have_the_name_of_one_of_the_record() -> None:
    w = gives(declared)
    kind = gives(TextField, max_length=9)
    member = gives(Member, "name", kind, default="red")
    more = gives(Schema, "Made", (member,))
    own = gives(schema_of, w.Node)
    wide = gives(own.extended, "hr", more)
    wider = gives(wide.extended, "x", more)
    full = kind_of("sample.node", 1, w.Node, wider)
    here = registry_of(owner_of("sample", full))
    held = gives(getitem, here, w.Node).doctype
    assert held is full
    # Another schema under another key is still the same class.
    again = kind_of("sample.again", 1, w.Node)
    answer = said(Registry, (owner_of("sample", again, full),))
    rule = "Node: must have one key, not sample.again and sample.node"
    assert answer == refusal(rule)


@pytest.mark.parametrize("default", [False, True], ids=["needed", "may be left out"])
def test_whether_a_field_must_be_given_and_may_be_null_is_not_asked(
    *, default: bool
) -> None:
    def declare() -> type[Record]:
        kind = Nullable(TextField(max_length=9))
        if default:

            class Left(Record):
                name: Declared[str | None] = field(kind, default=None)

            return Left

        class Needed(Record):
            name: Declared[str | None] = field(kind)

        return Needed

    record = gives(declare)
    doctype = kind_of("sample.page", 1, record)
    here = registry_of(owner_of("sample", doctype))
    held = gives(getitem, here, record)
    assert held.doctype is doctype


def test_whether_a_link_finds_its_target_is_not_asked_here() -> None:
    """Nor whether what it finds has that class: both are for K08b."""

    def declare() -> type[Record]:
        class Edge(Record):
            missing: Declared[Ref[Record]] = field(Link("nowhere.node", Ref[Record]))
            other: Declared[Ref["Elsewhere"] | None] = field(  # noqa: F821
                Nullable(Link("sample.node", Ref["Elsewhere"])),
                default=None,
            )

        return Edge

    record = gives(declare)
    kind = kind_of("sample.edge", 1, record)
    w = gives(declared)
    here = registry_of(owner_of("sample", kind, w.NODE))
    keys = [read(one, "key") for one in read(here, "doctypes")]
    assert keys == ["sample.edge", "sample.node"]


@pytest.mark.parametrize("name", ["from", "None", "match"])
def test_an_owner_may_be_named_as_a_word_of_python(name: str) -> None:
    owner = gives(Owner, name)
    held = read(owner, "name")
    assert held == name


def test_what_is_shown_of_no_doctypes() -> None:
    bare = gives(Owner, "bare")
    for shown in (bare, registry_of(bare)):
        answer = gives(repr, shown)
        assert "bare" in answer
    answer = gives(repr, registry_of())
    assert "Registry" in answer


@pytest.mark.parametrize(
    "rightful",
    [
        lambda w: (w.NODE,),
        lambda w: (kind_of("sample.node", 2, w.Item),),
        lambda _: (),
    ],
    ids=["it has it too", "it has another", "it has none"],
)
def test_one_in_the_wrong_owner_is_told_of_that_owner(
    rightful: Callable[[SimpleNamespace], tuple[DocType[Record], ...]],
) -> None:
    w = gives(declared)
    messages = all_orders(("tail", (w.NODE,)), ("sample", rightful(w)))
    assert messages == {refusal("tail: must not own sample.node")}


def test_an_owner_of_an_equal_name_is_the_same_owner() -> None:
    owners = (gives(Owner, "sample"), gives(Owner, anew("sample")))
    answer = said(Registry, owners)
    assert answer == refusal("sample: must be an owner once")


class Owners(tuple[Owner, ...]):
    """An honest subclass, which is not exactly a tuple."""

    __slots__ = ()


def test_the_owners_are_exactly_a_tuple() -> None:
    given = Owners((gives(declared).SAMPLE,))
    answer = said(Registry, given)
    assert answer == refusal("owners: must be a tuple of owners")


@pytest.mark.parametrize(
    ("make", "shown"),
    [
        (lambda: "", ""),
        (lambda: 1.5, "float"),
        (lambda: b"Node", "bytes"),
        (lambda: weakref.proxy(gives(declared).Node), "CallableProxyType"),
    ],
    ids=["empty text", "a part of a number", "bytes", "a stand-in for a class"],
)
def test_what_only_resembles_a_class_is_named_by_what_it_is(
    make: Callable[[], object], shown: str
) -> None:
    given = make()
    answer = said(getitem, gives(declared).HERE, given)
    assert answer == refusal(f"{shown}: must be in the registry")


class Prying:
    """Notes and fails when asked for its text, its hash or whether it is equal."""

    asked: ClassVar[list[str]] = []

    @override
    def __str__(self) -> str:
        Prying.asked.append("__str__")
        raise RuntimeError

    @override
    def __repr__(self) -> str:
        Prying.asked.append("__repr__")
        raise RuntimeError

    @override
    def __eq__(self, other: object) -> bool:
        Prying.asked.append("__eq__")
        raise RuntimeError

    @override
    def __hash__(self) -> int:
        Prying.asked.append("__hash__")
        raise RuntimeError


def test_find_asks_nothing_of_what_is_no_text() -> None:
    Prying.asked.clear()
    found = gives(gives(declared).HERE.find, Prying())
    assert Prying.asked == []
    wanted = unknown("")
    same = gives(eq, found, wanted)
    assert same is True


def test_a_registry_knows_only_what_it_was_given() -> None:
    w = gives(declared)
    later = kind_of("sample.node", 7, w.Node)
    nothing = gives(registry_of().find, "sample.node")
    same = gives(eq, nothing, unknown("sample.node"))
    assert same is True
    other = registry_of(owner_of("sample", later))
    held = gives(getitem, other, w.Node)
    assert held.doctype is later
    held = gives(getitem, w.HERE, w.Node)
    assert held.doctype is w.NODE


def test_a_revision_counts_and_what_was_asked_before_does_not() -> None:
    w = gives(declared)
    first = registry_of(owner_of("sample", w.NODE))
    same = registry_of(owner_of("sample", w.NODE))
    later = registry_of(owner_of("sample", kind_of("sample.node", 7, w.Node)))
    differ = gives(ne, first, later)
    assert differ is True
    gives(getitem, first, w.Node)
    gives(first.find, "sample.node")
    gives(first.find, "sample.other")
    read(first, "doctypes")
    alike = gives(eq, first, same)
    assert alike is True
    one = gives(hash, first)
    two = gives(hash, same)
    assert one == two


@pytest.mark.parametrize("name", ["class", "version", "tenant"])
def test_no_name_of_an_owner_is_reserved(name: str) -> None:
    w = gives(declared)
    kind = kind_of(f"{name}.tenant", 1, w.Node)
    here = registry_of(owner_of(name, kind))
    held = gives(getitem, here, w.Node)
    assert held.doctype is kind


def test_two_classes_alike_in_name_and_fields_are_two() -> None:
    w = gives(declared)
    other = gives(_twin)
    kind = kind_of("other.node", 1, other)
    here = registry_of(owner_of("sample", w.NODE), owner_of("other", kind))
    held = gives(getitem, here, other)
    assert held.doctype is kind


def test_one_class_under_two_keys_whatever_the_revision() -> None:
    w = gives(declared)
    other = kind_of("other.node", 2, w.Node)
    messages = all_orders(("sample", (w.NODE,)), ("other", (other,)))
    rule = "Node: must have one key, not other.node and sample.node"
    assert messages == {refusal(rule)}


def test_alone_every_revision_is_good() -> None:
    w = gives(declared)
    later = kind_of("sample.node", 7, w.Node)
    here = registry_of(owner_of("sample", later))
    found = gives(here.find, "sample.node")
    same = gives(eq, found, accepted(later))
    assert same is True


def test_what_a_registry_gives_is_no_doctype_to_own() -> None:
    w = gives(declared)
    held = gives(getitem, w.HERE, w.Node)
    answer = said(Owner, "sample", (held,))
    assert answer == refusal("sample: must have a tuple of DocTypes")


def test_the_owner_in_a_key_is_in_the_same_case() -> None:
    w = gives(declared)
    other = kind_of("Sample.node", 1, w.Node)
    messages = all_orders(("sample", (other,)))
    assert messages == {refusal("sample: must not own Sample.node")}


def test_the_lowest_name_comes_first_whatever_the_fault() -> None:
    w = gives(declared)
    node = ("sample", (w.NODE,))
    messages = all_orders(node, ("zz", (w.NODE,)))
    assert messages == {refusal("zz: must not own sample.node")}
    messages = all_orders(node, ("zz", (w.NODE,)), ("aa", ()), ("aa", ()))
    assert messages == {refusal("aa: must be an owner once")}


def test_an_owner_refuses_only_its_name_and_what_is_no_tuple_of_doctypes() -> None:
    """What stands side by side is judged by the registry."""
    w = gives(declared)
    for name, kinds in (("measure", (w.NODE,)), ("sample", (w.NODE, w.NODE))):
        owner = owner_of(name, *kinds)
        held = read(owner, "doctypes")
        assert held == kinds


def test_the_order_is_that_of_code_points() -> None:
    w = gives(declared)
    pair = (kind_of("a.a", 1, w.Node), kind_of("a.B", 1, w.Item))
    owners = (owner_of("a", *pair), gives(Owner, "B"), gives(Owner, "a10"))
    here = registry_of(*owners, gives(Owner, "a2"))
    names = [one.name for one in here.owners]
    assert names == ["B", "a", "a10", "a2"]
    keys = [read(one, "key") for one in read(here, "doctypes")]
    assert keys == ["a.B", "a.a"]


class Alone(Enum):
    """A choice that has no hash."""

    A = 1

    @override
    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def test_registries_that_differ_do_not_all_have_one_hash() -> None:
    # The numbers are Python's business; that they depend on the owners is not.
    w = gives(declared)
    second = kind_of("sample.node", 2, w.Node)
    compositions = (
        (),
        (w.SAMPLE,),
        (w.MEASURE,),
        (w.SAMPLE, w.MEASURE),
        (owner_of("sample", second, w.ITEM), w.MEASURE),
        (gives(Owner, "bare"), w.MEASURE),
    )
    hashes = set[int]()
    for owners in compositions:
        first = gives(hash, registry_of(*owners))
        again = gives(hash, registry_of(*reversed(owners)))
        assert first == again
        hashes.add(first)
    assert len(hashes) > 1


def test_a_registry_has_a_hash_also_where_a_class_or_a_setting_has_none() -> None:
    def chosen() -> type[Record]:
        @dataclass(init=False)
        class Meta(type(Record)):
            pass

        class Chosen(Record, metaclass=Meta):
            one: Declared[Alone] = field(ChoiceField(choices=Alone))

        return Chosen

    record = gives(chosen)
    one = registry_of(owner_of("sample", kind_of("sample.chosen", 1, record)))
    two = registry_of(owner_of("sample", kind_of("sample.chosen", 1, record)))
    first = gives(hash, one)
    second = gives(hash, two)
    assert first == second


@pytest.mark.parametrize("name", [" sample", "sample ", "\u212a"])
def test_a_name_near_that_of_an_owner_is_refused(name: str) -> None:
    refused = refuses(DefinitionError, Owner, name, ())
    words = "must be ASCII letters, digits and _, starting with a letter"
    assert str(refused) == f"{name}: {words}"


def test_a_key_one_character_away_is_unknown_or_another() -> None:
    w = gives(declared)
    right = "s01.node_01"
    mine = kind_of(right, 1, w.Node)
    alone = registry_of(owner_of("s01", mine))
    wrong = []
    for near in neighbours(right):
        found = gives(alone.find, near)
        if gives(ne, found, unknown(near)):
            wrong.append((near, "found"))
        if not is_key(near):
            continue
        other = kind_of(near, 1, w.Item)
        owner = near.partition(".")[0]
        if owner == "s01":
            both = registry_of(owner_of("s01", mine, other))
        else:
            both = registry_of(owner_of("s01", mine), owner_of(owner, other))
        first = gives(both.find, right)
        second = gives(both.find, near)
        if gives(ne, first, accepted(mine)) or gives(ne, second, accepted(other)):
            wrong.append((near, "mixed up"))
    assert wrong == []


def test_an_owner_one_character_away_owns_nothing_of_it() -> None:
    w = gives(declared)
    mine = kind_of("s01.node_01", 1, w.Node)
    wrong = []
    for near in neighbours("s01"):
        answer = said(Owner, near, (mine,))
        if is_name(near):
            owner = owner_of(near, mine)
            answer = said(Registry, (owner,))
            if answer != refusal(f"{near}: must not own s01.node_01"):
                wrong.append((near, answer))
            # Two owners that far apart are two.
            answer = said(Registry, (gives(Owner, "s01"), gives(Owner, near)))
            if answer != "made":
                wrong.append((near, answer))
        elif not answer.startswith("DefinitionError: "):
            wrong.append((near, answer))
    assert wrong == []
