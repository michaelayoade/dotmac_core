"""The DocTypes of one application, by owner, found by key or by class."""

import weakref
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import permutations
from typing import ClassVar, final, override

import pytest
from fixed import anew, assert_fixed, tried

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


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9), default="secret")


class Item(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Point(Record):
    name: Declared[str] = field(TextField(max_length=9))


NODE = define("sample.node", 1, Node).doctype
ITEM = define("sample.item", 1, Item).doctype
POINT = define("measure.point", 1, Point).doctype
SAMPLE = Owner("sample", (NODE, ITEM))
MEASURE = Owner("measure", (POINT,))
HERE = Registry((SAMPLE, MEASURE))


@pytest.mark.parametrize(("record", "kind"), [(Node, NODE), (Item, ITEM)])
def test_by_class_and_by_key(record: type[Record], kind: DocType[Record]) -> None:
    assert type(HERE[record]) is Defined
    assert HERE[record].doctype is kind
    found = HERE.find(kind.key)
    assert isinstance(found, Accepted)
    assert found.value is kind


def test_every_order_gives_the_same_registry() -> None:
    for kinds in permutations((NODE, ITEM)):
        sample = Owner("sample", kinds)
        assert sample == SAMPLE
        assert hash(sample) == hash(SAMPLE)
        assert sample.doctypes == (ITEM, NODE)
        for owners in permutations((sample, MEASURE)):
            made = Registry(owners)
            assert made == HERE
            assert hash(made) == hash(HERE)
            assert made.owners == (MEASURE, SAMPLE)
            assert made.doctypes == (POINT, ITEM, NODE)


def test_keys_are_in_order_also_where_one_owner_starts_as_another() -> None:
    class Other(Record):
        name: Declared[str] = field(TextField(max_length=9))

    short = Owner("a", (define("a.z", 1, Item).doctype,))
    longer = Owner("a_b", (define("a_b.a", 1, Other).doctype,))
    assert [one.key for one in Registry((longer, short)).doctypes] == ["a.z", "a_b.a"]


def test_an_empty_one_and_an_owner_without_doctypes() -> None:
    empty = Registry(())
    assert empty.owners == ()
    assert empty.doctypes == ()
    bare = Registry((Owner("bare"),))
    assert bare.owners[0].doctypes == ()
    assert bare.doctypes == ()
    assert bare != empty
    for here in (empty, bare):
        assert here.find("bare.node") == Rejected((UnknownDocType("bare.node"),))


def test_a_doctype_keeps_its_extended_schema() -> None:
    more = Schema("Made", (Member("shade", TextField(max_length=9), default="red"),))
    full = define(
        "sample.node", 1, Node, schema=schema_of(Node).extended("hr", more)
    ).doctype
    here = Registry((Owner("sample", (full,)),))
    assert here[Node].doctype.schema is full.schema
    assert [one.key for one in here[Node].doctype.schema.members] == [
        "name",
        "hr.shade",
    ]


def test_two_registries_know_nothing_of_each_other() -> None:
    other = define("sample.node", 2, Item).doctype
    one = Registry((Owner("sample", (NODE,)),))
    two = Registry((Owner("sample", (other,)),))
    assert one != two
    assert one.find("sample.node") == Accepted(NODE)
    assert two.find("sample.node") == Accepted(other)
    assert two[Item].doctype is other
    with pytest.raises(DefinitionError):
        two[Node]
    with pytest.raises(DefinitionError):
        one[Item]


def test_equal_as_doctypes_are() -> None:
    again = Registry(
        (
            Owner("measure", (define("measure.point", 1, Point).doctype,)),
            Owner(
                "sample",
                (
                    define("sample.node", 1, Node).doctype,
                    define("sample.item", 1, Item).doctype,
                ),
            ),
        )
    )
    assert again == HERE
    assert hash(again) == hash(HERE)


def test_not_equal_with_a_default_of_another_scale() -> None:
    class Price(Record):
        name: Declared[str] = field(TextField(max_length=9))

    def added(value: str) -> Registry:
        kind = DecimalField(max_digits=5, decimal_places=2)
        more = Schema("Made", (Member("sum", kind, default=Decimal(value)),))
        schema = schema_of(Price).extended("hr", more)
        doctype = define("sample.price", 1, Price, schema=schema).doctype
        return Registry((Owner("sample", (doctype,)),))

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
    class Count(Record):
        count: Declared[int] = field(Counting(), default=2)

    kind = define("sample.count", 1, Count).doctype
    Counting.asked.clear()
    here = Registry((Owner("sample", (kind,)),))
    assert here[Count].doctype is kind
    assert here.find("sample.count") == Accepted(kind)
    assert here.find("sample.other")
    assert here == Registry(here.owners)
    assert hash(here)
    assert repr(here)
    assert Counting.asked == []


@pytest.mark.parametrize("answer", [HERE, SAMPLE, UnknownDocType("a.b")])
def test_nothing_of_it_changes(answer: object) -> None:
    assert_fixed(answer)


def test_nothing_is_added_removed_or_replaced() -> None:
    with pytest.raises(TypeError):
        HERE[Node] = NODE
    with pytest.raises(TypeError):
        del HERE[Node]
    with pytest.raises((TypeError, ValueError)):
        replace(HERE, doctypes=())
    with pytest.raises(DefinitionError):
        replace(HERE, owners=(SAMPLE, SAMPLE))
    with pytest.raises(DefinitionError):
        replace(SAMPLE, doctypes=[NODE])
    assert replace(HERE, owners=(MEASURE,)).doctypes == (POINT,)
    assert HERE.doctypes == (POINT, ITEM, NODE)


def test_repr_shows_names_and_keys_and_no_default() -> None:
    said = repr(HERE)
    for part in ("sample", "measure", "sample.node", "sample.item", "measure.point"):
        assert part in said
    assert "secret" not in said + repr(SAMPLE)
    huge = define("sample.node", 10**5000, Node).doctype
    assert "sample.node" in repr(Registry((Owner("sample", (huge,)),)))


def refused(make: Callable[[], object]) -> str:
    caught = tried(make)
    assert isinstance(caught, DefinitionError)
    return str(caught)


def all_orders(*owners: tuple[str, tuple[DocType[Record], ...]]) -> set[str]:
    """Give every message that any order of owners and DocTypes brings."""
    said: set[str] = set()
    for order in permutations(owners):
        for kinds in _each_order([kinds for _, kinds in order]):
            made = tuple(
                Owner(name, one) for (name, _), one in zip(order, kinds, strict=True)
            )
            said.add(refused(lambda made=made: Registry(made)))
    return said


def _each_order(
    groups: list[tuple[DocType[Record], ...]],
) -> list[list[tuple[DocType[Record], ...]]]:
    if not groups:
        return [[]]
    first, *rest = groups
    return [
        [one, *others] for one in permutations(first) for others in _each_order(rest)
    ]


@pytest.mark.parametrize(
    "second", [(NODE, ITEM), (define("sample.point", 1, Point).doctype,), ()]
)
def test_an_owner_is_there_once(second: tuple[DocType[Record], ...]) -> None:
    said = all_orders(("sample", (NODE, ITEM)), ("sample", second))
    assert said == {"sample: must be an owner once"}


@pytest.mark.parametrize(
    "other",
    [
        NODE,
        define("sample.node", 1, Item).doctype,
        define("sample.node", 2, Node).doctype,
    ],
    ids=["same", "class", "revision"],
)
def test_a_key_is_there_once(other: DocType[Record]) -> None:
    said = all_orders(("sample", (NODE, other)))
    assert said == {"sample.node: must be there once"}


def test_a_doctype_stands_with_its_owner() -> None:
    said = all_orders(("measure", (NODE,)))
    assert said == {"measure: must not own sample.node"}
    like = define("samples.node", 1, Node).doctype
    assert all_orders(("sample", (like,))) == {"sample: must not own samples.node"}


def test_a_class_has_one_key() -> None:
    other = define("other.node", 1, Node).doctype
    said = all_orders(("sample", (NODE,)), ("other", (other,)))
    assert said == {"Node: must have one key, not other.node and sample.node"}
    again = define("sample.again", 1, Node).doctype
    third = define("sample.third", 1, Node).doctype
    said = all_orders(("sample", (NODE, third, again)))
    assert said == {"Node: must have one key, not sample.again and sample.node"}


def test_the_lowest_name_then_the_lowest_key_is_said_first() -> None:
    wrong = define("zeta.node", 1, Item).doctype
    assert all_orders(("alpha", (wrong,)), ("beta", ()), ("beta", ())) == {
        "alpha: must not own zeta.node"
    }
    assert all_orders(("alpha", ()), ("alpha", ()), ("beta", (wrong,))) == {
        "alpha: must be an owner once"
    }
    pair = (define("a.x", 1, Node).doctype, define("a.y", 1, Node).doctype)
    assert all_orders(("a", pair), ("b", (wrong,))) == {
        "Node: must have one key, not a.x and a.y"
    }
    # A key twice comes before what one of the two would bring along.
    earlier = define("a.a", 1, Item).doctype
    twice = (define("b.x", 1, Item).doctype, define("b.x", 1, Point).doctype)
    assert all_orders(("a", (earlier,)), ("b", twice)) == {"b.x: must be there once"}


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
    "class": lambda: Node,
    "text": lambda: "sample",
    "gone": gone,
    "long": lambda: 10**5000,
    "unshown": Unshown,
    "mute": lambda: Mute,
}


