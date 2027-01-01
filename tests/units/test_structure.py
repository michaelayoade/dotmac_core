"""Owned rows, trees and the way back of a link: K07b."""

import sys
import weakref
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import cache
from itertools import permutations
from operator import eq, ne
from types import SimpleNamespace
from typing import Any, ClassVar, final, override
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, gives, namesake, read, refuses, said
from stops import walked

from dotmac_core.boolean_field import BooleanField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree
from dotmac_core.text_field import TextField


def _declare() -> SimpleNamespace:
    """Declare what these tests are asked with."""

    @final
    @dataclass(frozen=True)
    class Outside(FieldType[int, Absence]):
        """A kind of ``int`` from outside that counts what it is asked."""

        asked: ClassVar[list[object]] = []

        @property
        @override
        def value_type(self) -> type[int]:
            self.asked.append("value_type")
            return int

        @property
        @override
        def basic(self) -> "Outside":
            self.asked.append("basic")
            return self

        @override
        def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
            self.asked.append(value)
            return Accepted(value) if type(value) is int else absence(value)

    @dataclass(frozen=True, slots=True, kw_only=True)
    class Stretched(IntegerField):
        """A class built on ``IntegerField``."""

    class First(Record):
        """Gives a DocType of ``sample.node`` before ``Node`` is there."""

        at: Declared[int] = field(IntegerField())

    first_type = define(anew("sample.node"), 1, First).doctype

    # Not ``Node``: Python keeps one ``Ref["Node"]`` for the whole process, and
    # ``test_link.py`` writes it first with a subclass of ``str``.
    class Knot(Record):
        parent: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"])), default=None
        )
        mirror: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"])), default=None
        )
        loose: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"]))
        )
        rooted: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"])),
            default=Ref(first_type, UUID(int=3)),
        )
        chosen: Declared[Ref["Item"] | None] = field(
            Nullable(Link("sample.item", Ref["Item"])), default=None
        )
        holder: Declared[Ref["Item"]] = field(Link("sample.item", Ref["Item"]))
        keeper: Declared[Ref["Point"]] = field(Link("sample.point", Ref["Point"]))
        rank: Declared[int] = field(IntegerField())
        depth: Declared[int] = field(IntegerField())
        name: Declared[str] = field(TextField(max_length=9), default="secret")

    node_type = define(anew("sample.node"), 2, Knot).doctype

    class Item(Record):
        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        spare: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        wide: Declared[Ref[Record]] = field(Link("sample.node", Ref[Record]))
        point: Declared[Ref["Point"]] = field(Link("sample.point", Ref["Point"]))
        first: Declared[Ref["Item"]] = field(Link("sample.item", Ref["Item"]))
        parent: Declared[Ref["Item"] | None] = field(
            Nullable(Link("sample.item", Ref["Item"])), default=None
        )
        maybe: Declared[Ref[Knot] | None] = field(
            Nullable(Link("sample.node", Ref[Knot]))
        )
        fallback: Declared[Ref[Knot]] = field(
            Link("sample.node", Ref[Knot]), default=Ref(node_type, UUID(int=9))
        )
        position: Declared[int] = field(IntegerField())
        weight: Declared[int] = field(IntegerField())
        perhaps: Declared[int | None] = field(Nullable(IntegerField()))
        preset: Declared[int] = field(IntegerField(), default=3)
        zero: Declared[int] = field(IntegerField(), default=0)
        bounded: Declared[int] = field(IntegerField(minimum=1, maximum=9))
        flag: Declared[bool] = field(BooleanField())
        label: Declared[str] = field(TextField(max_length=9))
        counted: Declared[int] = field(Outside())
        stretched: Declared[int] = field(Stretched())

    item_type = define(anew("sample.item"), 3, Item).doctype

    class Point(Record):
        item: Declared[Ref[Item]] = field(Link("sample.item", Ref[Item]))
        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        tag: Declared[Ref["Tag"]] = field(Link("sample.tag", Ref["Tag"]))
        line: Declared[int] = field(IntegerField())
        column: Declared[int] = field(IntegerField())

    point_type = define(anew("sample.point"), 5, Point).doctype

    class Tag(Record):
        item: Declared[Ref[Item]] = field(Link("sample.item", Ref[Item]))
        point: Declared[Ref[Point]] = field(Link("sample.point", Ref[Point]))
        spot: Declared[int] = field(IntegerField())
        size: Declared[int] = field(IntegerField())

    tag_type = define(anew("sample.tag"), 7, Tag).doctype

    class Anchor(Record):
        """Its key is lower than the others."""

        item: Declared[Ref[Item]] = field(Link("sample.item", Ref[Item]))
        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        point: Declared[Ref[Point]] = field(Link("sample.point", Ref[Point]))
        at: Declared[int] = field(IntegerField())
        by: Declared[int] = field(IntegerField())

    anchor_type = define(anew("sample.anchor"), 11, Anchor).doctype

    class Other(Record):
        """The names of ``Item``, of a record of its own."""

        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        parent: Declared[Ref["Item"] | None] = field(
            Nullable(Link("sample.item", Ref["Item"])), default=None
        )
        position: Declared[int] = field(IntegerField())

    class Extra(Record):
        """What another source adds to an item or a node."""

        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        parent: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"])), default=None
        )
        position: Declared[int] = field(IntegerField())
        more: Declared[int] = field(IntegerField())

    #: The record of an item under another key, and another record under its key.
    thing_type = define(anew("sample.thing"), 19, Item).doctype

    other_item_type = define(anew("sample.item"), 23, Other).doctype

    node_more_type = define(
        anew("sample.node"),
        13,
        Knot,
        schema=schema_of(Knot).extended("hr", schema_of(Extra)),
    ).doctype

    item_more_type = define(
        anew("sample.item"),
        17,
        Item,
        schema=schema_of(Item).extended("hr", schema_of(Extra)),
    ).doctype

    owned = Owned(item_type, by=Item.node, order=Item.position)

    tree = Tree(node_type, by=Knot.parent)

    items = Reverse(node_type, anew("items"), item_type, by=Item.node)

    item_by_node = owned

    node_by_item = Owned(node_type, by=Knot.holder, order=Knot.rank)

    node_by_point = Owned(node_type, by=Knot.keeper, order=Knot.depth)

    point_by_item = Owned(point_type, by=Point.item, order=Point.line)

    item_by_point = Owned(item_type, by=Item.point, order=Item.position)

    point_by_node = Owned(point_type, by=Point.node, order=Point.column)

    point_by_tag = Owned(point_type, by=Point.tag, order=Point.line)

    tag_by_point = Owned(tag_type, by=Tag.point, order=Tag.size)

    class BuiltOwned(Owned):
        """A class built on ``Owned``."""

    class BuiltTree(Tree):
        """A class built on ``Tree``."""

    class BuiltReverse(Reverse):
        """A class built on ``Reverse``."""

    class Mixed(Record):
        """Links where the class in ``Ref[...]``, the key and the name disagree."""

        tagged: Declared[Ref[Tag]] = field(Link("sample.node", Ref[Tag]))
        self_tag: Declared[Ref[Tag] | None] = field(
            Nullable(Link("sample.mixed", Ref[Tag]))
        )
        self_any: Declared[Ref[Record] | None] = field(
            Nullable(Link("sample.mixed", Ref[Record]))
        )
        abroad: Declared[Ref[Record]] = field(Link("other.mixed", Ref[Record]))
        abroad_up: Declared[Ref[Record] | None] = field(
            Nullable(Link("other.mixed", Ref[Record]))
        )
        capital: Declared[Ref[Record]] = field(Link("sample.Mixed", Ref[Record]))
        capital_up: Declared[Ref[Record] | None] = field(
            Nullable(Link("sample.Mixed", Ref[Record]))
        )
        rank: Declared[int] = field(IntegerField())

    mixed_type = define(anew("sample.mixed"), 1, Mixed).doctype

    other_mixed_type = define(anew("other.mixed"), 1, Mixed).doctype

    capital_type = define(anew("sample.Mixed"), 1, First).doctype

    node_as_mixed_type = define(anew("sample.node"), 31, Mixed).doctype

    class Elsewhere(Record):
        """A second record of ``sample.item``: its ``node`` goes to a point."""

        node: Declared[Ref[Point]] = field(Link("sample.point", Ref[Point]))

    elsewhere_type = define(anew("sample.item"), 29, Elsewhere).doctype

    return SimpleNamespace(
        Outside=Outside,
        Stretched=Stretched,
        First=First,
        first_type=first_type,
        Node=Knot,
        node_type=node_type,
        Item=Item,
        item_type=item_type,
        Point=Point,
        point_type=point_type,
        Tag=Tag,
        tag_type=tag_type,
        Anchor=Anchor,
        anchor_type=anchor_type,
        Other=Other,
        Extra=Extra,
        thing_type=thing_type,
        other_item_type=other_item_type,
        node_more_type=node_more_type,
        item_more_type=item_more_type,
        owned=owned,
        tree=tree,
        items=items,
        item_by_node=item_by_node,
        node_by_item=node_by_item,
        node_by_point=node_by_point,
        point_by_item=point_by_item,
        item_by_point=item_by_point,
        point_by_node=point_by_node,
        point_by_tag=point_by_tag,
        tag_by_point=tag_by_point,
        BuiltOwned=BuiltOwned,
        BuiltTree=BuiltTree,
        BuiltReverse=BuiltReverse,
        Mixed=Mixed,
        mixed_type=mixed_type,
        other_mixed_type=other_mixed_type,
        capital_type=capital_type,
        node_as_mixed_type=node_as_mixed_type,
        Elsewhere=Elsewhere,
        elsewhere_type=elsewhere_type,
    )


