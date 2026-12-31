"""The DocTypes of one application, by owner, found by key or by class."""

import weakref
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import cache
from itertools import permutations
from operator import getitem
from types import SimpleNamespace
from typing import ClassVar, final, override

import pytest
from fixed import anew, assert_fixed, gives, said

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
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.text_field import TextField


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
    found = gives(w.HERE.find, expected.key)
    assert isinstance(found, Accepted)
    assert found.value is expected


def test_every_order_gives_the_same_registry() -> None:
    w = gives(declared)
    for kinds in permutations((w.NODE, w.ITEM)):
        sample = owner_of("sample", *kinds)
        assert sample == w.SAMPLE
        assert gives(hash, sample) == gives(hash, w.SAMPLE)
        assert sample.doctypes == (w.ITEM, w.NODE)
        for owners in permutations((sample, w.MEASURE)):
            made = registry_of(*owners)
            assert made == w.HERE
            assert gives(hash, made) == gives(hash, w.HERE)
            assert made.owners == (w.MEASURE, w.SAMPLE)
            assert made.doctypes == (w.POINT, w.ITEM, w.NODE)


def test_keys_are_in_order_also_where_one_owner_starts_as_another() -> None:
    w = gives(declared)

    def other_record() -> type[Record]:
        class Other(Record):
            name: Declared[str] = field(TextField(max_length=9))

        return Other

    short = owner_of("a", kind_of("a.z", 1, w.Item))
    longer = owner_of("a_b", kind_of("a_b.a", 1, gives(other_record)))
    keys = [one.key for one in registry_of(longer, short).doctypes]
    assert keys == ["a.z", "a_b.a"]


def test_an_empty_one_and_an_owner_without_doctypes() -> None:
    empty = registry_of()
    assert empty.owners == ()
    assert empty.doctypes == ()
    bare = registry_of(gives(Owner, "bare"))
    assert bare.owners[0].doctypes == ()
    assert bare.doctypes == ()
    assert bare != empty
    for here in (empty, bare):
        assert gives(here.find, "bare.node") == unknown("bare.node")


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
    assert [one.key for one in held.schema.members] == ["name", "hr.shade"]


def test_two_registries_know_nothing_of_each_other() -> None:
    w = gives(declared)
    other = kind_of("sample.node", 2, w.Item)
    one = registry_of(owner_of("sample", w.NODE))
    two = registry_of(owner_of("sample", other))
    assert one != two
    assert gives(one.find, "sample.node") == accepted(w.NODE)
    assert gives(two.find, "sample.node") == accepted(other)
    assert gives(getitem, two, w.Item).doctype is other
    with pytest.raises(DefinitionError):
        two[w.Node]
    with pytest.raises(DefinitionError):
        one[w.Item]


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
    assert again == w.HERE
    assert gives(hash, again) == gives(hash, w.HERE)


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

    assert added("1.00") == added("1.00")
    assert added("1.00") != added("1.0")


@final
@dataclass(frozen=True)
class Counting(FieldType[int, Absence]):
    """A kind that keeps count of what it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[int]:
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
    assert gives(getitem, here, record).doctype is kind
    assert gives(here.find, "sample.count") == accepted(kind)
    assert gives(here.find, "sample.other")
    assert here == gives(Registry, here.owners)
    assert gives(hash, here)
    assert gives(repr, here)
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
    with pytest.raises(TypeError):
        w.HERE[w.Node] = w.NODE
    with pytest.raises(TypeError):
        del w.HERE[w.Node]
    with pytest.raises((TypeError, ValueError)):
        replace(w.HERE, doctypes=())
    with pytest.raises(DefinitionError):
        replace(w.HERE, owners=(w.SAMPLE, w.SAMPLE))
    with pytest.raises(DefinitionError):
        replace(w.SAMPLE, doctypes=[w.NODE])
    assert gives(replace, w.HERE, owners=(w.MEASURE,)).doctypes == (w.POINT,)
    assert w.HERE.doctypes == (w.POINT, w.ITEM, w.NODE)


def test_repr_shows_names_and_keys_and_no_default() -> None:
    w = gives(declared)
    shown = gives(repr, w.HERE)
    for part in ("sample", "measure", "sample.node", "sample.item", "measure.point"):
        assert part in shown
    assert "secret" not in shown + gives(repr, w.SAMPLE)
    huge = kind_of("sample.node", 10**5000, w.Node)
    assert "sample.node" in gives(repr, registry_of(owner_of("sample", huge)))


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
    assert said(Registry, given) == refusal("owners: must be a tuple of owners")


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
    assert said(Registry, given) == refusal("owners: must be a tuple of owners")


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
    assert said(Owner, "sample", given) == words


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
    assert said(Owner, given) == refusal(f"{shown}: {rule}")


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
    assert said(getitem, gives(declared).HERE, given) == words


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
    ],
)
def test_an_unknown_key_is_an_answer(make: Callable[[], object], key: str) -> None:
    w = gives(declared)
    assert gives(w.HERE.find, make()) == unknown(key)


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
    assert one.record == two.record
    here = registry_of(owner_of("sample", one, two))
    assert gives(getitem, here, one.record).doctype is one
    assert gives(getitem, here, two.record).doctype is two
    again = kind_of("sample.again", 1, one.record)
    owner = owner_of("sample", one, two, again)
    rule = "One: must have one key, not sample.again and sample.one"
    assert said(Registry, (owner,)) == refusal(rule)


class Several(tuple[DocType[Record], ...]):
    """An honest subclass, which is not exactly a tuple."""

    __slots__ = ()


def test_the_doctypes_of_an_owner_are_exactly_a_tuple() -> None:
    several = Several((gives(declared).NODE,))
    words = refusal("sample: must have a tuple of DocTypes")
    assert said(Owner, "sample", several) == words


def test_a_key_read_from_data_is_found() -> None:
    w = gives(declared)
    assert gives(w.HERE.find, anew("sample.node")) == accepted(w.NODE)