@pytest.mark.parametrize(
    "make",
    [*WRONG.values(), lambda: (None,), lambda: (NODE,), lambda: [SAMPLE]],
)
def test_what_is_no_tuple_of_owners_is_refused(make: Callable[[], object]) -> None:
    given = make()
    assert refused(lambda: Registry(given)) == "owners: must be a tuple of owners"


@pytest.mark.parametrize(
    "make",
    [
        lambda: (SAMPLE, StandIn(Owner)),
        lambda: (gone(),),
        lambda: ([SAMPLE],),
    ],
)
def test_nothing_else_stands_among_owners(make: Callable[[], object]) -> None:
    given = make()
    assert refused(lambda: Registry(given)) == "owners: must be a tuple of owners"


@pytest.mark.parametrize(
    "make",
    [
        lambda: None,
        lambda: [NODE],
        lambda: NODE,
        lambda: "sample.node",
        lambda: (None,),
        lambda: (NODE, Node),
        lambda: ([NODE],),
        lambda: ("sample.node",),
        lambda: (gone(),),
        lambda: (Unshown(),),
        lambda: (StandIn(DocType),),
        lambda: (Mute,),
    ],
)
def test_an_owner_has_a_tuple_of_doctypes(make: Callable[[], object]) -> None:
    given = make()
    said = refused(lambda: Owner("sample", given))
    assert said == "sample: must have a tuple of DocTypes"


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
    assert refused(lambda: Owner(given)) == f"{shown}: {rule}"