@cache
def own() -> SimpleNamespace:
    """Declare on first use, inside ``gives``: at no time of loading."""
    return gives(_declare)


def together(structures: object) -> str:
    return str(refuses(DefinitionError, walked, structures))


def in_every_order(*structures: Structure) -> str:
    """Give the one message that every order of the structures gets."""
    messages = {together(order) for order in permutations(structures)}
    assert len(messages) == 1, messages
    return messages.pop()


# S: what must succeed.


def test_s1_an_item_with_owner_and_order() -> None:
    assert own().owned.doctype is own().item_type
    got = read(own().owned, "by")
    assert got == "node"
    got = read(own().owned, "order")
    assert got == "position"
    got = read(own().owned, "owner")
    assert got == "sample.node"
    other = gives(Owned, own().item_type, by=own().Item.spare, order=own().Item.weight)
    got = read(other, "by")
    got_2 = read(other, "order")
    got_3 = read(other, "owner")
    assert (got, got_2, got_3) == (
        "spare",
        "weight",
        "sample.node",
    )


def test_s1_an_owner_that_is_written_as_a_ref_of_any_record() -> None:
    wide = gives(Owned, own().item_type, by=own().Item.wide, order=own().Item.position)
    got = read(wide, "by")
    got_2 = read(wide, "owner")
    assert (got, got_2) == ("wide", "sample.node")


def test_s2_a_tree_two_trees_by_two_links_and_one_twice() -> None:
    assert own().tree.doctype is own().node_type
    got = read(own().tree, "by")
    assert got == "parent"
    mirrored = gives(Tree, own().node_type, by=own().Node.mirror)
    got = read(mirrored, "by")
    assert got == "mirror"
    gives(walked, (own().tree, mirrored))
    gives(
        walked,
        (
            own().tree,
            gives(Tree, own().node_type, by=own().Node.parent),
            mirrored,
            own().tree,
        ),
    )


def test_s2_a_tree_by_a_link_without_a_default() -> None:
    got = said(Tree, own().node_type, by=own().Node.loose)
    assert got == "made"


def test_s3_owned_three_deep_and_an_item_that_is_a_tree() -> None:
    gives(
        walked,
        (
            gives(Owned, own().point_type, by=own().Point.item, order=own().Point.line),
            own().owned,
            gives(Tree, own().item_type, by=own().Item.parent),
        ),
    )


def test_s4_ordinary_links_to_each_other_beside_an_owner() -> None:
    choosers = gives(
        Reverse, own().item_type, "choosers", own().node_type, by=own().Node.chosen
    )
    got = read(choosers, "doctype")
    got_2 = read(choosers, "source")
    got_3 = read(choosers, "by")
    assert (
        got,
        got_2,
        got_3,
    ) == (
        own().item_type,
        own().node_type,
        "chosen",
    )
    gives(walked, (own().items, choosers, own().owned))


def test_s4_only_what_owned_says_is_followed() -> None:
    gives(
        walked,
        (
            gives(
                Owned, own().item_type, by=own().Item.node, order=own().Item.position
            ),
            gives(Tree, own().node_type, by=own().Node.parent),
            gives(
                Reverse,
                own().item_type,
                "holders",
                own().node_type,
                by=own().Node.holder,
            ),
            gives(
                Reverse, own().node_type, "items", own().item_type, by=own().Item.node
            ),
        ),
    )


def test_s4_one_record_under_two_keys_is_two_doctypes() -> None:
    thing = gives(
        Owned, own().thing_type, by=own().Item.node, order=own().Item.position
    )
    got = said(walked, (own().owned, thing))
    assert got == "made"
    itself = said(
        Owned, own().thing_type, by=own().Item.first, order=own().Item.position
    )
    assert itself == "made"
    got = refuses(DefinitionError, Tree, own().thing_type, by=own().Item.parent)
    assert str(got) == (
        "sample.thing: by must be an optional link of its own to itself"
    )


def test_s5_the_same_name_at_two_doctypes() -> None:
    one = gives(Reverse, own().node_type, "items", own().item_type, by=own().Item.node)
    two = gives(
        Reverse, own().point_type, anew("items"), own().item_type, by=own().Item.point
    )
    got = read(one, "doctype")
    got_2 = read(one, "name")
    got_3 = read(one, "source")
    got_4 = read(one, "by")
    assert (
        got,
        got_2,
        got_3,
        got_4,
    ) == (
        own().node_type,
        "items",
        own().item_type,
        "node",
    )
    gives(walked, (one, two))


def test_s5_a_way_back_for_a_required_an_optional_and_a_tree_link() -> None:
    required = gives(
        Reverse, own().node_type, "items", own().item_type, by=own().Item.node
    )
    optional = gives(
        Reverse, own().node_type, "maybes", own().item_type, by=own().Item.maybe
    )
    tree = gives(
        Reverse, own().node_type, "children", own().node_type, by=own().Node.parent
    )
    defaulted = gives(
        Reverse, own().node_type, "fallbacks", own().item_type, by=own().Item.fallback
    )
    named = [read(one, "by") for one in (required, optional, tree, defaulted)]
    assert named == [
        "node",
        "maybe",
        "parent",
        "fallback",
    ]
    gives(walked, (required, optional, tree, defaulted, own().tree))


def test_s5_two_ways_back_at_one_doctype_for_two_links() -> None:
    spares = gives(
        Reverse, own().node_type, "spares", own().item_type, by=own().Item.spare
    )
    gives(walked, (own().items, spares))


@pytest.mark.parametrize("name", ["id", "version", "tenant"])
def test_s5_names_of_the_application_are_names_here(name: str) -> None:
    got = read(
        gives(Reverse, own().node_type, name, own().item_type, by=own().Item.node),
        "name",
    )
    assert got == name


def test_s6_doctypes_with_an_extension_give_the_same_names() -> None:
    owned = gives(
        Owned, own().item_more_type, by=own().Item.node, order=own().Item.position
    )
    tree = gives(Tree, own().node_more_type, by=own().Node.parent)
    back = gives(
        Reverse, own().node_more_type, "items", own().item_more_type, by=own().Item.node
    )
    got = read(owned, "by")
    got_2 = read(owned, "order")
    got_3 = read(owned, "owner")
    assert (got, got_2, got_3) == (
        "node",
        "position",
        "sample.node",
    )
    got = read(tree, "by")
    got_2 = read(back, "name")
    got_3 = read(back, "by")
    assert (got, got_2, got_3) == (
        "parent",
        "items",
        "node",
    )


def test_s6_the_local_name_of_an_extensions_field_is_free() -> None:
    got = said(
        Reverse, own().node_more_type, "more", own().item_type, by=own().Item.node
    )
    assert got == "made"


def test_s7_nothing_is_fine() -> None:
    got = said(walked, ())
    assert got == "made"


def test_s7_the_check_answers_none() -> None:
    got = gives(walked, ())
    assert got is None
    got = gives(walked, (own().owned, own().tree, own().items))
    assert got is None


def test_s7_every_order_of_the_same_structures() -> None:
    structures = (
        own().owned,
        gives(Owned, own().point_type, by=own().Point.item, order=own().Point.line),
        own().tree,
        own().items,
        gives(
            Reverse, own().item_type, "points", own().point_type, by=own().Point.item
        ),
    )
    for order in permutations(structures):
        gives(walked, order)


def test_s7_half_a_circle_passes() -> None:
    gives(
        walked,
        (gives(Owned, own().node_type, by=own().Node.holder, order=own().Node.rank),),
    )
    gives(
        walked,
        (
            gives(Owned, own().tag_type, by=own().Tag.item, order=own().Tag.spot),
            gives(Owned, own().node_type, by=own().Node.holder, order=own().Node.rank),
        ),
    )


def made_apart(revision: int = 3, scale: str = "1.0") -> DocType[Record]:
    class More(Record):
        share: Declared[Decimal] = field(
            DecimalField(max_digits=5, decimal_places=2), default=Decimal(scale)
        )

    schema = schema_of(own().Item).extended("hr", schema_of(More))
    return define(anew("sample.item"), revision, own().Item, schema=schema).doctype


def test_s8_made_of_doctypes_made_apart_they_are_equal() -> None:
    one, two = gives(made_apart), gives(made_apart)
    assert one is not two
    pairs = (
        (
            gives(Owned, one, by=own().Item.node, order=own().Item.position),
            gives(Owned, two, by=own().Item.node, order=own().Item.position),
        ),
        (
            gives(Tree, one, by=own().Item.parent),
            gives(Tree, two, by=own().Item.parent),
        ),
        (
            gives(Reverse, own().node_type, "items", one, by=own().Item.node),
            gives(Reverse, own().node_type, anew("items"), two, by=own().Item.node),
        ),
    )
    for first, second in pairs:
        got = gives(eq, first, second)
        assert got
        got = gives(eq, gives(hash, first), gives(hash, second))
        assert got


def test_s8_a_way_back_of_a_target_made_apart_is_equal() -> None:
    one = gives(define, anew("sample.node"), 2, own().Node).doctype
    two = gives(define, anew("sample.node"), 2, own().Node).doctype
    first = gives(Reverse, one, "items", own().item_type, by=own().Item.node)
    second = gives(Reverse, two, "items", own().item_type, by=own().Item.node)
    assert one is not two
    got = gives(eq, first, second)
    assert got
    got = gives(eq, gives(hash, first), gives(hash, second))
    assert got


@pytest.mark.parametrize(("revision", "scale"), [(4, "1.0"), (3, "1.00")])
def test_s8_another_revision_or_default_is_not_equal(revision: int, scale: str) -> None:
    one, two = gives(made_apart), gives(made_apart, revision, scale)
    got = gives(
        ne,
        gives(Owned, one, by=own().Item.node, order=own().Item.position),
        gives(Owned, two, by=own().Item.node, order=own().Item.position),
    )
    assert got
    got = gives(
        ne,
        gives(Tree, one, by=own().Item.parent),
        gives(Tree, two, by=own().Item.parent),
    )
    assert got
    got = gives(
        ne,
        gives(Reverse, own().node_type, "items", one, by=own().Item.node),
        gives(Reverse, own().node_type, "items", two, by=own().Item.node),
    )
    assert got


def test_s8_another_link_order_or_name_is_not_equal() -> None:
    got = gives(
        ne,
        gives(Owned, own().item_type, by=own().Item.spare, order=own().Item.position),
        own().owned,
    )
    assert got
    got = gives(
        ne,
        gives(Owned, own().item_type, by=own().Item.node, order=own().Item.weight),
        own().owned,
    )
    assert got
    got = gives(ne, gives(Tree, own().node_type, by=own().Node.mirror), own().tree)
    assert got
    got = gives(
        ne,
        gives(Reverse, own().node_type, "rows", own().item_type, by=own().Item.node),
        own().items,
    )
    assert got
    got = gives(
        ne,
        gives(Reverse, own().node_type, "items", own().item_type, by=own().Item.spare),
        own().items,
    )
    assert got
    got = gives(
        ne,
        gives(
            Reverse, own().node_more_type, "items", own().item_type, by=own().Item.node
        ),
        own().items,
    )
    assert got


def test_s9_no_kind_is_asked() -> None:
    own().Outside.asked.clear()
    owned = gives(Owned, own().item_type, by=own().Item.node, order=own().Item.position)
    tree = gives(Tree, own().item_type, by=own().Item.parent)
    back = gives(
        Reverse, own().item_type, "points", own().point_type, by=own().Point.item
    )
    str(
        refuses(
            DefinitionError,
            Owned,
            own().item_type,
            by=own().Item.node,
            order=own().Item.counted,
        )
    )
    gives(walked, (owned, tree, back))
    assert own().Outside.asked == []


@pytest.mark.parametrize(
    "declared",
    [lambda: own().owned, lambda: own().tree, lambda: own().items],
    ids=["owned", "tree", "back"],
)
def test_s10_they_never_change(declared: Callable[[], Any]) -> None:
    one = gives(declared)
    assert_fixed(one)


def test_s10_repr_holds_keys_and_names_and_no_default() -> None:
    got = gives(repr, own().owned)
    assert got == (
        "Owned(doctype=DocType(sample.item, revision 3), by='node', "
        "order='position', owner='sample.node')"
    )
    got = gives(repr, own().tree)
    assert got == ("Tree(doctype=DocType(sample.node, revision 2), by='parent')")
    got = gives(repr, own().items)
    assert got == (
        "Reverse(doctype=DocType(sample.node, revision 2), name='items', "
        "source=DocType(sample.item, revision 3), by='node')"
    )


# R: what must be refused.


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().item_type, own().Item.position),
        lambda: (own().item_type, own().Item.maybe),
        lambda: (own().item_type, own().Item.fallback),
        lambda: (own().item_type, own().Other.node),
        lambda: (own().item_more_type, own().Extra.node),
        lambda: (own().item_type, own().Item.label),
        lambda: (own().item_type, own().Item.parent),
        lambda: (own().item_type, "node"),
    ],
    ids=[
        "a number",
        "an optional link",
        "a link with a default",
        "of another record",
        "of an extension",
        "text field",
        "an optional link to itself",
        "text",
    ],
)
def test_r1_a_wrong_link_of_an_owned(declared: Callable[[], Any]) -> None:
    doctype, by = gives(declared)
    message = str(
        refuses(DefinitionError, Owned, doctype, by=by, order=own().Item.position)
    )
    assert message == "sample.item: by must be a required link of its own"


def test_r1_a_link_to_itself() -> None:
    message = str(
        refuses(
            DefinitionError,
            Owned,
            own().item_type,
            by=own().Item.first,
            order=own().Item.position,
        )
    )
    assert message == "sample.item: must not own itself"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().item_type, own().Item.label),
        lambda: (own().item_type, own().Item.flag),
        lambda: (own().item_type, own().Item.perhaps),
        lambda: (own().item_type, own().Item.preset),
        lambda: (own().item_type, own().Item.zero),
        lambda: (own().item_type, own().Other.position),
        lambda: (own().item_more_type, own().Extra.position),
        lambda: (own().item_type, own().Item.counted),
        lambda: (own().item_type, own().Item.stretched),
        lambda: (own().item_type, own().Item.spare),
        lambda: (own().item_type, "position"),
    ],
    ids=[
        "text field",
        "a boolean",
        "an optional number",
        "with a default",
        "with the default 0",
        "of another record",
        "of an extension",
        "a kind from outside",
        "a class built on IntegerField",
        "a link",
        "text",
    ],
)
def test_r2_a_wrong_order(declared: Callable[[], Any]) -> None:
    doctype, order = gives(declared)
    message = str(
        refuses(DefinitionError, Owned, doctype, by=own().Item.node, order=order)
    )
    assert message == "sample.item: order must be a required whole number of its own"


def test_r2_a_kind_that_only_has_the_name_of_integer_field() -> None:
    def declare() -> tuple[object, ...]:
        named = type(IntegerField.__name__, (own().Outside,), {})
        kind = dataclass(frozen=True)(named)()

        class Posed(Record):
            up: Declared[Ref[own().Node]] = field(Link("sample.node", Ref[own().Node]))
            at: Declared[int] = field(kind)

        doctype = define(anew("sample.posed"), 1, Posed).doctype
        return doctype, Posed.up, Posed.at

    doctype, by, order = gives(declare)
    got = refuses(DefinitionError, Owned, doctype, by=by, order=order)
    assert str(got) == (
        "sample.posed: order must be a required whole number of its own"
    )


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().item_type, own().Item.first),
        lambda: (own().item_type, own().Item.maybe),
        lambda: (own().item_type, own().Other.parent),
        lambda: (own().item_type, own().Item.perhaps),
        lambda: (own().item_type, own().Item.position),
        lambda: (own().item_type, "parent"),
    ],
    ids=[
        "a required link to itself",
        "an optional link to another",
        "of another record",
        "an optional number",
        "a number",
        "text",
    ],
)
def test_r3_a_wrong_link_of_a_tree(declared: Callable[[], Any]) -> None:
    doctype, by = gives(declared)
    message = str(refuses(DefinitionError, Tree, doctype, by=by))
    assert message == "sample.item: by must be an optional link of its own to itself"


def test_r3_an_extensions_link_to_the_parent() -> None:
    message = str(
        refuses(DefinitionError, Tree, own().node_more_type, by=own().Extra.parent)
    )
    assert message == "sample.node: by must be an optional link of its own to itself"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: own().Item.point,
        lambda: own().Point.node,
        lambda: own().Node.parent,
        lambda: own().Item.position,
        lambda: "node",
    ],
    ids=[
        "to another DocType",
        "of a third record",
        "of the wrong side",
        "a number",
        "text",
    ],
)
def test_r4_a_wrong_link_of_a_way_back(declared: Callable[[], Any]) -> None:
    by = gives(declared)
    message = str(
        refuses(
            DefinitionError, Reverse, own().node_type, "rows", own().item_type, by=by
        )
    )
    assert message == (
        "sample.node.rows: by must be a link of its own from sample.item to sample.node"
    )


def test_r4_an_extensions_link_is_not_of_the_source() -> None:
    message = str(
        refuses(
            DefinitionError,
            Reverse,
            own().node_type,
            "rows",
            own().item_more_type,
            by=own().Extra.node,
        )
    )
    assert message == (
        "sample.node.rows: by must be a link of its own from sample.item to sample.node"
    )


@pytest.mark.parametrize("name", ["name", "parent", "rank"])
def test_r4_the_name_of_a_field(name: str) -> None:
    message = str(
        refuses(
            DefinitionError,
            Reverse,
            own().node_type,
            anew(name),
            own().item_type,
            by=own().Item.node,
        )
    )
    assert message == f"sample.node.{name}: must not be a field too"