class Twin(Record):
    name: Declared[str] = field(TextField(max_length=9), default="secret")


def _twin() -> type[Record]:
    """Give a record with the name and fields of ``Node``: another class."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=9), default="secret")

    return Node


@pytest.mark.parametrize(
    ("make", "shown"),
    [
        (_twin, "Node"),
        (lambda: Twin, "Twin"),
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
        (lambda: NODE, "DocType"),
    ],
)
def test_a_class_that_is_not_there(make: Callable[[], object], shown: str) -> None:
    given = make()
    assert refused(lambda: HERE[given]) == f"{shown}: must be in the registry"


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
    assert HERE.find(make()) == Rejected((UnknownDocType(key),))


def _of_metaclass(*, alike: bool) -> tuple[DocType[Record], DocType[Record]]:
    """Give kinds of two records whose classes can't be hashed, or claim to be one."""

    @dataclass(init=False, unsafe_hash=alike)
    class Meta(type(Record)):
        pass

    class One(Record, metaclass=Meta):
        name: Declared[str] = field(TextField(max_length=9))

    class Two(Record, metaclass=Meta):
        name: Declared[str] = field(TextField(max_length=9))

    return define("sample.one", 1, One).doctype, define("sample.two", 1, Two).doctype


@pytest.mark.parametrize("alike", [False, True], ids=["unhashable", "equal"])
def test_classes_are_told_apart_by_identity(*, alike: bool) -> None:
    one, two = _of_metaclass(alike=alike)
    assert one.record is not two.record
    assert one.record == two.record
    here = Registry((Owner("sample", (one, two)),))
    assert here[one.record].doctype is one
    assert here[two.record].doctype is two
    again = define("sample.again", 1, one.record).doctype
    owner = Owner("sample", (one, two, again))
    said = refused(lambda: Registry((owner,)))
    assert said == "One: must have one key, not sample.again and sample.one"


class Several(tuple[DocType[Record], ...]):
    """An honest subclass, which is not exactly a tuple."""

    __slots__ = ()


def test_the_doctypes_of_an_owner_are_exactly_a_tuple() -> None:
    several = Several((NODE,))
    said = refused(lambda: Owner("sample", several))
    assert said == "sample: must have a tuple of DocTypes"


def test_a_key_read_from_data_is_found() -> None:
    assert HERE.find(anew("sample.node")) == Accepted(NODE)