@pytest.mark.parametrize(
    ("name", "shown"),
    [("", ""), ("a.b", "a.b"), ("_a", "_a"), (None, "None")],
    ids=["empty", "a point", "underscore", "none"],
)
def test_r4_a_name_that_is_none(name: object, shown: str) -> None:
    message = str(
        refuses(
            DefinitionError,
            Reverse,
            own().node_type,
            name,
            own().item_type,
            by=own().Item.node,
        )
    )
    assert message == (
        f"{shown}: must be ASCII letters, digits and _, starting with a letter"
    )


def test_r5_owned_by_two_links() -> None:
    message = in_every_order(
        own().owned,
        gives(Owned, own().item_type, by=own().Item.spare, order=own().Item.position),
        own().tree,
    )
    assert message == (
        "sample.item: must be owned once, not by sample.item.node to "
        "sample.node and sample.item.spare to sample.node"
    )


def test_r5_owned_in_two_orders() -> None:
    message = in_every_order(
        own().owned,
        gives(Owned, own().item_type, by=own().Item.node, order=own().Item.weight),
    )
    assert message == (
        "sample.item: must be owned once, not by sample.item.node to "
        "sample.node in the orders sample.item.position and "
        "sample.item.weight"
    )


def test_r5_the_same_owned_twice() -> None:
    assert together((own().owned, own().owned)) == (
        "sample.item: must be owned once, not again by sample.item.node to sample.node"
    )


def test_r5_two_revisions_of_one_key() -> None:
    got = gives(ne, own().item_type, own().item_more_type)
    assert got
    message = in_every_order(
        own().owned,
        gives(
            Owned, own().item_more_type, by=own().Item.node, order=own().Item.position
        ),
    )
    assert message == (
        "sample.item: must be owned once, not by sample.item.node to "
        "sample.node in revisions 3 and 17"
    )


def test_r5_owned_by_two_owners() -> None:
    message = in_every_order(own().item_by_node, own().item_by_point)
    assert message == (
        "sample.item: must be owned once, not by sample.item.node to "
        "sample.node and sample.item.point to sample.point"
    )


def test_r5_the_same_owned_three_times() -> None:
    got = said(walked, (own().owned, own().owned, own().owned))
    assert got == (
        "DefinitionError: sample.item: must be owned once, not again by "
        "sample.item.node to sample.node"
    )


def test_r5_two_records_under_one_key() -> None:
    message = in_every_order(
        own().owned,
        gives(
            Owned,
            own().other_item_type,
            by=own().Other.node,
            order=own().Other.position,
        ),
    )
    assert message == (
        "sample.item: must be owned once, not by sample.item.node to "
        "sample.node in revisions 3 and 23"
    )


def test_r5_the_lowest_key_has_the_higher_revision() -> None:
    high = gives(
        Owned, own().item_more_type, by=own().Item.node, order=own().Item.position
    )
    message = in_every_order(high, high, own().point_by_item, own().point_by_item)
    assert message == (
        "sample.item: must be owned once, not again by sample.item.node to sample.node"
    )


def test_r5_the_lowest_of_two_is_told() -> None:
    points = gives(Owned, own().point_type, by=own().Point.item, order=own().Point.line)
    message = in_every_order(points, points, own().owned, own().owned)
    assert message == (
        "sample.item: must be owned once, not again by sample.item.node to sample.node"
    )


def test_r6_a_circle_of_two() -> None:
    message = in_every_order(own().item_by_node, own().node_by_item, own().tree)
    assert message == "sample.item, sample.node: must not own each other"


def test_r6_a_circle_of_three() -> None:
    message = in_every_order(
        own().item_by_node, own().node_by_point, own().point_by_item
    )
    assert message == (
        "sample.item, sample.node, sample.point: must not own each other"
    )


def test_r6_a_circle_is_named_in_the_order_of_its_keys() -> None:
    message = in_every_order(
        own().item_by_point, own().point_by_node, own().node_by_item
    )
    assert message == (
        "sample.item, sample.node, sample.point: must not own each other"
    )


@pytest.mark.parametrize(
    "declared",
    [
        lambda: gives(Owned, own().tag_type, by=own().Tag.item, order=own().Tag.spot),
        lambda: gives(
            Owned, own().anchor_type, by=own().Anchor.item, order=own().Anchor.at
        ),
        lambda: gives(
            Owned, own().anchor_type, by=own().Anchor.node, order=own().Anchor.by
        ),
    ],
    ids=["a higher key", "a lower key", "a lower key to the other"],
)
def test_r6_who_only_leads_into_a_circle_is_not_named(
    declared: Callable[[], Any],
) -> None:
    leading = gives(declared)
    message = in_every_order(leading, own().item_by_node, own().node_by_item)
    assert message == "sample.item, sample.node: must not own each other"


def test_r6_a_chain_that_leads_nowhere_comes_first() -> None:
    chain = gives(Owned, own().anchor_type, by=own().Anchor.node, order=own().Anchor.at)
    message = said(walked, (chain, own().point_by_tag, own().tag_by_point))
    assert message == (
        "DefinitionError: sample.point, sample.tag: must not own each other"
    )


def test_r6_a_higher_circle_is_reached_first() -> None:
    leading = gives(
        Owned, own().anchor_type, by=own().Anchor.point, order=own().Anchor.at
    )
    message = in_every_order(
        leading,
        own().point_by_tag,
        own().tag_by_point,
        own().item_by_node,
        own().node_by_item,
    )
    assert message == "sample.item, sample.node: must not own each other"


def test_r6_the_lowest_circle_has_the_higher_revisions() -> None:
    message = in_every_order(
        gives(
            Owned, own().item_more_type, by=own().Item.node, order=own().Item.position
        ),
        gives(Owned, own().node_more_type, by=own().Node.holder, order=own().Node.rank),
        own().point_by_tag,
        own().tag_by_point,
    )
    assert message == "sample.item, sample.node: must not own each other"


def test_r6_a_circle_of_four() -> None:
    message = in_every_order(
        own().item_by_node,
        own().node_by_point,
        own().point_by_tag,
        gives(Owned, own().tag_type, by=own().Tag.item, order=own().Tag.spot),
    )
    assert message == (
        "sample.item, sample.node, sample.point, sample.tag: must not own each other"
    )


def test_r6_of_two_circles_the_lowest_is_told() -> None:
    message = in_every_order(
        own().point_by_tag, own().tag_by_point, own().item_by_node, own().node_by_item
    )
    assert message == "sample.item, sample.node: must not own each other"


def back(name: str) -> Reverse:
    return Reverse(own().node_type, name, own().item_type, by=own().Item.node)


def spare(name: str) -> Reverse:
    return Reverse(own().node_type, name, own().item_type, by=own().Item.spare)


def test_r7_one_name_for_two_links() -> None:
    message = in_every_order(
        gives(back, "items"), gives(spare, anew("items")), own().owned
    )
    assert message == (
        "sample.node.items: must be there once, not for sample.item.node and "
        "sample.item.spare"
    )


def test_r7_one_name_for_links_of_two_doctypes() -> None:
    message = in_every_order(
        gives(back, "items"),
        gives(
            Reverse,
            own().node_type,
            anew("items"),
            own().point_type,
            by=own().Point.node,
        ),
    )
    assert message == (
        "sample.node.items: must be there once, not for sample.item.node and "
        "sample.point.node"
    )


def test_r7_the_same_way_back_twice() -> None:
    assert (
        together((own().items, own().items))
        == "sample.node.items: must be there once, not again for sample.item.node"
    )


def test_r7_one_name_at_two_revisions_of_the_target() -> None:
    later = gives(
        Reverse, own().node_more_type, "items", own().item_type, by=own().Item.spare
    )
    message = in_every_order(gives(back, "items"), later)
    assert message == (
        "sample.node.items: must be there once, not for sample.item.node and "
        "sample.item.spare"
    )


def test_r7_one_name_for_links_of_two_revisions_of_the_source() -> None:
    later = gives(
        Reverse, own().node_type, "items", own().item_more_type, by=own().Item.spare
    )
    message = in_every_order(gives(back, "items"), later)
    assert message == (
        "sample.node.items: must be there once, not for sample.item.node and "
        "sample.item.spare"
    )


def test_r7_one_name_at_two_records_under_one_key() -> None:
    message = in_every_order(
        gives(Reverse, own().item_type, "x", own().point_type, by=own().Point.item),
        gives(
            Reverse, own().other_item_type, "x", own().anchor_type, by=own().Anchor.item
        ),
    )
    assert message == (
        "sample.item.x: must be there once, not for sample.anchor.item and "
        "sample.point.item"
    )


def test_r7_one_name_three_times() -> None:
    three = (
        gives(back, "items"),
        gives(spare, "items"),
        gives(Reverse, own().node_type, "items", own().point_type, by=own().Point.node),
    )
    got = said(walked, three)
    assert got == (
        "DefinitionError: "
        "sample.node.items: must be there once, not for sample.item.node, "
        "sample.item.spare and sample.point.node"
    )


def test_r7_two_revisions_of_the_source_have_one_link() -> None:
    later = gives(
        Reverse, own().node_type, "b", own().item_more_type, by=own().Item.node
    )
    message = in_every_order(gives(back, "a"), later)
    assert message == (
        "sample.item.node: must have one way back, not sample.node.a and sample.node.b"
    )


def test_r7_two_records_under_one_key_have_one_link() -> None:
    message = in_every_order(
        gives(back, "a"),
        gives(
            Reverse, own().node_type, "b", own().other_item_type, by=own().Other.node
        ),
    )
    assert message == (
        "sample.item.node: must have one way back, not sample.node.a and sample.node.b"
    )


def test_r7_one_record_under_two_keys_has_two_links() -> None:
    ways = (
        gives(back, "a"),
        gives(Reverse, own().node_type, "b", own().thing_type, by=own().Item.node),
    )
    got = said(walked, ways)
    assert got == "made"


def test_r7_the_same_link_name_at_two_sources() -> None:
    ways = (
        gives(back, "a"),
        gives(Reverse, own().node_type, "b", own().point_type, by=own().Point.node),
    )
    got = said(walked, ways)
    assert got == "made"


def test_r7_one_link_three_times() -> None:
    three = (gives(back, "a"), gives(back, "b"), gives(back, "c"))
    got = said(walked, three)
    assert got == (
        "DefinitionError: "
        "sample.item.node: must have one way back, not sample.node.a, "
        "sample.node.b and sample.node.c"
    )


def test_r7_the_lowest_target_is_told_before_the_lowest_name() -> None:
    high = gives(
        Reverse, own().item_more_type, "z", own().point_type, by=own().Point.item
    )
    message = in_every_order(high, high, gives(back, "a"), gives(back, "a"))
    assert (
        message == "sample.item.z: must be there once, not again for sample.point.item"
    )


def test_r7_two_names_for_one_link() -> None:
    message = in_every_order(gives(back, "items"), gives(back, "rows"), own().owned)
    assert message == (
        "sample.item.node: must have one way back, not sample.node.items and "
        "sample.node.rows"
    )


def test_r7_the_lowest_name_is_told() -> None:
    message = in_every_order(
        gives(back, "rows"),
        gives(back, "rows"),
        gives(spare, "lines"),
        gives(spare, "lines"),
    )
    assert (
        message
        == "sample.node.lines: must be there once, not again for sample.item.spare"
    )


def test_r7_the_lowest_link_is_told() -> None:
    message = in_every_order(
        gives(back, "a"), gives(back, "b"), gives(spare, "c"), gives(spare, "d")
    )
    assert message == (
        "sample.item.node: must have one way back, not sample.node.a and sample.node.b"
    )
    points = (
        gives(Reverse, own().item_type, "e", own().point_type, by=own().Point.item),
        gives(Reverse, own().item_type, "f", own().point_type, by=own().Point.item),
    )
    message = in_every_order(*points, gives(spare, "c"), gives(spare, "d"))
    assert message == (
        "sample.item.spare: must have one way back, not sample.node.c and sample.node.d"
    )


@pytest.mark.parametrize(
    ("make", "message"),
    [
        (
            lambda: said(Owned, None, by=None, order=None),
            "doctype: must be a DocType",
        ),
        (
            lambda: said(Owned, own().item_type, by=None, order=None),
            "sample.item: by must be a required link of its own",
        ),
        (
            lambda: said(Owned, own().item_type, by=own().Item.first, order=None),
            "sample.item: must not own itself",
        ),
        (lambda: said(Tree, None, by=None), "doctype: must be a DocType"),
        (
            lambda: said(Reverse, None, "_", None, by=None),
            "doctype: must be a DocType",
        ),
        (
            lambda: said(Reverse, own().node_type, "_", None, by=None),
            "source: must be a DocType",
        ),
        (
            lambda: said(Reverse, own().node_type, "_a", own().item_type, by=None),
            "_a: must be ASCII letters, digits and _, starting with a letter",
        ),
        (
            lambda: said(Reverse, own().node_type, "rank", own().item_type, by=None),
            "sample.node.rank: must not be a field too",
        ),
    ],
    ids=[
        "doctype",
        "by before order",
        "itself before order",
        "a tree's doctype",
        "doctype before source",
        "source before name",
        "name before field and link",
        "field before link",
    ],
)
def test_r8_the_first_rule_of_one_declaration(
    make: Callable[[], object], message: str
) -> None:
    answer = make()
    assert answer == f"DefinitionError: {message}"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (
            (
                own().point_by_item,
                own().point_by_item,
                own().item_by_node,
                own().node_by_item,
            ),
            (
                "sample.point: must be owned once, not again by sample.point.item "
                "to sample.item"
            ),
        ),
        lambda: (
            (own().item_by_node, own().node_by_item, own().items, own().items),
            "sample.item, sample.node: must not own each other",
        ),
        lambda: (
            (gives(spare, "z"), gives(spare, "z"), gives(back, "a"), gives(back, "b")),
            "sample.node.z: must be there once, not again for sample.item.spare",
        ),
    ],
    ids=["once before circle", "circle before name", "name before link"],
)
def test_r8_the_first_rule_of_all_together(declared: Callable[[], Any]) -> None:
    structures, message = gives(declared)
    assert in_every_order(*structures) == message


NOT_STRUCTURES = "structures: must be a tuple of structures"


def test_r8_what_is_no_structure_is_told_before_an_owner() -> None:
    assert together((own().owned, own().owned, None)) == NOT_STRUCTURES


class Many(tuple[object, ...]):
    """A class built on ``tuple``."""

    __slots__ = ()


class Equal(type):
    """Calls its classes equal to every one."""

    @override
    def __eq__(cls, other: object) -> bool:
        return True

    @override
    def __hash__(cls) -> int:
        return hash(Owned)


class Twin(metaclass=Equal):
    """Says it is equal to ``Owned``."""


@pytest.mark.parametrize(
    "make",
    [
        lambda: [own().owned],
        lambda: own().owned,
        lambda: own().item_type,
        lambda: None,
        lambda: Many((own().owned,)),
        lambda: (own().item_type,),
        lambda: (own().owned, None),
        lambda: (
            own().BuiltOwned(
                own().item_type, by=own().Item.node, order=own().Item.position
            ),
        ),
        lambda: (own().BuiltTree(own().node_type, by=own().Node.parent),),
        lambda: (
            own().BuiltReverse(
                own().node_type, "items", own().item_type, by=own().Item.node
            ),
        ),
        lambda: namesake(tuple),
        lambda: (namesake(Owned),),
        lambda: (namesake(Tree),),
        lambda: (namesake(Reverse),),
        lambda: (Twin(),),
        lambda: (own().tree, own().items, own().owned, Twin()),
    ],
    ids=[
        "a list",
        "one structure",
        "a DocType",
        "none",
        "a class built on tuple",
        "a tuple with a DocType",
        "a tuple with nothing",
        "built on Owned",
        "built on Tree",
        "built on Reverse",
        "a namesake of tuple",
        "a namesake of Owned",
        "a namesake of Tree",
        "a namesake of Reverse",
        "equal by its metaclass",
        "after right ones",
    ],
)
def test_r9_what_is_no_tuple_of_structures(make: Callable[[], object]) -> None:
    got = gives(make)
    assert together(got) == NOT_STRUCTURES


class Gone:
    """Something that can be gone."""


class StandIn:
    """Says that it is what it isn't."""

    def __init__(self, claimed: object) -> None:
        self.claimed = claimed

    @property
    @override
    def __class__(self) -> type:
        return type(self.claimed)


def odd(kind: str, claimed: object) -> tuple[object, str]:
    """Give something odd and how a wrong name of it is shown."""
    if kind == "gone":
        return weakref.proxy(Gone()), "ProxyType"
    if kind == "stand-in":
        return StandIn(claimed), "StandIn"
    return 10**5000, "int"


ODD = ["gone", "stand-in", "long"]


@pytest.mark.parametrize("kind", ODD)
def test_r10_something_odd_as_a_doctype(kind: str) -> None:
    value, _ = odd(kind, own().item_type)
    message = "doctype: must be a DocType"
    got = refuses(
        DefinitionError,
        Owned,
        value,
        by=own().Item.node,
        order=own().Item.position,
    )
    assert str(got) == message
    got = refuses(DefinitionError, Tree, value, by=own().Item.parent)
    assert str(got) == message
    got = refuses(
        DefinitionError,
        Reverse,
        value,
        "rows",
        own().item_type,
        by=own().Item.node,
    )
    assert str(got) == message


@pytest.mark.parametrize("kind", ODD)
def test_r10_something_odd_as_a_source(kind: str) -> None:
    value, _ = odd(kind, own().item_type)
    message = str(
        refuses(
            DefinitionError, Reverse, own().node_type, "rows", value, by=own().Item.node
        )
    )
    assert message == "source: must be a DocType"


@pytest.mark.parametrize("kind", ODD)
def test_r10_something_odd_as_a_link_or_order(kind: str) -> None:
    value, _ = odd(kind, own().Item.node)
    got = refuses(
        DefinitionError, Owned, own().item_type, by=value, order=own().Item.position
    )
    assert str(got) == ("sample.item: by must be a required link of its own")
    got = refuses(
        DefinitionError, Owned, own().item_type, by=own().Item.node, order=value
    )
    assert str(got) == ("sample.item: order must be a required whole number of its own")
    got = refuses(DefinitionError, Tree, own().item_type, by=value)
    assert str(got) == ("sample.item: by must be an optional link of its own to itself")
    got = refuses(
        DefinitionError, Reverse, own().node_type, "rows", own().item_type, by=value
    )
    assert str(got) == (
        "sample.node.rows: by must be a link of its own from sample.item to sample.node"
    )


@pytest.mark.parametrize("kind", ODD)
def test_r10_something_odd_as_a_name(kind: str) -> None:
    value, shown = odd(kind, "rows")
    message = str(
        refuses(
            DefinitionError,
            Reverse,
            own().node_type,
            value,
            own().item_type,
            by=own().Item.node,
        )
    )
    assert message == (
        f"{shown}: must be ASCII letters, digits and _, starting with a letter"
    )


@pytest.mark.parametrize("kind", ODD)
def test_r10_something_odd_as_structures(kind: str) -> None:
    value, _ = odd(kind, ())
    assert together(value) == NOT_STRUCTURES
    one, _ = odd(kind, own().owned)
    assert together((own().tree, one)) == NOT_STRUCTURES


@pytest.mark.parametrize(
    ("make", "message"),
    [
        (
            lambda: said(replace, own().owned, doctype=own().item_more_type),
            "sample.item: by must be a required link of its own",
        ),
        (
            lambda: said(replace, own().tree, doctype=own().node_more_type),
            "sample.node: by must be an optional link of its own to itself",
        ),
        (
            lambda: said(replace, own().items, doctype=own().node_more_type),
            (
                "sample.node.items: by must be a link of its own from "
                "sample.item to sample.node"
            ),
        ),
        (
            lambda: said(replace, own().items, source=own().item_more_type),
            (
                "sample.node.items: by must be a link of its own from "
                "sample.item to sample.node"
            ),
        ),
    ],
    ids=["owned", "tree", "back", "back, another source"],
)
def test_r11_replace_with_a_doctype_alone(
    make: Callable[[], object], message: str
) -> None:
    answer = make()
    assert answer == f"DefinitionError: {message}"


def test_r11_the_owner_cant_be_given() -> None:
    expected = ValueError if sys.version_info < (3, 13) else TypeError
    answer = said(replace, own().owned, owner="sample.tag")
    assert answer.startswith(f"{expected.__name__}: "), answer


def test_r11_replace_with_fresh_declarations_makes_a_new_one() -> None:
    got = gives(
        eq,
        gives(replace, own().owned, by=own().Item.spare, order=own().Item.weight),
        gives(Owned, own().item_type, by=own().Item.spare, order=own().Item.weight),
    )
    assert got
    got = gives(
        eq,
        gives(replace, own().tree, by=own().Node.mirror),
        gives(Tree, own().node_type, by=own().Node.mirror),
    )
    assert got
    got = gives(
        eq,
        gives(replace, own().items, by=own().Item.spare),
        gives(Reverse, own().node_type, "items", own().item_type, by=own().Item.spare),
    )
    assert got


# The table: each rule of the paper, asked which key, name, class, side and how many.


def owned(key: str, owner: str) -> Owned:
    """Give an ``Owned`` of any two keys."""

    class Row(Record):
        up: Declared[Ref[Record]] = field(Link(owner, Ref[Record]))
        at: Declared[int] = field(IntegerField())

    return Owned(define(anew(key), 1, Row).doctype, by=Row.up, order=Row.at)


def way(at: str, name: str, source: str, link: str = "up") -> Reverse:
    """Give a way back of any keys and names, by the link ``up`` or ``Up``."""

    class Row(Record):
        up: Declared[Ref[Record]] = field(Link(at, Ref[Record]))
        Up: Declared[Ref[Record]] = field(Link(at, Ref[Record]))

    return Reverse(
        define(anew(at), 1, own().First).doctype,
        anew(name),
        define(anew(source), 1, Row).doctype,
        by=Row.up if link == "up" else Row.Up,
    )


@pytest.mark.parametrize(
    "make",
    [
        lambda: said(Owned, own().item_type, own().Item.node, own().Item.position),
        lambda: said(
            Owned, own().item_type, own().Item.node, order=own().Item.position
        ),
        lambda: said(
            Owned, own().item_type, None, by=own().Item.node, order=own().Item.position
        ),
        lambda: said(
            Owned,
            own().item_type,
            by=own().Item.node,
            order=own().Item.position,
            owner="sample.node",
        ),
        lambda: said(Tree, own().node_type, own().Node.parent),
        lambda: said(Tree, own().node_type, None, by=own().Node.parent),
        lambda: said(
            Reverse, own().node_type, "items", own().item_type, own().Item.node
        ),
        lambda: said(
            Reverse, own().node_type, "items", own().item_type, None, by=own().Item.node
        ),
    ],
    ids=[
        "owned: by and order by position",
        "owned: by by position",
        "owned: one more by position",
        "owned: the owner is not given",
        "tree: by by position",
        "tree: one more by position",
        "back: by by position",
        "back: one more by position",
    ],
)
def test_signature_links_and_order_by_name_only(make: Callable[[], object]) -> None:
    answer = make()
    assert answer.startswith("TypeError: "), answer


def test_signature_the_rest_may_be_given_by_name() -> None:
    got = gives(
        eq,
        gives(
            Owned,
            doctype=own().item_type,
            by=own().Item.node,
            order=own().Item.position,
        ),
        own().owned,
    )
    assert got
    got = gives(
        eq, gives(Tree, doctype=own().node_type, by=own().Node.parent), own().tree
    )
    assert got
    got = gives(
        eq,
        gives(
            Reverse,
            doctype=own().node_type,
            name="items",
            source=own().item_type,
            by=own().Item.node,
        ),
        own().items,
    )
    assert got


@pytest.mark.parametrize(
    "wrong",
    [
        lambda record, _key: record,
        lambda record, key: gives(define, key, 1, record),
        lambda _record, key: key,
        lambda record, _key: gives(schema_of, record),
    ],
    ids=["the record class", "a Defined", "its key", "its schema"],
)
def test_rule1_only_a_doctype_is_one(
    wrong: Callable[[type[Record], str], object],
) -> None:
    item = gives(wrong, own().Item, "sample.item")
    node = gives(wrong, own().Node, "sample.node")
    message = "doctype: must be a DocType"
    got = refuses(
        DefinitionError,
        Owned,
        item,
        by=own().Item.node,
        order=own().Item.position,
    )
    assert str(got) == message
    got = refuses(DefinitionError, Tree, node, by=own().Node.parent)
    assert str(got) == message
    got = refuses(
        DefinitionError,
        Reverse,
        node,
        "items",
        own().item_type,
        by=own().Item.node,
    )
    assert str(got) == message
    got = refuses(
        DefinitionError, Reverse, own().node_type, "items", item, by=own().Item.node
    )
    assert str(got) == ("source: must be a DocType")


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().mixed_type, own().Mixed.tagged, "sample.node"),
        lambda: (own().mixed_type, own().Mixed.abroad, "other.mixed"),
        lambda: (own().mixed_type, own().Mixed.capital, "sample.Mixed"),
    ],
    ids=[
        "the class in Ref doesn't count",
        "another namespace is another DocType",
        "another case is another DocType",
    ],
)
def test_owned_the_owner_is_the_key_of_the_link(declared: Callable[[], Any]) -> None:
    doctype, by, owner = gives(declared)

    made = gives(Owned, doctype, by=by, order=own().Mixed.rank)
    named = read(made, "owner")
    assert named == owner


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().other_mixed_type, own().Mixed.abroad, "other.mixed"),
        lambda: (own().node_as_mixed_type, own().Mixed.tagged, "sample.node"),
    ],
    ids=["in another namespace", "whatever class is in Ref"],
)
def test_owned_not_by_itself(declared: Callable[[], Any]) -> None:
    doctype, by, key = gives(declared)
    message = str(
        refuses(DefinitionError, Owned, doctype, by=by, order=own().Mixed.rank)
    )
    assert message == f"{key}: must not own itself"


def test_order_a_number_with_limits_is_a_whole_number() -> None:
    made = said(Owned, own().item_type, by=own().Item.node, order=own().Item.bounded)
    assert made == "made"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().mixed_type, own().Mixed.self_tag),
        lambda: (own().mixed_type, own().Mixed.self_any),
        lambda: (own().other_mixed_type, own().Mixed.abroad_up),
        lambda: (own().node_type, own().Node.rooted),
    ],
    ids=[
        "Ref of another class",
        "Ref of any record",
        "its own namespace",
        "a reference as default",
    ],
)
def test_tree_what_is_a_parent_link(declared: Callable[[], Any]) -> None:
    doctype, by = gives(declared)
    got = said(Tree, doctype, by=by)
    assert got == "made"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().mixed_type, own().Mixed.abroad_up, "sample.mixed"),
        lambda: (own().mixed_type, own().Mixed.capital_up, "sample.mixed"),
        lambda: (own().other_mixed_type, own().Mixed.self_any, "other.mixed"),
    ],
    ids=["another namespace", "another case", "the namespace the other way"],
)
def test_tree_to_another_key(declared: Callable[[], Any]) -> None:
    doctype, by, key = gives(declared)
    got = refuses(DefinitionError, Tree, doctype, by=by)
    assert str(got) == (f"{key}: by must be an optional link of its own to itself")


@pytest.mark.parametrize(
    "name",
    ["A", "a_1", "Items", "Rank", "Parent", "position", "spare", "tag", "ran", "ranks"],
    ids=[
        "a capital",
        "a digit after the first",
        "a capital first",
        "a field in another case",
        "another field in another case",
        "a field of the source only",
        "another field of the source",
        "a field of a third record",
        "the beginning of a field's name",
        "a name that a field's name begins",
    ],
)
def test_back_a_name_that_is_free(name: str) -> None:
    got = said(Reverse, own().node_type, name, own().item_type, by=own().Item.node)
    assert got == "made"


class Text(str):
    """A class built on ``str``."""

    __slots__ = ()


@pytest.mark.parametrize(
    "name",
    ["\u00edtems", "it\u00e9ms", "1a", "a b", "a-b", Text("items")],
    ids=[
        "not ASCII first",
        "not ASCII inside",
        "a digit first",
        "a space",
        "a hyphen",
        "a class built on str",
    ],
)
def test_back_what_is_no_name(name: str) -> None:
    got = refuses(
        DefinitionError,
        Reverse,
        own().node_type,
        name,
        own().item_type,
        by=own().Item.node,
    )
    assert str(got) == (
        f"{name}: must be ASCII letters, digits and _, starting with a letter"
    )


def test_back_a_field_of_an_extended_doctype_is_still_one() -> None:
    message = str(
        refuses(
            DefinitionError,
            Reverse,
            own().node_more_type,
            "rank",
            own().item_type,
            by=own().Item.node,
        )
    )
    assert message == "sample.node.rank: must not be a field too"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().node_type, own().mixed_type, own().Mixed.tagged),
        lambda: (own().node_type, own().item_type, own().Item.wide),
        lambda: (own().other_mixed_type, own().mixed_type, own().Mixed.abroad),
        lambda: (own().other_mixed_type, own().mixed_type, own().Mixed.abroad_up),
        lambda: (own().capital_type, own().mixed_type, own().Mixed.capital),
        lambda: (own().other_item_type, own().point_type, own().Point.item),
        lambda: (own().mixed_type, own().mixed_type, own().Mixed.self_any),
        lambda: (own().node_type, own().node_type, own().Node.parent),
        lambda: (own().node_type, own().node_type, own().Node.rooted),
    ],
    ids=[
        "Ref of another class",
        "Ref of any record",
        "another namespace",
        "optional",
        "another case",
        "another record under the target's key",
        "from itself",
        "optional, with a default",
        "optional, with a reference as default",
    ],
)
def test_back_a_link_that_comes_here(declared: Callable[[], Any]) -> None:
    doctype, source, by = gives(declared)
    got = said(Reverse, doctype, "x", source, by=by)
    assert got == "made"


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().mixed_type, own().mixed_type, own().Mixed.abroad),
        lambda: (own().mixed_type, own().mixed_type, own().Mixed.capital),
        lambda: (own().node_type, own().mixed_type, own().Mixed.self_any),
        lambda: (own().node_type, own().item_type, own().Item.parent),
        lambda: (own().node_type, own().item_type, own().Other.node),
    ],
    ids=[
        "to another namespace",
        "to another case",
        "optional, to another",
        "optional, to the source itself",
        "of another record with the name",
    ],
)
def test_back_a_link_that_doesnt_come_here(declared: Callable[[], Any]) -> None:
    doctype, source, by = gives(declared)
    here, there = read(doctype, "key"), read(source, "key")
    got = refuses(DefinitionError, Reverse, doctype, "x", source, by=by)
    assert str(got) == (
        f"{here}.x: by must be a link of its own from {there} to {here}"
    )


@pytest.mark.parametrize(
    "make",
    [list, set, dict, str, lambda: iter(()), lambda: {own().owned}],
    ids=[
        "an empty list",
        "an empty set",
        "an empty dict",
        "an empty text",
        "an empty iterator",
        "a set of one",
    ],
)
def test_all_only_a_tuple(make: Callable[[], object]) -> None:
    got = gives(make)
    assert together(got) == NOT_STRUCTURES


@pytest.mark.parametrize(
    "declared",
    [
        lambda: (own().owned,),
        lambda: (own().tree,),
        lambda: (own().items,),
        lambda: (own().tree, own().tree, own().tree),
    ],
    ids=["one owned", "one tree", "one way back", "a tree three times"],
)
def test_all_one_or_a_tree_again(declared: Callable[[], Any]) -> None:
    structures = gives(declared)
    got = said(walked, structures)
    assert got == "made"


def told(structures: list[Structure], message: str) -> None:
    """Expect this message, or none, in this order and the other."""
    expected = f"DefinitionError: {message}" if message else "made"
    for order in (structures, list(reversed(structures))):
        answer = said(walked, tuple(order))
        assert answer == expected


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([("sample.item", "x.y"), ("other.item", "x.y")], ""),
        ([("sample.item", "x.y"), ("sample.Item", "x.y")], ""),
        (
            [("sample.ant", "x.y")] * 2 + [("other.zed", "x.y")] * 2,
            "other.zed: must be owned once, not again by other.zed.up to x.y",
        ),
    ],
    ids=[
        "once: each namespace has its own",
        "once: each case has its own",
        "once: the lowest key, namespace first",
    ],
)
def test_all_owned_once_by_the_whole_key(
    rows: list[tuple[str, str]], message: str
) -> None:
    told([gives(owned, *row) for row in rows], message)


ITEM_NODE = [("sample.item", "sample.node"), ("sample.node", "sample.item")]


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([ITEM_NODE[0], ("other.node", "sample.item")], ""),
        ([ITEM_NODE[0], ("sample.Node", "sample.item")], ""),
        (
            [("sample.ant", "other.zed"), ("other.zed", "sample.ant")],
            "other.zed, sample.ant: must not own each other",
        ),
        (
            [
                *ITEM_NODE,
                ("other.ying", "other.yang"),
                ("other.yang", "other.ying"),
            ],
            "other.yang, other.ying: must not own each other",
        ),
        (
            [
                ("sample.item", "sample.node"),
                ("sample.node", "sample.point"),
                ("sample.point", "sample.item"),
                ("sample.ying", "sample.yang"),
                ("sample.yang", "sample.ying"),
            ],
            "sample.item, sample.node, sample.point: must not own each other",
        ),
    ],
    ids=[
        "circle: another namespace doesn't close it",
        "circle: another case doesn't close it",
        "circle: across namespaces, named by whole key",
        "circle: the lowest by whole key",
        "circle: the lowest, though longer",
    ],
)
def test_all_owners_go_round_by_the_whole_key(
    rows: list[tuple[str, str]], message: str
) -> None:
    told([gives(owned, *row) for row in rows], message)


@pytest.mark.parametrize(
    ("ways", "message"),
    [
        ([("sample.node", "items"), ("other.node", "items")], ""),
        ([("sample.node", "items"), ("sample.Node", "items")], ""),
        ([("sample.node", "items"), ("sample.node", "Items")], ""),
        (
            [("sample.ant", "nn")] * 2 + [("other.zed", "nn")] * 2,
            (
                "other.zed.from.nn: must be there once, not for from.s2.up and "
                "from.s3.up"
            ),
        ),
    ],
    ids=[
        "name: each namespace has its own",
        "name: each case of a key has its own",
        "name: another case is another name",
        "name: the lowest key, namespace first",
    ],
)
def test_all_a_name_back_once(ways: list[tuple[str, str]], message: str) -> None:
    # Each from a source of its own, so that only the name can be there twice.
    made = [gives(way, at, name, f"from.s{i}") for i, (at, name) in enumerate(ways)]
    told(list(made), message)


@pytest.mark.parametrize(
    ("links", "message"),
    [
        ([("sample.item", "up"), ("other.item", "up")], ""),
        ([("sample.item", "up"), ("sample.Item", "up")], ""),
        ([("sample.item", "up"), ("sample.item", "Up")], ""),
        (
            [("sample.ant", "up")] * 2 + [("other.zed", "up")] * 2,
            (
                "other.zed.up: must have one way back, not to.there.other.n2 and "
                "to.there.other.n3"
            ),
        ),
    ],
    ids=[
        "link: each namespace has its own",
        "link: each case of a key has its own",
        "link: another case is another link",
        "link: the lowest key, namespace first",
    ],
)
def test_all_a_link_one_way_back(links: list[tuple[str, str]], message: str) -> None:
    # Each under a name of its own, so that only the link can be there twice.
    made = [
        gives(way, "to.there", f"n{i}", source, link)
        for i, (source, link) in enumerate(links)
    ]
    told(list(made), message)


def test_all_a_way_back_owns_nothing() -> None:
    holders = gives(
        Reverse, own().item_type, "holders", own().node_type, by=own().Node.holder
    )
    told([own().owned, holders], "")


def test_all_a_link_is_one_whatever_it_points_to() -> None:
    other = gives(
        Reverse, own().point_type, "b", own().elsewhere_type, by=own().Elsewhere.node
    )
    told(
        [gives(back, "a"), other],
        (
            "sample.item.node: must have one way back, not sample.node.a and "
            "sample.point.b"
        ),
    )


@pytest.mark.parametrize(
    ("make", "message"),
    [
        (
            lambda: said(replace, own().items, name="rows"),
            (
                "sample.node.rows: by must be a link of its own from "
                "sample.item to sample.node"
            ),
        ),
        (
            lambda: said(replace, own().owned, by=own().Item.spare),
            "sample.item: order must be a required whole number of its own",
        ),
        (
            lambda: said(replace, own().tree),
            "sample.node: by must be an optional link of its own to itself",
        ),
    ],
    ids=["the name alone", "by without order", "nothing"],
)
def test_replace_needs_the_declarations_again(
    make: Callable[[], object], message: str
) -> None:
    answer = make()
    assert answer == f"DefinitionError: {message}"


def test_equal_not_with_another_source_or_another_key() -> None:
    got = gives(
        ne,
        gives(
            Reverse, own().node_type, "items", own().item_more_type, by=own().Item.node
        ),
        own().items,
    )
    assert got
    got = gives(
        ne,
        gives(Owned, own().thing_type, by=own().Item.node, order=own().Item.position),
        own().owned,
    )
    assert got


def twice(*keys: str) -> list[tuple[str, str]]:
    return [(key, "x.y") for key in keys for _ in range(2)]


def both_ways(*pairs: tuple[str, str]) -> list[tuple[str, str]]:
    return [row for one, two in pairs for row in ((one, two), (two, one))]


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        (twice("s.a", "s.Z"), "s.Z: must be owned once, not again by s.Z.up to x.y"),
        (
            both_ways(("s.a", "s.x"), ("s.Z", "s.y")),
            "s.Z, s.y: must not own each other",
        ),
        (both_ways(("s.a", "s.Z")), "s.Z, s.a: must not own each other"),
    ],
    ids=["owned once", "the circle that is told", "the keys inside a circle"],
)
def test_all_lowest_is_pythons_order_of_owners(
    rows: list[tuple[str, str]], message: str
) -> None:
    told([gives(owned, *row) for row in rows], message)


@pytest.mark.parametrize(
    ("ways", "message"),
    [
        (
            [("s.a", "nn"), ("s.Z", "nn")],
            "s.Z.from.nn: must be there once, not for from.s1.up and from.s3.up",
        ),
        (
            [("s.t", "aa"), ("s.t", "Zz")],
            "s.t.from.Zz: must be there once, not for from.s1.up and from.s3.up",
        ),
    ],
    ids=["by the key", "by the name"],
)
def test_all_lowest_is_pythons_order_of_names(
    ways: list[tuple[str, str]], message: str
) -> None:
    made = [gives(way, at, name, f"from.s{i}") for i, (at, name) in enumerate(ways * 2)]
    told(made, message)


@pytest.mark.parametrize(
    ("links", "message"),
    [
        (
            [("s.a", "up"), ("s.Z", "up")],
            "s.Z.up: must have one way back, not to.there.s.n1 and to.there.s.n3",
        ),
        (
            [("s.t", "up"), ("s.t", "Up")],
            "s.t.Up: must have one way back, not to.there.s.n1 and to.there.s.n3",
        ),
    ],
    ids=["by the source's key", "by the link's name"],
)
def test_all_lowest_is_pythons_order_of_links(
    links: list[tuple[str, str]], message: str
) -> None:
    made = [
        gives(way, "to.there", f"n{i}", source, link)
        for i, (source, link) in enumerate(links * 2)
    ]
    told(made, message)


@pytest.mark.parametrize(
    "rows",
    [
        [("s.a", "s.aa")],
        [("s.aa", "s.a")],
        [("s.a", "s.ab")],
        [("s.ab", "s.a")],
        [("s.a", "s.A")],
    ],
    ids=[
        "the owner begins with the key",
        "the key begins with the owner",
        "an owner that begins with an owned key",
        "an owned key that begins with the owner",
        "an owner that is an owned key in another case",
    ],
)
def test_all_keys_that_begin_alike_are_others(rows: list[tuple[str, str]]) -> None:
    told([gives(owned, *row) for row in rows], "")


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        (
            [("s.a", "s.aa"), ("s.aa", "s.b"), ("s.b", "s.aa")],
            "s.aa, s.b: must not own each other",
        ),
        (
            [("s.a", "s.ab"), ("s.ab", "s.a"), ("s.a0", "s.z"), ("s.z", "s.a0")],
            "s.a, s.ab: must not own each other",
        ),
        (
            [
                *[("s.a", "s.ba"), ("s.ba", "s.b"), ("s.b", "s.a")],
                *[("s.a0", "s.z"), ("s.z", "s.a0")],
            ],
            "s.a, s.b, s.ba: must not own each other",
        ),
        (
            [("s.a", "s.A"), ("s.A", "s.a")],
            "s.A, s.a: must not own each other",
        ),
    ],
    ids=[
        "a lead that begins the circle's first",
        "a circle whose key begins with its lowest",
        "a circle with a key that begins a later one",
        "a circle of two cases of one name",
    ],
)
def test_all_a_walk_ends_at_the_very_key_it_met(
    rows: list[tuple[str, str]], message: str
) -> None:
    told([gives(owned, *row) for row in rows], message)


@pytest.mark.parametrize(
    ("key", "target"),
    [("s.a", "s.aa"), ("s.aa", "s.a")],
    ids=["the target begins with the key", "the key begins with the target"],
)
def test_tree_and_back_a_key_that_begins_alike_is_another(
    key: str, target: str
) -> None:
    def declare() -> SimpleNamespace:
        class Row(Record):
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link(target, Ref[Record]))
            )

        return SimpleNamespace(doctype=define(anew(key), 1, Row).doctype, up=Row.up)

    one = gives(declare)
    tree = said(Tree, one.doctype, by=one.up)
    assert tree == (
        f"DefinitionError: {key}: by must be an optional link of its own to itself"
    )
    back = said(Reverse, one.doctype, "x", one.doctype, by=one.up)
    assert (
        back
        == f"DefinitionError: {key}.x: by must be a link of its own from {key} to {key}"
    )


class Agrees:
    """Says that it is equal to everything."""

    @override
    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = object.__hash__


def test_r10_what_says_it_equals_every_declaration_is_none() -> None:
    def declare() -> SimpleNamespace:
        class Under(Record):
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.under", Ref[Record]))
            )

        class Linked(Record):
            up: Declared[Ref[Record]] = field(Link("sample.under", Ref[Record]))
            at: Declared[int] = field(IntegerField())

        class Numbered(Record):
            at: Declared[int] = field(IntegerField())
            up: Declared[Ref[Record]] = field(Link("sample.under", Ref[Record]))

        return SimpleNamespace(
            under=define("sample.under", 1, Under).doctype,
            linked=define("sample.linked", 1, Linked).doctype,
            numbered=define("sample.numbered", 1, Numbered).doctype,
            at=Linked.at,
            up=Numbered.up,
        )

    one = gives(declare)
    agrees: Any = Agrees()
    by = said(Owned, one.linked, by=agrees, order=one.at)
    assert by == "DefinitionError: sample.linked: by must be a required link of its own"
    order = said(Owned, one.numbered, by=one.up, order=agrees)
    assert order == (
        "DefinitionError: sample.numbered: "
        "order must be a required whole number of its own"
    )
    tree = said(Tree, one.under, by=agrees)
    assert tree == (
        "DefinitionError: sample.under: "
        "by must be an optional link of its own to itself"
    )
    back = said(Reverse, one.under, "x", one.linked, by=agrees)
    assert back == (
        "DefinitionError: sample.under.x: "
        "by must be a link of its own from sample.linked to sample.under"
    )


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([("s.a", "s.b"), ("s.b", "s.a")], "s.a, s.b: must not own each other"),
        (
            [("s.a", "s.b"), ("s.b", "s.c"), ("s.c", "s.a")],
            "s.a, s.b, s.c: must not own each other",
        ),
        (
            [("s.a", "s.b"), ("s.b", "s.c"), ("s.c", "s.b")],
            "s.b, s.c: must not own each other",
        ),
    ],
    ids=["of two", "of three", "reached from outside"],
)
def test_r6_the_walk_of_a_circle_ends(
    rows: list[tuple[str, str]], message: str
) -> None:
    parts = tuple(gives(owned, *row) for row in rows)
    answer = said(walked, parts)
    assert answer == f"DefinitionError: {message}"


def test_r6_a_circle_of_one_is_refused_before_any_walk() -> None:
    answer = said(owned, "s.a", "s.a")
    assert answer == "DefinitionError: s.a: must not own itself"
