"""The graph of a registry: every link with its other end, or why there is none.

The names are those of ``docs/K08b-graph.md``: G must succeed, R must refuse, and
``qa`` is a case of ``docs/kernel-plan/evidence/K08b-qa.md``.
"""

import inspect
import sys
import weakref
from collections.abc import Callable, Iterable
from dataclasses import dataclass, fields, replace
from functools import cache
from itertools import combinations, permutations, product
from typing import ClassVar, final, override
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, gives, namesake, read, said
from graph_other import Node as OtherNode
from graph_other import Tag as OtherTag

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    Field,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.graph import (
    Bond,
    Connection,
    Graph,
    Inactive,
    check_waits,
    link_at,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree
from dotmac_core.text_field import TextField


def making[**P, T](call: Callable[P, T]) -> Callable[P, T]:
    """Make with ``gives``: a constructor that raises is a failed claim (D-090)."""

    def made(*args: P.args, **kwargs: P.kwargs) -> T:
        __tracebackhide__ = True
        return gives(call, *args, **kwargs)

    return made


new_define = making(define)
new_owner = making(Owner)
new_registry = making(Registry)
new_owned = making(Owned)
new_tree = making(Tree)
new_way = making(Reverse)


@cache
def Node() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Node(Record):
            __qualname__ = "Node"
            name: Declared[str] = field(TextField(max_length=9), default="secret")
            parent: Declared[Ref["Node"] | None] = field(
                Nullable(Link("sample.node", Ref["Node"])), default=None
            )
            first: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.item", Ref[Record])), default=None
            )

        return Node

    return gives(build)


@cache
def Item() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Item(Record):
            __qualname__ = "Item"
            node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
            position: Declared[int] = field(IntegerField())
            other: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )

        return Item

    return gives(build)


@cache
def Tag() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Tag(Record):
            __qualname__ = "Tag"
            node: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )
            item: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.item", Ref[Record]))
            )

        return Tag

    return gives(build)


@cache
def Plain() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Plain(Record):
            __qualname__ = "Plain"
            at: Declared[int] = field(IntegerField())

        return Plain

    return gives(build)


@cache
def Extra() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Extra(Record):
            __qualname__ = "Extra"
            up: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )
            notes: Declared[int] = field(IntegerField(), default=1)

        return Extra

    return gives(build)


@cache
def Named() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Named(Record):
            __qualname__ = "Named"
            notes: Declared[int] = field(IntegerField(), default=1)

        return Named

    return gives(build)


@cache
def Point() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Point(Record):
            __qualname__ = "Point"
            at: Declared[int] = field(IntegerField())

        return Point

    return gives(build)


@cache
def Other() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Other(Record):
            __qualname__ = "Other"
            at: Declared[int] = field(IntegerField())

        return Other

    return gives(build)


@cache
def Mark() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Mark(Record):
            """Two optional links to two modules, of which one may be chosen."""

            __qualname__ = "Mark"

            near: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])), default=None
            )
            far: Declared[Ref[Point()] | None] = field(
                Nullable(Link("survey.point", Ref[Point()]))
            )

        return Mark

    return gives(build)


@cache
def QuotedMark() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class QuotedMark(Record):
            """The same two links as ``Mark``, between quotes."""

            __qualname__ = "QuotedMark"

            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )
            far: Declared[Ref["Point"] | None] = field(
                Nullable(Link("survey.point", Ref["Point"]))
            )

        return QuotedMark

    return gives(build)


@cache
def Foreign() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Foreign(Record):
            """A record of ``measure`` that points into ``sample``."""

            __qualname__ = "Foreign"

            near: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )

        return Foreign

    return gives(build)


@cache
def Quoted() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Quoted(Record):
            """Its own name between quotes, for a key of another module."""

            __qualname__ = "Quoted"

            near: Declared[Ref["Quoted"] | None] = field(
                Nullable(Link("measure.point", Ref["Quoted"])), default=None
            )

        return Quoted

    return gives(build)


@cache
def the_node() -> AnyDocType:
    return new_define("sample.node", 1, Node()).doctype


@cache
def the_item() -> AnyDocType:
    return new_define("sample.item", 1, Item()).doctype


@cache
def the_tag() -> AnyDocType:
    return new_define("sample.tag", 1, Tag()).doctype


@cache
def the_mark() -> AnyDocType:
    return new_define("sample.mark", 1, Mark()).doctype


@cache
def more_schema() -> Schema:
    def build() -> Schema:
        return schema_of(Node()).extended("alpha", schema_of(Extra()))

    return gives(build)


@cache
def node_more() -> AnyDocType:
    return new_define("sample.node", 1, Node(), schema=more_schema()).doctype


@cache
def measure_point() -> AnyDocType:
    return new_define("measure.point", 1, Point()).doctype


@cache
def survey_point() -> AnyDocType:
    return new_define("survey.point", 1, Point()).doctype


@cache
def foreign_mark() -> AnyDocType:
    return new_define("measure.mark", 1, Foreign()).doctype


@cache
def owned_item() -> Structure:
    return new_owned(the_item(), by=Item().node, order=Item().position)


@cache
def node_tree() -> Structure:
    return new_tree(the_node(), by=Node().parent)


@cache
def more_tree() -> Structure:
    return new_tree(node_more(), by=Node().parent)


@cache
def items_back() -> Structure:
    return new_way(the_node(), "items", the_item(), by=Item().node)


@cache
def tags_back() -> Structure:
    return new_way(the_node(), "tags", the_tag(), by=Tag().node)


def owned_by(*doctypes: AnyDocType, bare: Iterable[str] = ()) -> tuple[Owner, ...]:
    """Give the owners of these DocTypes, each by its key."""
    names = {gives(lambda: one.key).partition(".")[0] for one in doctypes} | set(bare)  # noqa: B023  # called at once, in the loop
    return tuple(
        new_owner(
            name,
            tuple(
                one
                for one in doctypes
                if gives(lambda: one.key).partition(".")[0] == name  # noqa: B023  # called at once, in the loop
            ),
        )
        for name in sorted(names)
    )


def registry(*doctypes: AnyDocType, bare: Iterable[str] = ()) -> Registry:
    """Give the registry of these DocTypes."""
    return new_registry(owned_by(*doctypes, bare=bare))


def unasked[**P, T](call: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> T:
    """Call, and hold that no kind of the core is asked anything meanwhile."""
    with pytest.MonkeyPatch.context() as patch:
        asked = count_the_kinds(patch)
        answer = call(*args, **kwargs)
    assert asked == []
    return answer


def graph(
    doctypes: tuple[AnyDocType, ...],
    structures: tuple[Structure, ...] = (),
    absent: tuple[str, ...] = (),
) -> Graph:
    """Make a graph that has to be made."""
    here = registry(*doctypes)
    made = unasked(gives, Graph, here, structures, frozenset(absent))
    assert type(made) is Graph, "a right composition has a graph"
    return made


def refused(
    doctypes: tuple[AnyDocType, ...],
    structures: tuple[Structure, ...] = (),
    absent: tuple[str, ...] = (),
) -> str:
    """Say why there is no graph."""
    here = registry(*doctypes)
    return unasked(said, Graph, here, structures, frozenset(absent))


def told(where: str, rule: str) -> str:
    return f"DefinitionError: {where}: {rule}"


def links(made: Graph) -> list[tuple[str, str, str, Bond, str, str]]:
    return gives(
        lambda: [
            (
                one.start.key,
                one.by,
                one.end.key,
                one.bond,
                one.order,
                one.reverse,
            )
            for one in made.links
        ]
    )


def inactive(made: Graph) -> list[tuple[str, str, str, str]]:
    return gives(
        lambda: [
            (one.start.key, one.by, one.target, one.reverse) for one in made.inactive
        ]
    )


@cache
def SAMPLE_LINKS() -> object:  # noqa: N802  # the name it has
    def build() -> object:
        return [
            ("sample.item", "node", "sample.node", Bond.OWNER, "position", "items"),
            ("sample.item", "other", "sample.node", Bond.LINK, "", ""),
            ("sample.node", "parent", "sample.node", Bond.PARENT, "", ""),
            ("sample.node", "first", "sample.item", Bond.LINK, "", ""),
            ("sample.node", "alpha.up", "sample.node", Bond.LINK, "", ""),
            ("sample.tag", "node", "sample.node", Bond.LINK, "", "tags"),
            ("sample.tag", "item", "sample.item", Bond.LINK, "", ""),
        ]

    return gives(build)


def test_g1_every_order_gives_one_graph() -> None:
    made = []
    for kinds in permutations((the_item(), node_more(), the_tag())):
        here = new_registry((new_owner("sample", kinds),))
        orders = permutations(
            (owned_item(), items_back(), tags_back(), node_tree(), more_tree())
        )
        made.extend(gives(Graph, here, given) for given in orders)
    assert len(made) == 720
    first = made[0]
    same = gives(lambda: all(one == first for one in made))
    assert same, "equal in every order"
    got = gives(lambda: {hash(one) for one in made})
    want = {gives(hash, first)}
    same = gives(lambda: got == want)
    assert same
    got = len({gives(repr, one) for one in made})
    same = gives(lambda: got == 1)
    assert same
    got = links(first)
    want = SAMPLE_LINKS()
    same = gives(lambda: got == want)
    assert same


def test_g2_to_itself_to_each_other_and_two_to_one() -> None:
    made = graph((the_node(), the_item()))
    got = [gives(lambda: row[:3]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = [
        ("sample.item", "node", "sample.node"),
        ("sample.item", "other", "sample.node"),
        ("sample.node", "parent", "sample.node"),
        ("sample.node", "first", "sample.item"),
    ]
    assert got == want
    assert inactive(made) == []


def test_qa_1_reciprocal_links_in_both_orders() -> None:
    first = gives(Graph, new_registry((new_owner("sample", (the_item(), the_node())),)))
    second = gives(
        Graph, new_registry((new_owner("sample", (the_node(), the_item())),))
    )
    same = gives(lambda: first == second)
    assert same, "one graph"
    got = [gives(lambda: row[1]) for row in links(first)]  # noqa: B023  # called at once, in the loop
    want = ["node", "other", "parent", "first"]
    assert got == want


def test_g3_the_bond_the_order_and_the_way_back() -> None:
    made = graph(
        (node_more(), the_item(), the_tag()),
        (owned_item(), node_tree(), items_back(), tags_back()),
    )
    got = links(made)
    want = SAMPLE_LINKS()
    same = gives(lambda: got == want)
    assert same
    ends = gives(lambda: [(one.start, one.end) for one in made.links])
    here = gives(lambda: {one.key: one for one in made.registry.doctypes})
    got = all(
        start is here[gives(lambda: start.key)] and end is here[gives(lambda: end.key)]  # noqa: B023  # called at once, in the loop
        for start, end in ends
    )
    assert got, "both ends are the registry's own"


def test_g3_a_doctype_that_is_owned_and_a_tree() -> None:
    def classes() -> type:
        def build() -> type:
            class Row(Record):
                node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
                at: Declared[int] = field(IntegerField())
                up: Declared[Ref[Record] | None] = field(
                    Nullable(Link("sample.row", Ref[Record])), default=None
                )

            return Row

        return gives(build)

    Row = classes()  # noqa: N806  # the names the records have

    row = new_define("sample.row", 1, Row).doctype
    given = (
        new_owned(row, by=Row.node, order=Row.at),
        new_tree(row, by=Row.up),
    )
    made = graph((the_node(), the_item(), row), given)
    got = [
        gives(lambda: one[1:5])  # noqa: B023  # called at once, in the loop
        for one in links(made)
        if gives(lambda: one[0] == "sample.row")  # noqa: B023  # called at once, in the loop
    ]
    want = [
        ("node", "sample.node", Bond.OWNER, "at"),
        ("up", "sample.row", Bond.PARENT, ""),
    ]
    assert got == want


def test_g4_pointing_to() -> None:
    made = graph(
        (node_more(), the_item(), the_tag()),
        (owned_item(), node_tree(), items_back(), tags_back()),
    )
    found = gives(made.pointing_to, node_more())
    assert type(found) is tuple
    got = [(gives(lambda: one.start.key), one.by) for one in found]  # noqa: B023  # called at once, in the loop
    want = [
        ("sample.item", "node"),
        ("sample.item", "other"),
        ("sample.node", "parent"),
        ("sample.node", "alpha.up"),
        ("sample.tag", "node"),
    ]
    same = gives(lambda: got == want)
    assert same
    got = gives(made.pointing_to, the_node())
    same = gives(lambda: got == found)
    assert same, "the plain one asks the same"
    got = gives(made.pointing_to, the_tag())
    same = gives(lambda: got == ())
    assert same


def test_g5_an_absent_module_that_may_be_and_one_that_is_there() -> None:
    def classes() -> type:
        def build() -> type:
            class Loose(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )
                given: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()]))
                )

            return Loose

        return gives(build)

    Loose = classes()  # noqa: N806  # the names the records have

    loose = new_define("sample.loose", 1, Loose).doctype
    absent = graph((loose,), absent=("measure",))
    got = links(absent)
    same = gives(lambda: got == [])
    assert same
    assert inactive(absent) == [
        ("sample.loose", "near", "measure.point", ""),
        ("sample.loose", "given", "measure.point", ""),
    ]
    there = graph((loose, measure_point()), absent=("measure",))
    assert inactive(there) == []
    got = [gives(lambda: row[1]) for row in links(there)]  # noqa: B023  # called at once, in the loop
    want = ["near", "given"]
    same = gives(lambda: got == want)
    assert same


def test_qa_3_an_owner_without_doctypes_is_there() -> None:
    def classes() -> type:
        def build() -> type:
            class Loose(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )

            return Loose

        return gives(build)

    Loose = classes()  # noqa: N806  # the names the records have

    loose = new_define("sample.loose", 1, Loose).doctype
    here = registry(loose, bare=("measure",))
    absent = frozenset({"measure"})
    got = said(Graph, here, (), absent)
    want = told("sample.loose.near", "must have its target measure.point")
    assert got == want


def test_g5a_a_link_with_a_reference_as_default_while_the_module_is_there() -> None:
    made = graph((preset(), measure_point()), absent=("measure",))
    got = [gives(lambda: row[1]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = ["near"]
    assert got == want


def preset() -> AnyDocType:
    """A record whose optional link has a reference as its default."""

    def build() -> AnyDocType:
        class Preset(Record):
            near: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])),
                default=Ref(measure_point(), UUID(int=7)),
            )

        return new_define("sample.preset", 1, Preset).doctype

    return gives(build)


@cache
def way_near() -> Structure:
    return new_way(measure_point(), "nears", the_mark(), by=Mark().near)


@cache
def way_far() -> Structure:
    return new_way(survey_point(), "fars", the_mark(), by=Mark().far)


def test_g5b_a_way_back_goes_with_its_link() -> None:
    back = gives(Reverse, the_node(), "marks", foreign_mark(), by=Foreign().near)
    other = gives(Reverse, the_node(), "mraks", foreign_mark(), by=Foreign().near)
    named = graph((foreign_mark(),), (back,), ("sample",))
    misspelt = graph((foreign_mark(),), (other,), ("sample",))
    none = graph((foreign_mark(),), (), ("sample",))
    assert inactive(named) == [("measure.mark", "near", "sample.node", "measure.marks")]
    assert inactive(misspelt)[0][3] == "measure.mraks"
    assert inactive(none)[0][3] == ""
    same = gives(lambda: named != misspelt)
    assert same
    same = gives(lambda: named != none)
    assert same
    same = gives(lambda: misspelt != none)
    assert same
    there = graph((foreign_mark(), the_node(), the_item()), (back,))
    got = [
        gives(lambda: row[5])  # noqa: B023  # called at once, in the loop
        for row in links(there)
        if gives(lambda: row[0] == "measure.mark")  # noqa: B023  # called at once, in the loop
    ]
    want = ["measure.marks"]
    assert got == want


@cache
def Three() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Three(Record):
            """One class said as itself, between quotes and not at all."""

            __qualname__ = "Three"

            one: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])), default=None
            )
            two: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )
            any: Declared[Ref[Record] | None] = field(
                Nullable(Link("measure.point", Ref[Record])), default=None
            )

        return Three

    return gives(build)


def test_g5c_two_links_to_one_absent_key_that_agree() -> None:
    three = new_define("sample.three", 1, Three()).doctype
    given = (
        gives(Reverse, measure_point(), "ones", three, by=Three().one),
        gives(Reverse, measure_point(), "twos", three, by=Three().two),
    )
    made = graph((three,), given, ("measure",))
    assert [row[3] for row in inactive(made)] == ["sample.ones", "sample.twos", ""]


@pytest.mark.parametrize("case", ["without", "with ways back"])
@pytest.mark.parametrize("written", [Mark, QuotedMark], ids=["class", "quotes"])
def test_g5d_two_modules_of_which_one_is_chosen(
    written: Callable[[], type[Record]], case: str
) -> None:
    written = written()
    ways = case != "without"
    mark = new_define("sample.mark", 1, written).doctype
    both = (
        new_way(measure_point(), "nears", mark, by=vars(written)["near"]),
        new_way(survey_point(), "fars", mark, by=vars(written)["far"]),
    )
    given = both if ways else ()
    absent = ("measure", "survey")
    names = ("sample.nears", "sample.fars") if ways else ("", "")
    for order in permutations(given):
        neither = graph((mark,), order, absent)
        assert inactive(neither) == [
            ("sample.mark", "near", "measure.point", names[0]),
            ("sample.mark", "far", "survey.point", names[1]),
        ]
        measure = graph((mark, measure_point()), order, absent)
        got = [gives(lambda: row[1]) for row in links(measure)]  # noqa: B023  # called at once, in the loop
        want = ["near"]
        assert got == want
        got = [gives(lambda: row[5]) for row in links(measure)]  # noqa: B023  # called at once, in the loop
        want = [names[0]]
        assert got == want
        assert inactive(measure) == [("sample.mark", "far", "survey.point", names[1])]
        survey = graph((mark, survey_point()), order, absent)
        got = [gives(lambda: row[1]) for row in links(survey)]  # noqa: B023  # called at once, in the loop
        want = ["far"]
        assert got == want
        assert inactive(survey) == [("sample.mark", "near", "measure.point", names[0])]
    owners = owned_by(mark, measure_point(), survey_point())
    got = said(Registry, owners)
    want = told("Point", "must have one key, not measure.point and survey.point")
    assert got == want


def test_g5e_what_only_the_installed_module_can_show() -> None:
    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class Twice(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )
                spot: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.spot", Ref[Point()])), default=None
                )

            class Borrowed(Record):
                near: Declared[Ref[Node()] | None] = field(
                    Nullable(Link("measure.point", Ref[Node()])), default=None
                )

            return Twice, Borrowed

        return gives(build)

    Twice, Borrowed = classes()  # noqa: N806  # the names the records have

    twice = new_define("sample.twice", 1, Twice).doctype
    quoted = new_define("sample.quoted", 1, Quoted()).doctype
    borrowed = new_define("sample.borrowed", 1, Borrowed).doctype
    assert inactive(graph((twice,), absent=("measure",))) != []
    assert inactive(graph((quoted,), absent=("measure",))) != []
    assert (
        inactive(graph((the_node(), the_item(), borrowed), absent=("measure",))) != []
    )
    spot = new_define("measure.spot", 1, Point()).doctype
    owners = owned_by(twice, measure_point(), spot)
    got = said(Registry, owners)
    want = told("Point", "must have one key, not measure.point and measure.spot")
    assert got == want
    theirs = new_define("measure.point", 1, Quoted()).doctype
    owners = owned_by(quoted, theirs)
    got = said(Registry, owners)
    want = told("Quoted", "must have one key, not measure.point and sample.quoted")
    assert got == want
    node = new_define("measure.point", 1, Node()).doctype
    owners = owned_by(the_node(), borrowed, node)
    got = said(Registry, owners)
    want = told("Node", "must have one key, not measure.point and sample.node")
    assert got == want


def two_authors() -> tuple[AnyDocType, AnyDocType, AnyDocType, tuple[Structure, ...]]:
    """``alpha``, ``beta`` and ``sample`` each call their way back "notes"."""

    def build() -> tuple[AnyDocType, AnyDocType, AnyDocType, tuple[Structure, ...]]:
        class Mine(Record):
            node: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )

        class Theirs(Record):
            node: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )

        class Ours(Record):
            node: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )

        alpha = new_define("alpha.mark", 1, Mine).doctype
        beta = new_define("beta.mark", 1, Theirs).doctype
        ours = new_define("sample.note", 1, Ours).doctype
        ways = (
            new_way(the_node(), "notes", alpha, by=Mine.node),
            new_way(the_node(), "notes", beta, by=Theirs.node),
            new_way(the_node(), "notes", ours, by=Ours.node),
        )
        return alpha, beta, ours, ways

    return gives(build)


def test_g5f_two_modules_with_one_name_for_their_ways_back() -> None:
    alpha, beta, ours, ways = two_authors()
    made = [
        graph((the_node(), the_item(), alpha, beta, ours), order)
        for order in permutations(ways)
    ]
    same = gives(lambda: all(one == made[0] for one in made))
    assert same, "one graph in every order"
    got = [
        (gives(lambda: row[0]), gives(lambda: row[5]))  # noqa: B023  # called at once, in the loop
        for row in links(made[0])
        if gives(lambda: row[5])  # noqa: B023  # called at once, in the loop
    ]
    want = [
        ("alpha.mark", "alpha.notes"),
        ("beta.mark", "beta.notes"),
        ("sample.note", "notes"),
    ]
    assert got == want
    gone = graph((alpha, beta), gives(lambda: ways[:2]), ("sample",))
    assert inactive(gone) == [
        ("alpha.mark", "node", "sample.node", "alpha.notes"),
        ("beta.mark", "node", "sample.node", "beta.notes"),
    ]


@cache
def Gained() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Gained(Record):
            """``sample.node`` in a later revision, with a field ``notes``."""

            __qualname__ = "Gained"

            notes: Declared[int] = field(IntegerField())

        return Gained

    return gives(build)


@pytest.mark.parametrize("source", ["sample", "beta"])
def test_g5g_another_name_beside_a_field_of_that_name(source: str) -> None:
    def classes() -> type:
        def build() -> type:
            class Wide(Record):
                node: Declared[Ref[Record] | None] = field(
                    Nullable(Link("sample.node", Ref[Record])), default=None
                )

            return Wide

        return gives(build)

    Wide = classes()  # noqa: N806  # the names the records have

    alpha = new_define("alpha.mark", 1, Wide).doctype
    if source == "sample":
        node = new_define("sample.node", 2, Gained()).doctype
        kinds: tuple[AnyDocType, ...] = (node, alpha)
    else:
        more = gives(lambda: schema_of(Node()).extended("beta", schema_of(Named())))
        node = new_define("sample.node", 1, Node(), schema=more).doctype
        kinds = (node, the_item(), alpha)
    back = gives(Reverse, node, "notes", alpha, by=Wide.node)
    made = graph(kinds, (back,))
    got = [
        gives(lambda: row[5])  # noqa: B023  # called at once, in the loop
        for row in links(made)
        if gives(lambda: row[0] == "alpha.mark")  # noqa: B023  # called at once, in the loop
    ]
    want = ["alpha.notes"]
    assert got == want


def test_g6_an_empty_registry_and_one_without_links() -> None:
    empty = gives(Graph, new_registry(()))
    got = links(empty)
    same = gives(lambda: got == [])
    assert same
    assert inactive(empty) == []
    plain = new_define("sample.plain", 1, Plain()).doctype
    got = links(graph((plain,)))
    same = gives(lambda: got == [])
    assert same
    got = gives(Graph, new_registry(()))
    same = gives(lambda: got == empty)
    assert same


@cache
def Later() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Later(Record):
            """A link to a class that stands later in the file."""

            __qualname__ = "Later"

            tag: Declared[Ref["Ahead"]] = field(Link("sample.ahead", Ref["Ahead"]))

        return Later

    return gives(build)


@cache
def Ahead() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Ahead(Record):
            __qualname__ = "Ahead"
            at: Declared[int] = field(IntegerField())

        return Ahead

    return gives(build)


def test_g7_the_ways_to_write_the_class() -> None:
    def classes() -> type:
        def build() -> type:
            class Self(Record):
                up: Declared[Ref["Self"] | None] = field(
                    Nullable(Link("sample.self", Ref["Self"])), default=None
                )
                node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
                any: Declared[Ref[Record]] = field(Link("sample.node", Ref[Record]))

            return Self

        return gives(build)

    Self = classes()  # noqa: N806  # the names the records have

    own = new_define("sample.self", 1, Self).doctype
    later = new_define("sample.later", 1, Later()).doctype
    ahead = new_define("sample.ahead", 1, Ahead()).doctype
    made = graph((the_node(), the_item(), own, later, ahead))
    got = [
        (gives(lambda: row[0]), gives(lambda: row[1]))  # noqa: B023  # called at once, in the loop
        for row in links(made)
        if gives(lambda: row[0] != "sample.node")  # noqa: B023  # called at once, in the loop
    ][-4:]
    want = [
        ("sample.later", "tag"),
        ("sample.self", "up"),
        ("sample.self", "node"),
        ("sample.self", "any"),
    ]
    assert got == want


def test_g8_a_structure_about_the_plain_doctype() -> None:
    made = graph((node_more(), the_item()), (node_tree(), owned_item(), items_back()))
    got = [gives(lambda: row[3]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = [
        Bond.OWNER,
        Bond.LINK,
        Bond.PARENT,
        Bond.LINK,
        Bond.LINK,
    ]
    assert got == want


def test_g8a_a_source_in_revision_two() -> None:
    item = new_define("sample.item", 2, Item()).doctype
    back = gives(Reverse, the_node(), "items", item, by=Item().node)
    made = graph((the_node(), item), (back,))
    got = [gives(lambda: row[5]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = ["items", "", "", ""]
    assert got == want


def test_g9_nothing_changes_and_no_default_is_shown() -> None:
    made = graph(
        (node_more(), the_item(), the_tag()),
        (owned_item(), node_tree(), items_back(), tags_back()),
    )
    gone = graph((foreign_mark(),), absent=("sample",))
    link, away = gives(lambda: (made.links[0], gone.inactive[0]))
    assert type(link) is Connection
    assert type(away) is Inactive
    for one in (made, link, away):
        assert_fixed(one)
    for shown in (made, gone, link, away):
        want = gives(repr, shown)
        assert "secret" not in want
    want = gives(repr, link)
    assert "sample.item" in want


def test_g10_made_of_doctypes_made_apart() -> None:
    node = new_define("sample.node", 1, Node()).doctype
    item = new_define("sample.item", 1, Item()).doctype
    given = (
        new_owned(item, by=Item().node, order=Item().position),
        new_way(node, "items", item, by=Item().node),
    )
    apart = graph((node, item), given)
    together = graph((the_node(), the_item()), (owned_item(), items_back()))
    same = gives(lambda: apart == together)
    assert same
    got = gives(hash, apart)
    want = gives(hash, together)
    assert got == want


@cache
def Counting() -> type:  # noqa: N802  # the name it has
    def build() -> type:
        @final
        @dataclass(frozen=True)
        class Counting(FieldType[str, Absence]):
            """A kind that keeps count of what it is asked."""

            __qualname__ = "Counting"

            asked: ClassVar[list[object]] = []

            @property
            @override
            def value_type(self) -> type[str]:
                self.asked.append("value_type")
                return str

            @property
            @override
            def written_type(self) -> type[object]:
                self.asked.append("written_type")
                return str

            @property
            @override
            def basic(self) -> Field[object, object]:
                self.asked.append("basic")
                return self

            @override
            def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
                self.asked.append(value)
                return Accepted(value) if type(value) is str else absence(value)

        return Counting

    return gives(build)


def test_g11_no_kind_is_asked() -> None:
    def classes() -> type:
        def build() -> type:
            class Counted(Record):
                kind: Declared[str] = field(Counting()(), default="x")
                node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))

            return Counted

        return gives(build)

    Counted = classes()  # noqa: N806  # the names the records have

    counted = new_define("sample.counted", 1, Counted).doctype
    here = registry(the_node(), the_item(), counted)
    Counting().asked.clear()
    made = gives(Graph, here)
    got = gives(made.pointing_to, the_node())
    assert got
    got = gives(repr, made)
    assert got
    want = gives(Graph, here)
    same = gives(lambda: made == want)
    assert same
    assert Counting().asked == []


def added(source: str) -> Schema:
    def build() -> Schema:
        class Near(Record):
            near: Declared[Ref[Record] | None] = field(
                Nullable(Link(f"{source}.point", Ref[Record])), default=None
            )

        return schema_of(Near)

    return gives(build)


def test_g12_the_order_of_extensions_is_a_part_of_the_graph() -> None:
    plain = gives(schema_of, Plain())
    alpha, beta = added("alpha"), added("beta")
    first = gives(lambda: plain.extended("alpha", alpha).extended("beta", beta))
    second = gives(lambda: plain.extended("beta", beta).extended("alpha", alpha))
    one = new_define("sample.plain", 1, Plain(), schema=first).doctype
    two = new_define("sample.plain", 1, Plain(), schema=second).doctype
    absent = ("alpha", "beta")
    got = registry(one)
    want = registry(two)
    same = gives(lambda: got != want)
    assert same
    got = graph((one,), absent=absent)
    want = graph((two,), absent=absent)
    same = gives(lambda: got != want)
    assert same
    assert refused((one,)) == told(
        "sample.plain.alpha.near", "must have its target alpha.point"
    )
    assert refused((two,)) == told(
        "sample.plain.beta.near", "must have its target beta.point"
    )
    for kinds in permutations((one, the_item(), the_node())):
        here = new_registry((new_owner("sample", kinds),))
        made = gives(Graph, here, (), frozenset(absent))
        want = graph((one, the_item(), the_node()), absent=absent)
        same = gives(lambda: made == want)  # noqa: B023  # called at once, in the loop
        assert same


@cache
def Outer() -> type:  # noqa: N802  # the name it has
    def build() -> type:
        class Outer:
            """Records that stand directly in a class."""

            __qualname__ = "Outer"

            class Point(Record):
                __qualname__ = "Outer.Point"
                near: Declared[Ref["Point"] | None] = field(
                    Nullable(Link("measure.point", Ref["Point"])), default=None
                )

            class Node(Record):
                __qualname__ = "Outer.Node"
                up: Declared[Ref["Node"] | None] = field(
                    Nullable(Link("sample.node", Ref["Node"])), default=None
                )

            class Item(Record):
                __qualname__ = "Outer.Item"
                up: Declared[Ref["Item"] | None] = field(
                    Nullable(Link("sample.inner", Ref["Item"])), default=None
                )

            class Lone(Record):
                __qualname__ = "Outer.Lone"
                up: Declared[Ref["Lone"] | None] = field(  # noqa: F821
                    Nullable(Link("sample.lone", Ref["Lone"])), default=None
                )

        return Outer

    return gives(build)


def test_g13_a_quoted_name_in_a_class_means_the_one_at_the_top() -> None:
    inner = new_define("sample.outer", 1, Outer().Point).doctype
    assert inactive(graph((inner,), absent=("measure",))) == [
        ("sample.outer", "near", "measure.point", "")
    ]
    there = graph((inner, measure_point()), absent=("measure",))
    got = [gives(lambda: row[2]) for row in links(there)]  # noqa: B023  # called at once, in the loop
    want = ["measure.point"]
    assert got == want
    other = new_define("measure.point", 1, Other()).doctype
    assert refused((inner, other), absent=("measure",)) == told(
        "sample.outer.near", "must be written as the class of measure.point"
    )


def test_r1_an_unknown_target() -> None:
    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class Required(Record):
                near: Declared[Ref[Point()]] = field(Link("sample.gone", Ref[Point()]))

            class Optional(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("sample.gone", Ref[Point()])), default=None
                )

            return Required, Optional

        return gives(build)

    Required, Optional = classes()  # noqa: N806  # the names the records have

    for record in (Required, Optional):
        one = new_define("sample.from", 1, record).doctype
        rule = told("sample.from.near", "must have its target sample.gone")
        assert refused((one,)) == rule
        assert refused((one,), absent=("measure",)) == rule


def test_qa_2_null_says_nothing_about_an_absent_module() -> None:
    def classes() -> type:
        def build() -> type:
            class Optional(Record):
                node: Declared[Ref[Node()] | None] = field(
                    Nullable(Link("sample.node", Ref[Node()])), default=None
                )

            return Optional

        return gives(build)

    Optional = classes()  # noqa: N806  # the names the records have

    one = new_define("sample.from", 1, Optional).doctype
    assert refused((one,)) == told(
        "sample.from.node", "must have its target sample.node"
    )


def test_r2_a_required_link_to_an_absent_module() -> None:
    def classes() -> type:
        def build() -> type:
            class Required(Record):
                near: Declared[Ref[Point()]] = field(
                    Link("measure.point", Ref[Point()])
                )

            return Required

        return gives(build)

    Required = classes()  # noqa: N806  # the names the records have

    one = new_define("sample.from", 1, Required).doctype
    assert refused((one,), absent=("measure",)) == told(
        "sample.from.near", "must be optional, since measure may be absent"
    )


def test_r2a_qa_4_a_reference_as_default_of_a_link_to_an_absent_module() -> None:
    one = preset()
    made = gives(record_from, one.record, {}, one.schema)
    assert type(made) is Accepted, "without the rule the record would point there"
    rule = "must not have a reference as its default, since measure may be absent"
    assert refused((one,), absent=("measure",)) == told("sample.preset.near", rule)


def member(kind: object, **given: object) -> Member:
    def build() -> Member:
        return Member("near", kind, **given)  # the kinds are right ones

    return gives(build)


def test_r2a_check_waits_alone() -> None:
    optional = gives(lambda: Nullable(Link("measure.point", Ref[Point()])))
    where, target = "sample.from.near", "measure.point"
    for right in (member(optional), member(optional, default=None)):
        got = gives(check_waits, where, right, target)
        assert got is None
    got = said(
        check_waits, where, member(gives(lambda: Link(target, Ref[Point()]))), target
    )
    want = told(where, "must be optional, since measure may be absent")
    same = gives(lambda: got == want)
    assert same
    preset_one = member(optional, default=gives(Ref, measure_point(), UUID(int=7)))
    got = said(check_waits, where, preset_one, target)
    want = told(
        where, "must not have a reference as its default, since measure may be absent"
    )
    same = gives(lambda: got == want)
    assert same
    both = member(
        gives(lambda: Link(target, Ref[Point()])),
        default=gives(Ref, measure_point(), UUID(int=7)),
    )
    got = said(check_waits, where, both, target)
    want = told(where, "must be optional, since measure may be absent")
    same = gives(lambda: got == want)
    assert same


def test_r3_an_unknown_name_of_an_owner_that_is_there() -> None:
    def classes() -> type:
        def build() -> type:
            class Misspelt(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.pont", Ref[Point()])), default=None
                )

            return Misspelt

        return gives(build)

    Misspelt = classes()  # noqa: N806  # the names the records have

    one = new_define("sample.from", 1, Misspelt).doctype
    assert refused((one, measure_point()), absent=("measure",)) == told(
        "sample.from.near", "must have its target measure.pont"
    )
    bare = registry(one, bare=("measure",))
    got = said(Graph, bare, (), frozenset({"measure"}))
    want = told("sample.from.near", "must have its target measure.pont")
    assert got == want


def wrong(key: str, target: str = "sample.node") -> str:
    return told(key, f"must be written as the class of {target}")


def test_qa_7_r4_another_class_under_the_key() -> None:
    other = new_define("sample.node", 1, OtherNode()).doctype
    assert refused((other, the_item())) == wrong("sample.item.node")


@cache
def Seeks() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Seeks(Record):
            """Quotes a name that this module has; the registry has another's."""

            __qualname__ = "Seeks"

            node: Declared[Ref["Node"]] = field(Link("sample.node", Ref["Node"]))

        return Seeks

    return gives(build)


@cache
def Wants() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Wants(Record):
            __qualname__ = "Wants"
            tag: Declared[Ref["Tag"]] = field(Link("sample.tag", Ref["Tag"]))

        return Wants

    return gives(build)


def test_r4_a_name_of_another_module() -> None:
    node = new_define("sample.node", 1, OtherNode()).doctype
    tag = new_define("sample.tag", 1, OtherTag()).doctype
    seeks = new_define("sample.seeks", 1, Seeks()).doctype
    wants = new_define("sample.wants", 1, Wants()).doctype
    assert refused((node, seeks)) == wrong("sample.seeks.node")
    assert refused((tag, wants)) == wrong("sample.wants.tag", "sample.tag")


@cache
def Misnamed() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Misnamed(Record):
            __qualname__ = "Misnamed"
            node: Declared[Ref["Nod"]] = field(Link("sample.node", Ref["Nod"]))  # noqa: F821

        return Misnamed

    return gives(build)


def test_qa_8_r4_a_name_that_is_misspelt() -> None:
    one = new_define("sample.misnamed", 1, Misnamed()).doctype
    assert refused((the_node(), the_item(), one)) == wrong("sample.misnamed.node")


def test_r4_quotes_for_another_record_in_a_function() -> None:
    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class First(Record):
                at: Declared[int] = field(IntegerField())

            class Second(Record):
                first: Declared[Ref["First"] | None] = field(
                    Nullable(Link("sample.first", Ref["First"])), default=None
                )

            return First, Second

        return gives(build)

    First, Second = classes()  # noqa: N806  # the names the records have

    first = new_define("sample.first", 1, First).doctype
    second = new_define("sample.second", 1, Second).doctype
    assert refused((first, second)) == wrong("sample.second.first", "sample.first")


def node_named(qualname: str) -> type[Record]:
    """A record called ``Node`` that names itself, with a name of class set by hand."""

    def build() -> type[Record]:
        class Node(Record):
            __qualname__ = qualname
            node: Declared[Ref["Node"] | None] = field(
                Nullable(Link("sample.node", Ref["Node"])), default=None
            )

        return Node

    return gives(build)


#: Parts that only look like the mark that Python writes for a function.
ALIKE = ["<", "<LOCALS>", "<locals>x"]


def seeker_named(qualname: str) -> type[Record]:
    """A record that names ``Node``, with a name of class set by hand."""

    def build() -> type[Record]:
        class Seeker(Record):
            __qualname__ = qualname
            node: Declared[Ref["Node"]] = field(Link("sample.node", Ref["Node"]))

        return Seeker

    return gives(build)


@pytest.mark.parametrize("part", ALIKE)
def test_r4_only_the_exact_mark_says_a_function(part: str) -> None:
    record = seeker_named(f"{part}.Seeker")
    one = new_define("sample.seeker", 1, record).doctype
    got = links(graph((the_node(), the_item(), one)))
    want = ("sample.seeker", "node", "sample.node", Bond.LINK, "", "")
    there = gives(lambda: want in got)
    assert there


@pytest.mark.parametrize("part", ALIKE)
def test_r4_a_part_like_the_mark_is_a_class_in_the_function(part: str) -> None:
    record = node_named(f"make.<locals>.{part}.Node")
    one = new_define("sample.node", 1, record).doctype
    assert refused((one,)) == wrong("sample.node.node")


@cache
def Added() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Added(Record):
            __qualname__ = "Added"
            item: Declared[Ref["Item"] | None] = field(
                Nullable(Link("sample.item", Ref["Item"])), default=None
            )

        return Added

    return gives(build)


def held(target: str) -> AnyDocType:
    """A record in a function that names another one between quotes."""

    def build() -> AnyDocType:
        class Holder(Record):
            other: Declared[Ref["Absent"] | None] = field(  # noqa: F821
                Nullable(Link(target, Ref["Absent"])),
                default=None,
            )

        return new_define("sample.holder", 1, Holder).doctype

    return gives(build)


def nested(name: str, target: str) -> AnyDocType:
    """A record in a class that stands in a function, naming ``name`` in quotes."""

    def build() -> AnyDocType:
        class Holder:
            class Inner(Record):
                other: Declared[Ref[name] | None] = field(
                    Nullable(Link(target, Ref[name])), default=None
                )

        return new_define("sample.inner", 1, Holder.Inner).doctype

    return gives(build)


def deeper(name: str, target: str) -> AnyDocType:
    """A record in a class in a class that stands in a function."""

    def build() -> AnyDocType:
        class Holder:
            class Middle:
                class Inner(Record):
                    other: Declared[Ref[name] | None] = field(
                        Nullable(Link(target, Ref[name])), default=None
                    )

        return new_define("sample.inner", 1, Holder.Middle.Inner).doctype

    return gives(build)


@cache
def Factory() -> type:  # noqa: N802  # the name it has
    def build() -> type:
        class Factory:
            """Records that are made by a method."""

            __qualname__ = "Factory"

            @staticmethod
            def local(name: str, target: str) -> AnyDocType:
                def build() -> AnyDocType:
                    class Inner(Record):
                        other: Declared[Ref[name] | None] = field(
                            Nullable(Link(target, Ref[name])), default=None
                        )

                    return new_define("sample.inner", 1, Inner).doctype

                return gives(build)

            @staticmethod
            def in_a_class(name: str, target: str) -> AnyDocType:
                def build() -> AnyDocType:
                    class Holder:
                        class Inner(Record):
                            other: Declared[Ref[name] | None] = field(
                                Nullable(Link(target, Ref[name])), default=None
                            )

                    return new_define("sample.inner", 1, Holder.Inner).doctype

                return gives(build)

        return Factory

    return gives(build)


@pytest.mark.parametrize(
    "make",
    [nested, deeper, lambda *said: Factory().in_a_class(*said)],
    ids=["class in function", "class in class", "class in method"],
)
def test_r4_no_quotes_in_a_class_that_stands_in_a_function(
    make: Callable[[str, str], AnyDocType],
) -> None:
    other = make("Node", "sample.node")
    assert refused((the_node(), the_item(), other)) == wrong("sample.inner.other")
    own = make("Inner", "sample.inner")
    assert refused((own,)) == wrong("sample.inner.other", "sample.inner")


def test_r4_a_method_is_a_function() -> None:
    other = Factory().local("Node", "sample.node")
    assert refused((the_node(), the_item(), other)) == wrong("sample.inner.other")
    own = Factory().local("Inner", "sample.inner")
    got = [gives(lambda: row[2]) for row in links(graph((own,)))]  # noqa: B023  # called at once, in the loop
    want = ["sample.inner"]
    assert got == want


@pytest.mark.parametrize("case", ["absent", "there"])
def test_r4b_no_quotes_in_a_class_that_stands_in_a_function(case: str) -> None:
    kinds = (measure_point(),) if case == "there" else ()
    for make in (nested, deeper, Factory().in_a_class, Factory().local):
        one = make("Point", "measure.point")
        assert refused((one, *kinds), absent=("measure",)) == wrong(
            "sample.inner.other", "measure.point"
        )


@pytest.mark.parametrize("case", ["absent", "there"])
def test_r4b_quotes_that_can_never_fit(case: str) -> None:
    def classes() -> type:
        def build() -> type:
            class Near(Record):
                near: Declared[Ref["Point"] | None] = field(
                    Nullable(Link("measure.point", Ref["Point"])), default=None
                )

            return Near

        return gives(build)

    Near = classes()  # noqa: N806  # the names the records have

    node = new_define(
        "sample.node",
        1,
        Node(),
        schema=gives(lambda: schema_of(Node()).extended("alpha", schema_of(Near))),
    ).doctype
    kinds = (measure_point(),) if case == "there" else ()
    assert refused((node, the_item(), *kinds), absent=("measure",)) == wrong(
        "sample.node.alpha.near", "measure.point"
    )
    holder = held("measure.point")
    assert refused((holder, *kinds), absent=("measure",)) == wrong(
        "sample.holder.other", "measure.point"
    )


def test_r4b_quotes_in_an_added_field_for_a_record_that_is_there() -> None:
    more = gives(lambda: schema_of(Node()).extended("alpha", schema_of(Added())))
    node = new_define("sample.node", 1, Node(), schema=more).doctype
    assert refused((node, the_item())) == wrong("sample.node.alpha.item", "sample.item")


class Inside:
    """A record inside a class, beside one of that name at the top."""


def test_r4a_a_record_inside_a_class() -> None:
    inner = new_define("sample.outer", 1, Outer().Node).doctype
    got = [
        gives(lambda: row[2])  # noqa: B023  # called at once, in the loop
        for row in links(graph((the_node(), the_item(), inner)))
    ][-1]
    assert got == "sample.node"
    own = new_define("sample.inner", 1, Outer().Item).doctype
    assert refused((own,)) == wrong("sample.inner.up", "sample.inner")
    lone = new_define("sample.lone", 1, Outer().Lone).doctype
    assert refused((lone,)) == wrong("sample.lone.up", "sample.lone")


@cache
def Seeker() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Seeker(Record):
            """Ask for ``Tag`` by name and by the class."""

            __qualname__ = "Seeker"

            named: Declared[Ref["Tag"] | None] = field(
                Nullable(Link("sample.tag", Ref["Tag"])), default=None
            )

        return Seeker

    return gives(build)


@cache
def Sought() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Sought(Record):
            __qualname__ = "Sought"
            named: Declared[Ref["Tag"] | None] = field(
                Nullable(Link("sample.second", Ref["Tag"])), default=None
            )

        return Sought

    return gives(build)


@cache
def Exact() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Exact(Record):
            __qualname__ = "Exact"
            named: Declared[Ref[Tag()] | None] = field(
                Nullable(Link("sample.tag", Ref[Tag()])), default=None
            )

        return Exact

    return gives(build)


@cache
def Doubled() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Doubled(Record):
            """A second class of this module that says it is ``Tag``."""

            __qualname__ = "Tag"
            at: Declared[int] = field(IntegerField())

        return Doubled

    return gives(build)


def test_r4a_two_records_of_one_name_in_one_module() -> None:
    second = new_define("sample.second", 1, Doubled()).doctype
    seeker = new_define("sample.seeker", 1, Seeker()).doctype
    sought = new_define("sample.sought", 1, Sought()).doctype
    exact = new_define("sample.exact", 1, Exact()).doctype
    all_of = (the_node(), the_item(), the_tag(), second)
    assert refused((*all_of, seeker)) == wrong("sample.seeker.named", "sample.tag")
    assert refused((*all_of, sought)) == wrong("sample.sought.named", "sample.second")
    assert links(graph((*all_of, exact)))


def added_to_node(*more: tuple[str, Field[object, object], object]) -> AnyDocType:
    """Give ``sample.node`` with what ``alpha`` adds: name, kind and default."""

    def build() -> Schema:
        members = tuple(
            Member(name, kind, default=default) for name, kind, default in more
        )
        return schema_of(Node()).extended("alpha", Schema("Extra", members))

    return new_define("sample.node", 1, Node(), schema=gives(build)).doctype


@pytest.mark.parametrize("state", ["absent", "there"])
def test_each_rule_of_a_link_holds_for_an_added_field(state: str) -> None:
    def build() -> tuple[Field[object, object], ...]:
        needed = Link("measure.point", Ref[Point()])
        other = Nullable(Link("measure.point", Ref[Tag()]))
        astray = Nullable(Link("measure.pont", Ref[Record]))
        return needed, Nullable(needed), other, astray

    needed, near, other, astray = gives(build)
    start = gives(Ref, measure_point(), UUID(int=7))
    required = added_to_node(("near", needed, MISSING))
    preset = added_to_node(("near", near, start))
    wrongly = added_to_node(("near", other, None))
    two = added_to_node(("near", near, None), ("far", other, None))
    misspelt = added_to_node(("near", astray, None))
    at = "sample.node.alpha.near"
    cases: tuple[tuple[AnyDocType, str], ...]
    if state == "absent":
        rule = "since measure may be absent"
        default = f"must not have a reference as its default, {rule}"
        unlike = "must be described with one class, not those of "
        cases = (
            (required, told(at, f"must be optional, {rule}")),
            (preset, told(at, default)),
            (two, told("measure.point", f"{unlike}sample.node.alpha.far and {at}")),
        )
        here: tuple[AnyDocType, ...] = (the_item(),)
    else:
        cases = (
            (wrongly, wrong(at, "measure.point")),
            (misspelt, told(at, "must have its target measure.pont")),
        )
        here = (the_item(), measure_point())
        near_of_alpha = (
            "sample.node",
            "alpha.near",
            "measure.point",
            Bond.LINK,
            "",
            "",
        )
        for one in (required, preset):
            right = links(graph((one, *here)))
            among = gives(lambda: near_of_alpha in right)  # noqa: B023  # called at once, in the loop
            assert among
    heard = [refused((one, *here), absent=("measure",)) for one, _ in cases]
    assert heard == [words for _, words in cases]


def test_r4a_a_second_record_of_one_name_under_the_key_of_another_module() -> None:
    second = new_define("measure.second", 1, Doubled()).doctype
    seeker = new_define("sample.seeker", 1, Seeker()).doctype
    kinds = (the_node(), the_item(), the_tag(), second, seeker)
    assert refused(kinds) == wrong("sample.seeker.named", "sample.tag")


@pytest.mark.parametrize("state", ["absent", "there"])
def test_r4b_an_added_field_that_quotes_the_name_of_the_record(state: str) -> None:
    def build() -> tuple[object, ...]:
        return tuple(
            Nullable(Link(key, Ref["Node"])) for key in ("sample.node", "measure.node")
        )

    own, far = gives(build)
    one = added_to_node(("near", own, None))
    two = added_to_node(("near", far, None))
    at = "sample.node.alpha.near"
    beside = (new_define("measure.node", 1, OtherNode()).doctype,)
    here = (the_item(), *(beside if state == "there" else ()))
    assert refused((one, *here)) == wrong(at)
    assert refused((two, *here), absent=("measure",)) == wrong(at, "measure.node")


def test_g3_an_added_link_with_the_name_of_an_own_one_is_only_a_link() -> None:
    def build() -> tuple[AnyDocType, AnyDocType]:
        link = Nullable(Link("sample.node", Ref[Node()]))
        made = []
        for key, record, name in (
            ("sample.item", Item(), "node"),
            ("sample.node", Node(), "parent"),
        ):
            more = Schema("Extra", (Member(name, link, default=None),))
            schema = schema_of(record).extended("alpha", more)
            made.append(define(key, 1, record, schema=schema).doctype)
        item, node = made
        return item, node

    made = graph(gives(build), (owned_item(), node_tree(), items_back()))
    got = [gives(lambda: row[:2] + row[3:]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    assert got == [
        ("sample.item", "node", Bond.OWNER, "position", "items"),
        ("sample.item", "other", Bond.LINK, "", ""),
        ("sample.item", "alpha.node", Bond.LINK, "", ""),
        ("sample.node", "parent", Bond.PARENT, "", ""),
        ("sample.node", "first", Bond.LINK, "", ""),
        ("sample.node", "alpha.parent", Bond.LINK, "", ""),
    ]


def test_qa_6_r5_a_way_back_over_a_field_that_is_gone() -> None:
    def classes() -> type:
        def build() -> type:
            class Renamed(Record):
                parent: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))

            return Renamed

        return gives(build)

    Renamed = classes()  # noqa: N806  # the names the records have

    renamed = new_define("sample.item", 1, Renamed).doctype
    got = said(Reverse, the_node(), "items", renamed, by=Item().node)
    want = told(
        "sample.node.items",
        "by must be a link of its own from sample.item to sample.node",
    )
    assert got == want
    assert refused((the_node(), renamed), (items_back(),)) == told(
        "sample.item",
        "must be described with the class that is in the registry, "
        "unlike sample.node.items",
    )


def stale(record: type[Record], key: str, revision: int = 2) -> AnyDocType:
    return new_define(key, revision, record).doctype


def test_qa_5_r5_another_revision() -> None:
    item = stale(Item(), "sample.item")
    given = (gives(Owned, item, by=Item().node, order=Item().position),)
    assert refused((the_node(), the_item()), given) == told(
        "sample.item",
        "must be described in revision 1, not 2, as sample.item.node says",
    )
    assert graph((the_node(), item), given)
    node = stale(Node(), "sample.node")
    tree = gives(Tree, node, by=Node().parent)
    assert refused((the_node(), the_item()), (tree,)) == told(
        "sample.node",
        "must be described in revision 1, not 2, as sample.node.parent says",
    )
    back = gives(Reverse, node, "items", the_item(), by=Item().node)
    assert refused((the_node(), the_item()), (back,)) == told(
        "sample.node",
        "must be described in revision 1, not 2, as sample.node.items says",
    )
    assert refused((node, the_item()), (items_back(),)) == told(
        "sample.node",
        "must be described in revision 2, not 1, as sample.node.items says",
    )


@cache
def Row() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Row(Record):
            __qualname__ = "Row"
            node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
            at: Declared[int] = field(IntegerField())

        return Row

    return gives(build)


@cache
def Branch() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Branch(Record):
            __qualname__ = "Branch"
            node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
            at: Declared[int] = field(IntegerField())
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.row", Ref[Record])), default=None
            )

        return Branch

    return gives(build)


def test_r5_a_doctype_that_is_not_there() -> None:
    row = new_define("sample.row", 1, Row()).doctype
    branch = new_define("sample.row", 1, Branch()).doctype
    owned = gives(Owned, row, by=Row().node, order=Row().at)
    tree = gives(Tree, branch, by=Branch().up)
    rule = "must be in the registry"
    assert refused((the_node(), the_item()), (owned,)) == told("sample.row", rule)
    assert refused((the_node(), the_item()), (tree,)) == told("sample.row", rule)


def test_r5_a_way_back_that_dangles() -> None:
    assert refused((the_node(), the_item()), (tags_back(),)) == told(
        "sample.node.tags", "must have both ends, and sample.tag isn't there"
    )
    back = gives(Reverse, the_node(), "marks", foreign_mark(), by=Foreign().near)
    assert refused((), (back,), ("measure",)) == told(
        "sample.node.measure.marks", "must have both ends, and measure.mark isn't there"
    )
    assert refused((foreign_mark(),), (way_near(),), ("sample",)) == told(
        "measure.point.sample.nears",
        "must have both ends, and measure.point isn't there",
    )


def test_r5_a_stale_source_of_an_inactive_way_back() -> None:
    old = new_define("measure.mark", 2, Foreign()).doctype
    back = gives(Reverse, the_node(), "marks", old, by=Foreign().near)
    assert refused((foreign_mark(),), (back,), ("sample",)) == told(
        "measure.mark",
        "must be described in revision 1, not 2, as sample.node.measure.marks says",
    )


def test_r5_another_record() -> None:
    other = new_define("sample.node", 1, OtherNode()).doctype
    tree = gives(Tree, the_node(), by=Node().parent)
    assert refused((other,), (tree,)) == told(
        "sample.node",
        "must be described with the class that is in the registry, "
        "unlike sample.node.parent",
    )


def test_r5_the_way_back_and_a_field_of_the_registry() -> None:
    alpha, _, _, ways = two_authors()
    more = gives(lambda: schema_of(Node()).extended("alpha", schema_of(Named())))
    node = new_define("sample.node", 1, Node(), schema=more).doctype
    name = "sample.node.alpha.notes"
    for back in (
        gives(lambda: ways[0]),
        gives(Reverse, node, "notes", alpha, by=vars(alpha.record)["node"]),
    ):
        assert refused((node, the_item(), alpha), (back,)) == told(
            name, "must not be a field too"
        )
    got = graph((alpha,), (gives(lambda: ways[0]),), ("sample",))
    assert got


def test_r4d_the_lowest_of_two_whole_names() -> None:
    alpha, beta, _, ways = two_authors()
    more = gives(lambda: schema_of(Node()).extended("alpha", schema_of(Named())))
    more = gives(lambda: more.extended("beta", schema_of(Named())))
    node = new_define("sample.node", 1, Node(), schema=more).doctype
    for order in permutations(gives(lambda: ways[:2])):
        assert refused((node, the_item(), alpha, beta), order) == told(
            "sample.node.alpha.notes", "must not be a field too"
        )


def two_of(first: type[Record], second: type[Record]) -> AnyDocType:
    """A record with two optional links to ``measure.point``, of these classes."""

    def build() -> AnyDocType:
        class Both(Record):
            near: Declared[Ref[first] | None] = field(
                Nullable(Link("measure.point", Ref[first])), default=None
            )
            far: Declared[Ref[second] | None] = field(
                Nullable(Link("measure.point", Ref[second])), default=None
            )

        return new_define("sample.both", 1, Both).doctype

    return gives(build)


def test_r4c_two_links_with_two_classes() -> None:
    one = two_of(Point(), Other())
    assert refused((one,), absent=("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of sample.both.far"
        " and sample.both.near",
    )


def lowest_pair(
    linked: tuple[type[Record], type[Record]],
    shown: tuple[type[Record], type[Record]],
) -> str:
    """Name the two that R4c has to tell, after the paper: the lowest that differ."""
    claimed = [
        ("measure.point.sample.fars", shown[1]),
        ("measure.point.sample.nears", shown[0]),
        ("sample.both.far", linked[1]),
        ("sample.both.near", linked[0]),
    ]
    said_of = [(name, cls) for name, cls in claimed if cls is not Record]
    return next(
        f"{name} and {other}"
        for (name, one), (other, two) in combinations(said_of, 2)
        if one is not two
    )


@pytest.mark.parametrize(
    "beside", [(), ("survey",)], ids=["alone", "another optional module"]
)
def test_r4c_a_small_world(beside: tuple[str, ...]) -> None:
    classes: tuple[type[Record], ...] = (Point(), Other(), Record)
    for first, second, revisions, shown in product(
        classes, classes, ((1, 1), (1, 2)), ((Point(), Point()), (Point(), Other()))
    ):
        both = two_of(first, second)
        record = both.record
        given = tuple(
            new_way(
                new_define("measure.point", revision, cls).doctype,
                name,
                both,
                by=vars(record)[link],
            )
            for revision, cls, name, link in zip(
                revisions, shown, ("nears", "fars"), ("near", "far"), strict=True
            )
        )
        absent = ("measure", *beside)
        said_of = refused((both,), given, absent)
        claims = {one for one in (first, second, *shown) if one is not Record}
        if revisions[0] != revisions[1]:
            assert said_of == told(
                "measure.point",
                "must be described in one revision, not 1, "
                "as measure.point.sample.nears says, and 2, "
                "as measure.point.sample.fars says",
            )
        elif len(claims) > 1:
            assert said_of == told(
                "measure.point",
                "must be described with one class, not those of "
                + lowest_pair((first, second), shown),
            )
        else:
            assert said_of == "made"


def test_r4c_a_way_back_with_another_class_than_its_link() -> None:
    def classes() -> type:
        def build() -> type:
            class Only(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )

            return Only

        return gives(build)

    Only = classes()  # noqa: N806  # the names the records have

    only = new_define("sample.only", 1, Only).doctype
    other = new_define("measure.point", 1, Other()).doctype
    back = gives(Reverse, other, "fars", only, by=Only.near)
    assert refused((only,), (back,), ("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of measure.point.sample.fars"
        " and sample.only.near",
    )


@cache
def TwoWays() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class TwoWays(Record):
            """Quotes and a class of another name, at the top of the file."""

            __qualname__ = "TwoWays"

            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )
            far: Declared[Ref[Other()] | None] = field(
                Nullable(Link("measure.point", Ref[Other()])), default=None
            )

        return TwoWays

    return gives(build)


def test_r4c_quotes_at_the_top_and_another_class() -> None:
    one = new_define("sample.two", 1, TwoWays()).doctype
    assert refused((one,), absent=("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of sample.two.far"
        " and sample.two.near",
    )


def test_two_modules_that_need_the_same_absent_module_differently() -> None:
    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class Needs(Record):
                near: Declared[Ref[Point()]] = field(
                    Link("measure.point", Ref[Point()])
                )

            class Wants(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )

            return Needs, Wants

        return gives(build)

    Needs, Wants = classes()  # noqa: N806  # the names the records have

    alpha = new_define("alpha.needs", 1, Needs).doctype
    beta = new_define("beta.wants", 1, Wants).doctype
    assert refused((alpha, beta), absent=("measure",)) == told(
        "alpha.needs.near", "must be optional, since measure may be absent"
    )
    assert inactive(graph((beta,), absent=("measure",)))


def test_two_modules_with_one_name_are_refused_by_the_registry() -> None:
    mine = new_define("alpha.mine", 1, Plain()).doctype
    theirs = new_define("alpha.theirs", 1, Other()).doctype
    got = said(Registry, (new_owner("alpha", (mine,)), new_owner("alpha", (theirs,))))
    want = told("alpha", "must be an owner once")
    assert got == want


def test_r6_two_owners_and_a_circle() -> None:
    row = new_define("sample.row", 1, Row()).doctype
    first = gives(Owned, row, by=Row().node, order=Row().at)
    second = gives(Owned, row, by=Row().node, order=Row().at)
    assert refused((the_node(), the_item(), row), (first, second)) == told(
        "sample.row", "must be owned once, not again by sample.row.node to sample.node"
    )
    other = new_define("sample.row", 2, Row()).doctype
    third = gives(Owned, other, by=Row().node, order=Row().at)
    assert refused((the_node(), the_item(), row), (first, third)) == told(
        "sample.row",
        "must be owned once, "
        "not by sample.row.node to sample.node in revisions 1 and 2",
    )

    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class Back(Record):
                row: Declared[Ref[Row()]] = field(Link("sample.row", Ref[Row()]))
                at: Declared[int] = field(IntegerField())

            class Forth(Record):
                back: Declared[Ref[Record]] = field(Link("sample.back", Ref[Record]))
                at: Declared[int] = field(IntegerField())

            return Back, Forth

        return gives(build)

    Back, Forth = classes()  # noqa: N806  # the names the records have

    back = new_define("sample.back", 1, Back).doctype
    forth = new_define("sample.row", 1, Forth).doctype
    given = (
        gives(Owned, back, by=Back.row, order=Back.at),
        gives(Owned, forth, by=Forth.back, order=Forth.at),
    )
    assert refused((the_node(), the_item(), back, forth), given) == told(
        "sample.back, sample.row", "must not own each other"
    )


def test_r7_nothing_is_changed_by_a_refusal() -> None:
    here = registry(the_node(), the_item())
    given = (owned_item(), items_back())
    before = gives(Graph, here, given)
    again = registry(the_node(), the_item())
    got = said(Graph, here, (tags_back(),))
    want = told("sample.node.tags", "must have both ends, and sample.tag isn't there")
    same_2 = gives(lambda: got == want)
    assert same_2
    got = said(Graph, here, given, frozenset({1}))
    want = told("may_be_absent", "must be a frozen set of names")
    same_2 = gives(lambda: got == want)
    assert same_2
    same = gives(lambda: here == again)
    assert same
    got = gives(Graph, here, given)
    same_2 = gives(lambda: got == before)
    assert same_2

    def classes() -> type:
        def build() -> type:
            class Lost(Record):
                near: Declared[Ref[Point()]] = field(Link("sample.gone", Ref[Point()]))

            return Lost

        return gives(build)

    Lost = classes()  # noqa: N806  # the names the records have

    lost = new_define("sample.lost", 1, Lost).doctype
    assert refused((lost,)) != "made"
    gone = new_define("sample.gone", 1, Point()).doctype
    assert graph((lost, gone))


def test_qa_9_another_assembly_stays() -> None:
    other = new_define("sample.node", 1, OtherNode()).doctype
    first = gives(Graph, registry(the_node(), the_item()))
    second = gives(Graph, registry(other))
    shown = gives(repr, second)
    assert refused((the_node(), the_item()), (tags_back(),)) != "made"
    want = gives(Graph, registry(the_node(), the_item()))
    same = gives(lambda: first == want)
    assert same
    got = gives(repr, second)
    assert got == shown


class Hostile:
    @override
    def __repr__(self) -> str:
        raise RuntimeError


def gone_proxy() -> object:
    class Short:
        pass

    one = Short()
    made = weakref.proxy(one)
    del one
    return made


def huge() -> object:
    return 10**5000


@pytest.mark.parametrize(
    "make", [Hostile, gone_proxy, huge], ids=["cannot be shown", "gone", "huge"]
)
def test_r7a_what_cannot_be_asked(make: Callable[[], object]) -> None:
    given = make()
    here = registry(the_node(), the_item())
    structures = told("structures", "must be a tuple of structures")
    # The answer is kept first: showing what was given may itself fail.
    for answer, expected in (
        (said(Graph, given), told("registry", "must be a Registry")),
        (said(Graph, here, (given,)), structures),
        (said(Graph, here, given), structures),
        (
            said(Graph, here, (), given),
            told("may_be_absent", "must be a frozen set of names"),
        ),
    ):
        assert answer == expected


def test_r8_wrong_arguments() -> None:
    here = registry(the_node(), the_item())
    structures = told("structures", "must be a tuple of structures")
    got = said(Graph, ())
    want = told("registry", "must be a Registry")
    assert got == want
    got = said(Graph, here, [])
    assert got == structures
    got = said(Graph, here, owned_item())
    assert got == structures
    absent = told("may_be_absent", "must be a frozen set of names")
    for one in ({"measure"}, "measure", frozenset({1}), frozenset({"a.b"}), None):
        got = said(Graph, here, (), one)
        assert got == absent


def test_r8_a_class_built_on_what_is_asked_for() -> None:
    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class Composed(Registry):
                pass

            class Names(frozenset[str]):
                __slots__ = ()

            return Composed, Names

        return gives(build)

    Composed, Names = classes()  # noqa: N806  # the names the records have

    made = object.__new__(Composed)
    here = registry(the_node(), the_item())
    registry_rule = told("registry", "must be a Registry")
    names_rule = told("may_be_absent", "must be a frozen set of names")
    refusal = said(Graph, made)
    assert refusal == registry_rule
    names = Names({"measure"})
    got = said(Graph, here, (), names)
    assert got == names_rule


def test_r8_pointing_to_what_is_not_there() -> None:
    made = graph((the_node(), the_item()))
    rule = "must be in the registry"
    got = said(made.pointing_to, the_tag())
    want = told("sample.tag", rule)
    assert got == want
    got = said(made.pointing_to, stale(Node(), "sample.node"))
    want = told("sample.node", rule)
    assert got == want
    other = new_define("sample.node", 1, OtherNode()).doctype
    got = said(made.pointing_to, other)
    want = told("sample.node", rule)
    assert got == want
    got = said(made.pointing_to, "sample.node")
    want = told("doctype", "must be a DocType")
    assert got == want
    got = said(made.pointing_to, anew("sample.node"))
    want = told("doctype", "must be a DocType")
    assert got == want


def test_r8_an_owner_without_doctypes_answers_for_none() -> None:
    here = registry(the_node(), the_item(), bare=("bare",))
    made = gives(Graph, here)
    got = said(made.pointing_to, new_define("bare.thing", 1, Node()).doctype)
    want = told("bare.thing", "must be in the registry")
    assert got == want


def test_r9_replace_is_refused() -> None:
    made = graph((the_node(), the_item()))
    got = said(replace, made).startswith("TypeError: ")
    assert got
    expected = "ValueError" if sys.version_info < (3, 13) else "TypeError"
    for name in ("registry", "links", "inactive"):
        got = said(replace, made, **{name: ()}).startswith(f"{expected}: ")
        assert got


def test_r5a_the_first_rule() -> None:
    here = registry(the_node(), the_item())
    got = said(Graph, (), [], {"measure"})
    want = told("registry", "must be a Registry")
    assert got == want
    got = said(Graph, here, [], {"measure"})
    want = told("may_be_absent", "must be a frozen set of names")
    assert got == want


@cache
def Loose() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Loose(Record):
            __qualname__ = "Loose"
            near: Declared[Ref[Point()] | None] = field(
                Nullable(Link("sample.gone", Ref[Point()])), default=None
            )

        return Loose

    return gives(build)


def test_r5a_structures_before_links_before_ends() -> None:
    loose = new_define("sample.loose", 1, Loose()).doctype
    assert refused(
        (the_node(), the_item(), loose), (owned_item(), owned_item())
    ) == told(
        "sample.item",
        "must be owned once, not again by sample.item.node to sample.node",
    )
    assert refused((the_node(), the_item(), loose), (tags_back(),)) == told(
        "sample.loose.near", "must have its target sample.gone"
    )


@cache
def Kept() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Kept(Record):
            """``sample.tree``, as the registry has it."""

            __qualname__ = "Kept"

            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.tree", Ref[Record])), default=None
            )

        return Kept

    return gives(build)


@cache
def Changed() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Changed(Record):
            """``sample.tree``, as a structure still describes it."""

            __qualname__ = "Changed"

            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.tree", Ref[Record])), default=None
            )

        return Changed

    return gives(build)


def kept(revision: int = 1) -> AnyDocType:
    return new_define("sample.tree", revision, Kept()).doctype


def test_r5a_the_rules_of_the_ends_in_their_order() -> None:
    row = new_define("sample.row", 1, Row()).doctype
    owned = new_owned(row, by=Row().node, order=Row().at)
    old = new_owned(stale(Item(), "sample.item"), by=Item().node, order=Item().position)
    other = new_tree(new_define("sample.tree", 1, Changed()).doctype, by=Changed().up)
    here = (the_node(), the_item(), kept())
    # An end that is not there, before a dangling way back.
    for order in permutations((owned, tags_back())):
        assert refused(here, order) == told("sample.row", "must be in the registry")
    # A dangling way back, before a revision.
    for order in permutations((tags_back(), old)):
        assert refused(here, order) == told(
            "sample.node.tags", "must have both ends, and sample.tag isn't there"
        )
    # A revision, before a class.
    for order in permutations((old, other)):
        assert refused(here, order) == told(
            "sample.item",
            "must be described in revision 1, not 2, as sample.item.node says",
        )
    # A class, before a field of the same name.
    alpha, _, _, ways = two_authors()
    more = gives(lambda: schema_of(Node()).extended("alpha", schema_of(Named())))
    named = new_define("sample.node", 1, Node(), schema=more).doctype
    for order in permutations((gives(lambda: ways[0]), other)):
        assert refused((named, the_item(), alpha, kept()), order) == told(
            "sample.tree",
            "must be described with the class that is in the registry, "
            "unlike sample.tree.up",
        )


def test_r5a_within_a_rule_the_lowest_is_told() -> None:
    def classes() -> tuple[type, ...]:
        def build() -> tuple[type, ...]:
            class First(Record):
                b: Declared[Ref[Point()]] = field(Link("sample.gone", Ref[Point()]))
                a: Declared[Ref[Point()]] = field(Link("sample.lost", Ref[Point()]))

            class Second(Record):
                a: Declared[Ref[Point()]] = field(Link("sample.lost", Ref[Point()]))

            return First, Second

        return gives(build)

    First, Second = classes()  # noqa: N806  # the names the records have

    first = new_define("sample.a", 1, First).doctype
    second = new_define("sample.b", 1, Second).doctype
    for kinds in permutations((first, second)):
        assert refused(kinds) == told("sample.a.b", "must have its target sample.gone")
    x = new_define("sample.x", 1, Row()).doctype
    y = new_define("sample.y", 1, Branch()).doctype
    owned_x = new_owned(x, by=Row().node, order=Row().at)
    owned_y = new_owned(y, by=Branch().node, order=Branch().at)
    for order in permutations((owned_x, owned_y)):
        assert refused((the_node(), the_item()), order) == told(
            "sample.x", "must be in the registry"
        )
    marks = gives(Reverse, the_node(), "marks", foreign_mark(), by=Foreign().near)
    for order in permutations((tags_back(), marks)):
        assert refused((the_node(), the_item()), order) == told(
            "sample.node.measure.marks",
            "must have both ends, and measure.mark isn't there",
        )


def test_r5a_of_two_ends_that_are_gone_the_lower_key() -> None:
    back = gives(Reverse, the_node(), "marks", foreign_mark(), by=Foreign().near)
    assert refused((), (back,), ("measure",)) == told(
        "sample.node.measure.marks", "must have both ends, and measure.mark isn't there"
    )


def test_r5a_three_revisions() -> None:
    given = (new_tree(kept(2), by=Kept().up), new_tree(kept(3), by=Kept().up))
    for order in permutations(given):
        assert refused((kept(),), order) == told(
            "sample.tree",
            "must be described in revision 1, not 2, as sample.tree.up says",
        )


def test_r5a_revisions_of_an_absent_doctype_and_one_that_is_there() -> None:
    def classes() -> type:
        def build() -> type:
            class Mine(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )
                far: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )
                spot: Declared[Ref[Point()] | None] = field(
                    Nullable(Link("measure.point", Ref[Point()])), default=None
                )

            return Mine

        return gives(build)

    Mine = classes()  # noqa: N806  # the names the records have

    mine = new_define("sample.mine", 1, Mine).doctype
    ways = tuple(
        new_way(
            new_define("measure.point", number, Point()).doctype,
            name,
            mine,
            by=vars(Mine)[name],
        )
        for number, name in ((1, "near"), (2, "far"), (3, "spot"))
    )
    stale_item = stale(Item(), "sample.item")
    old = new_owned(stale_item, by=Item().node, order=Item().position)
    for order in permutations(ways):
        assert refused((mine,), order, ("measure",)) == told(
            "measure.point",
            "must be described in one revision, not 1, "
            "as measure.point.sample.near says, and 2, "
            "as measure.point.sample.far says",
        )
    for order in permutations((*ways[:2], old)):
        assert refused((mine, the_node(), the_item()), order, ("measure",)) == told(
            "measure.point",
            "must be described in one revision, not 1, "
            "as measure.point.sample.near says, and 2, "
            "as measure.point.sample.far says",
        )


def test_r5a_all_of_one_link_before_the_next() -> None:
    def classes() -> type:
        def build() -> type:
            class Wrong(Record):
                node: Declared[Ref[Point()]] = field(Link("sample.node", Ref[Point()]))
                lost: Declared[Ref[Point()]] = field(Link("sample.lost", Ref[Point()]))

            return Wrong

        return gives(build)

    Wrong = classes()  # noqa: N806  # the names the records have

    one = new_define("sample.wrong", 1, Wrong).doctype
    assert refused((the_node(), the_item(), one)) == wrong("sample.wrong.node")


def test_r7_a_graph_holds_what_it_said() -> None:
    made = graph((the_node(), the_item()), (owned_item(),))
    got = said(Graph, registry(the_node(), the_item()), (owned_item(), owned_item()))
    assert got != "made"
    got = next(gives(lambda: row[3]) for row in links(made))  # noqa: B023  # called at once, in the loop
    want = Bond.OWNER
    assert got is want


def test_the_bond_has_three_values() -> None:
    got = gives(lambda: [(one.name, one.value) for one in Bond])
    assert got == [
        ("LINK", "link"),
        ("OWNER", "owner"),
        ("PARENT", "parent"),
    ]


def test_equal_texts_and_numbers_need_not_be_one_object() -> None:
    """Keys, names and revisions of data are objects of their own."""

    def classes() -> type:
        def build() -> type:
            class Own(Record):
                up: Declared[Ref["Own"] | None] = field(
                    Nullable(Link(anew("sample.own"), Ref[anew("Own")])), default=None
                )

            return Own

        return gives(build)

    Own = classes()  # noqa: N806  # the names the records have

    large = "1000000"
    own = new_define(anew("sample.own"), int(large), Own).doctype
    again = new_define(anew("sample.own"), int(large), Own).doctype
    made = graph((own,))
    found = gives(made.pointing_to, again)
    assert [one.by for one in found] == ["up"]


def test_a_later_description_of_a_present_doctype_counts() -> None:
    right = new_define(anew("sample.tree"), 1, Kept()).doctype
    wrong_one = new_define(anew("sample.tree"), 2, Kept()).doctype
    given = (new_tree(right, by=Kept().up), new_tree(wrong_one, by=Kept().up))
    assert refused((kept(),), given) == told(
        "sample.tree", "must be described in revision 1, not 2, as sample.tree.up says"
    )


def apart(first: type[Record], second: type[Record]) -> AnyDocType:
    """Two links to one absent key, written as two texts."""

    def build() -> AnyDocType:
        class Both(Record):
            near: Declared[Ref[first] | None] = field(
                Nullable(Link(anew("measure.point"), Ref[first])), default=None
            )
            far: Declared[Ref[second] | None] = field(
                Nullable(Link(anew("measure.point"), Ref[second])), default=None
            )

        return new_define("sample.both", 1, Both).doctype

    return gives(build)


def test_each_link_to_an_absent_key_counts() -> None:
    one = apart(Point(), Other())
    assert refused((one,), absent=("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of sample.both.far"
        " and sample.both.near",
    )


def test_each_way_back_about_an_absent_key_counts() -> None:
    both = apart(Record, Record)
    given = tuple(
        new_way(
            new_define(anew("measure.point"), 1, cls).doctype,
            name,
            both,
            by=vars(both.record)[link],
        )
        for cls, name, link in ((Point(), "nears", "near"), (Other(), "fars", "far"))
    )
    assert refused((both,), given, ("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of"
        " measure.point.sample.fars and measure.point.sample.nears",
    )


@cache
def Carried() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Carried(Record):
            """An inactive link with a way back, and then links that have none."""

            __qualname__ = "Carried"

            gone: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])), default=None
            )
            here: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )
            far: Declared[Ref[Point()] | None] = field(
                Nullable(Link("survey.point", Ref[Point()])), default=None
            )

        return Carried

    return gives(build)


@cache
def Waits() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Waits(Record):
            __qualname__ = "Waits"
            near: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])), default=None
            )
            far: Declared[Ref[Point()]] = field(Link("survey.point", Ref[Point()]))

        return Waits

    return gives(build)


def test_g5b_a_name_is_not_carried_to_the_next_link() -> None:
    carried = new_define("sample.carried", 1, Carried()).doctype
    back = new_way(measure_point(), "carriers", carried, by=Carried().gone)
    made = graph((the_node(), the_item(), carried), (back,), ("measure", "survey"))
    got = [
        gives(lambda: row[5])  # noqa: B023  # called at once, in the loop
        for row in links(made)
        if gives(lambda: row[0] == "sample.carried")  # noqa: B023  # called at once, in the loop
    ]
    want = [""]
    assert got == want
    got = [gives(lambda: row[3]) for row in inactive(made)]  # noqa: B023  # called at once, in the loop
    want = ["sample.carriers", ""]
    assert got == want


def test_g3_a_way_back_of_a_link_to_itself() -> None:
    back = new_way(the_node(), "children", the_node(), by=Node().parent)
    made = graph((the_node(), the_item()), (back,))
    got = [
        (gives(lambda: row[1]), gives(lambda: row[5]))  # noqa: B023  # called at once, in the loop
        for row in links(made)
        if gives(lambda: row[0] == "sample.node")  # noqa: B023  # called at once, in the loop
    ]
    want = [
        ("parent", "children"),
        ("first", ""),
    ]
    assert got == want


def test_r2_each_inactive_link_can_wait_or_is_refused() -> None:
    waits = new_define("sample.waits", 1, Waits()).doctype
    assert refused((waits,), absent=("measure", "survey")) == told(
        "sample.waits.far", "must be optional, since survey may be absent"
    )


def fields_of(*parts: Structure) -> list[object]:
    """Give the very objects that structures and their DocTypes hold."""
    held_by = [*parts, *(part.doctype for part in parts)]
    return [read(one, name.name) for one in held_by for name in fields(one)]


def test_r7_a_refused_structure_stays_as_it_was_made() -> None:
    old = new_tree(stale(Node(), "sample.node"), by=Node().parent)
    other = new_tree(new_define("sample.tree", 1, Changed()).doctype, by=Changed().up)
    back = new_way(stale(Node(), "sample.node", 3), "items", the_item(), by=Item().node)
    given = (old, other, back)
    before = fields_of(*given)
    for one in given:
        assert refused((the_node(), the_item(), kept()), (one,)) != "made"
    assert refused((the_node(), the_item(), kept()), given) != "made"
    after = fields_of(*given)
    assert [id(one) for one in after] == [id(one) for one in before]
    revisions = [one.doctype.revision for one in given]
    assert revisions == [2, 1, 3]


HUGE = 10**5000


def test_r5a_a_revision_too_long_to_show() -> None:
    newer = new_tree(kept(HUGE), by=Kept().up)
    older = new_tree(kept(), by=Kept().up)
    rule = "must be described in revision"
    says = "as sample.tree.up says"
    assert refused((kept(),), (newer,)) == told(
        "sample.tree", f"{rule} 1, not int, {says}"
    )
    assert refused((kept(HUGE),), (older,)) == told(
        "sample.tree", f"{rule} int, not 1, {says}"
    )
    made = graph((kept(HUGE),), (newer,))
    got = [gives(lambda: row[3]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = [Bond.PARENT]
    assert got == want


@pytest.mark.parametrize(
    ("numbers", "told_as"),
    [((1, HUGE), ("1", "int")), ((HUGE, HUGE + 1), ("int", "int"))],
    ids=["one", "two"],
)
def test_r5a_two_revisions_too_long_of_an_absent_doctype(
    numbers: tuple[int, int], told_as: tuple[str, str]
) -> None:
    both = two_of(Point(), Point())
    ways = tuple(
        new_way(
            new_define("measure.point", number, Point()).doctype,
            name,
            both,
            by=vars(both.record)[name.removesuffix("s")],
        )
        for number, name in zip(numbers, ("nears", "fars"), strict=True)
    )
    first, other = told_as
    assert refused((both,), ways, ("measure",)) == told(
        "measure.point",
        f"must be described in one revision, not {first}, "
        f"as measure.point.sample.nears says, and {other}, "
        "as measure.point.sample.fars says",
    )


def test_r5a_a_long_revision_of_a_higher_key_hides_nothing() -> None:
    stale_item = new_owned(
        stale(Item(), "sample.item"), by=Item().node, order=Item().position
    )
    long = new_tree(kept(HUGE), by=Kept().up)
    for order in permutations((stale_item, long)):
        assert refused((the_node(), the_item(), kept()), order) == told(
            "sample.item",
            "must be described in revision 1, not 2, as sample.item.node says",
        )


# The very same call, asked again.


def refusals() -> list[tuple[Registry, tuple[Structure, ...], frozenset[str]]]:
    """One call for each place where ``Graph`` refuses."""

    def build() -> list[tuple[Registry, tuple[Structure, ...], frozenset[str]]]:
        here = registry(the_node(), the_item())
        loose = registry(
            the_node(), the_item(), new_define("sample.loose", 1, Loose()).doctype
        )
        stale_item = new_owned(
            stale(Item(), "sample.item"), by=Item().node, order=Item().position
        )
        changed = new_tree(
            new_define("sample.tree", 1, Changed()).doctype, by=Changed().up
        )
        alpha, _, _, ways = two_authors()
        more = schema_of(Node()).extended("alpha", schema_of(Named()))
        node = new_define("sample.node", 1, Node(), schema=more).doctype
        return [
            (here, (), frozenset({"a.b"})),
            (here, (owned_item(), owned_item()), frozenset()),
            (loose, (), frozenset()),
            (here, (tags_back(),), frozenset()),
            (here, (stale_item,), frozenset()),
            (registry(the_node(), the_item(), kept()), (changed,), frozenset()),
            (registry(node, the_item(), alpha), (ways[0],), frozenset()),
        ]

    return gives(build)


def test_r7_a_refused_call_is_refused_again() -> None:
    here = registry(the_node(), the_item())
    # Each call twice with nothing between, while it is still new to the core.
    for call in refusals():
        words = said(Graph, *call)
        got = said(Graph, *call)
        same = gives(lambda: got == words)  # noqa: B023  # called at once, in the loop
        assert same
    calls = refusals()
    first = [said(Graph, *call) for call in calls]
    assert all(one.startswith("DefinitionError: ") for one in first)
    got = [said(Graph, *call) for call in calls]
    same = gives(lambda: got == first)
    assert same
    for call, words in zip(calls, first, strict=True):
        # A right one with the same registry or the same structures, and again.
        got = gives(Graph, here, (owned_item(),))
        assert got
        got = said(Graph, *call)
        same = gives(lambda: got == words)  # noqa: B023  # called at once, in the loop
        assert same
        got = said(Graph, *call)
        same = gives(lambda: got == words)  # noqa: B023  # called at once, in the loop
        assert same
    wrong_registry: object = ()
    for _ in range(2):
        got = said(Graph, wrong_registry)
        want = told("registry", "must be a Registry")
        same = gives(lambda: got == want)  # noqa: B023  # called at once, in the loop
        assert same


def test_r8_pointing_to_the_same_wrong_doctype_twice() -> None:
    made = graph((the_node(), the_item()))
    other = new_define("sample.node", 1, OtherNode()).doctype
    wrong_ones = (the_tag(), stale(Node(), "sample.node"), other, "sample.node", None)
    # Each twice with nothing between, while it is still new to the core.
    for one in wrong_ones:
        words = said(made.pointing_to, one)
        got = said(made.pointing_to, one)
        same = gives(lambda: got == words)  # noqa: B023  # called at once, in the loop
        assert same
    first = [said(made.pointing_to, one) for one in wrong_ones]
    assert all(one.startswith("DefinitionError: ") for one in first)
    for _ in range(2):
        got = gives(made.pointing_to, the_node())
        assert got
        got = [said(made.pointing_to, one) for one in wrong_ones]
        same = gives(lambda: got == first)  # noqa: B023  # called at once, in the loop
        assert same


# Modules whose names are alike: each is its own.

ALIKE = ("crm", "crmplus", "CRM")


def point_of(module: str) -> AnyDocType:
    """``<module>.point``, with a record of its own."""

    def build() -> AnyDocType:
        class Spot(Record):
            at: Declared[int] = field(IntegerField())

        return new_define(f"{module}.point", 1, Spot).doctype

    return gives(build)


def seeker(module: str, target: str) -> tuple[AnyDocType, object]:
    """``<module>.seek``, with a link to ``target`` that can wait."""

    def build() -> tuple[AnyDocType, object]:
        class Seek(Record):
            near: Declared[Ref[Record] | None] = field(
                Nullable(Link(target, Ref[Record])), default=None
            )

        return new_define(f"{module}.seek", 1, Seek).doctype, Seek.near

    return gives(build)


@pytest.mark.parametrize(("wanted", "other"), list(permutations(ALIKE, 2)))
def test_r3_a_name_that_is_alike_is_another_module(wanted: str, other: str) -> None:
    seek, _ = seeker("sample", f"{wanted}.point")
    mine, theirs = point_of(wanted), point_of(other)
    missing = told("sample.seek.near", f"must have its target {wanted}.point")
    # The other module is there, or said to be absent: neither helps a missing one.
    assert refused((seek, theirs)) == missing
    assert refused((seek, theirs), absent=(other,)) == missing
    assert refused((seek,), absent=(other,)) == missing
    # What may be absent is, whatever else is there.
    for absent in ((wanted,), (wanted, other)):
        made = graph((seek, theirs), absent=absent)
        got = [gives(lambda: row[2]) for row in inactive(made)]  # noqa: B023  # called at once, in the loop
        want = [f"{wanted}.point"]
        same = gives(lambda: got == want)  # noqa: B023  # called at once, in the loop
        assert same
    # And what is there is found, whatever else may be absent.
    made = graph((seek, mine), absent=(other,))
    got = [gives(lambda: row[2]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = [f"{wanted}.point"]
    same = gives(lambda: got == want)
    assert same
    made = graph((seek, mine, theirs))
    got = [gives(lambda: row[2]) for row in links(made)]  # noqa: B023  # called at once, in the loop
    want = [f"{wanted}.point"]
    same = gives(lambda: got == want)
    assert same
    got = [one.start for one in gives(made.pointing_to, mine)]
    want = [seek]
    same = gives(lambda: got == want)
    assert same
    got = gives(made.pointing_to, theirs)
    same = gives(lambda: got == ())
    assert same
    # A module that is there has its keys: one that is alike doesn't lend them.
    bare = registry(seek, theirs, bare=(wanted,))
    got = said(Graph, bare, (), frozenset({wanted}))
    same = gives(lambda: got == missing)
    assert same
    alone = graph((seek, mine))
    got = said(alone.pointing_to, theirs)
    want = told(f"{other}.point", "must be in the registry")
    same = gives(lambda: got == want)
    assert same
    # The same class under a name that is alike is not the DocType of the registry.
    alias = new_define(f"{other}.point", 1, mine.record).doctype
    got = said(alone.pointing_to, alias)
    want = told(f"{other}.point", "must be in the registry")
    same = gives(lambda: got == want)
    assert same


@pytest.mark.parametrize(("first", "second"), list(permutations(ALIKE, 2)))
def test_r5_a_way_back_is_of_its_own_source(first: str, second: str) -> None:
    mine, my_link = seeker(first, "measure.point")
    theirs, their_link = seeker(second, "measure.point")
    point = point_of("measure")
    backs = (
        new_way(point, "seeks", mine, by=my_link),
        new_way(point, "seeks", theirs, by=their_link),
    )
    names = {first: f"{first}.seeks", second: f"{second}.seeks"}
    for given, said_by in ((backs, (first, second)), (backs[:1], (first,))):
        expected = {
            f"{module}.seek": names[module] if module in said_by else ""
            for module in (first, second)
        }
        made = graph((mine, theirs), given, ("measure",))
        got = {gives(lambda: row[0]): gives(lambda: row[3]) for row in inactive(made)}  # noqa: B023  # called at once, in the loop
        assert got == expected
        made = graph((mine, theirs, point), given)
        got = {gives(lambda: row[0]): gives(lambda: row[5]) for row in links(made)}  # noqa: B023  # called at once, in the loop
        assert got == expected
    # The source is gone and the one that is alike is there.
    lost = f"must have both ends, and {first}.seek isn't there"
    place = f"measure.point.{first}.seeks"
    assert refused((theirs, point), backs[:1]) == told(place, lost)
    assert refused((theirs,), backs[:1], ("measure", first)) == told(place, lost)


@pytest.mark.parametrize(("first", "second"), list(permutations(ALIKE, 2)))
def test_r4c_two_absent_modules_that_are_alike_say_their_own(
    first: str, second: str
) -> None:
    def classes() -> type:
        def build() -> type:
            class Both(Record):
                near: Declared[Ref[Point()] | None] = field(
                    Nullable(Link(f"{first}.point", Ref[Point()])), default=None
                )
                far: Declared[Ref[Other()] | None] = field(
                    Nullable(Link(f"{second}.point", Ref[Other()])), default=None
                )

            return Both

        return gives(build)

    Both = classes()  # noqa: N806  # the names the records have

    both = new_define("sample.both", 1, Both).doctype
    backs = (
        new_way(point_of(first), "nears", both, by=Both.near),
        new_way(point_of(second), "fars", both, by=Both.far),
    )
    assert graph((both,), absent=(first, second))
    for given, module in zip(backs, (first, second), strict=True):
        said_of = refused((both,), (given,), (first, second))
        want = told(
            f"{module}.point",
            "must be described with one class, not those of "
            + " and ".join(
                sorted(
                    (
                        (
                            f"{module}.point.sample."
                            f"{str(read(given, 'key')).rpartition('.')[2]}"
                        ),
                        f"sample.both.{'near' if module == first else 'far'}",
                    )
                )
            ),
        )
        assert said_of == want


# Whole keys that are alike: each is its own. One begins like another, ends like it,
# or differs in case only; every one is looked up while each other one is beside it.

TABLE = (
    "crm.point",
    "crm.points",
    "acrm.point",
    "zcrm.point",  # ends like the first and stands after it, as "acrm" stands before
    "CRM.point",
    "crm.Point",
    "crm.pin",
)
PAIRS = list(permutations(TABLE, 2))


def lowest(one: str, other: str) -> str:
    """Say that two claimants don't agree: the paper names the lower one first."""
    first, second = sorted((one, other))
    return f"must be described with one class, not those of {first} and {second}"


def module_of(key: str) -> str:
    return key.partition(".")[0]


def spot_of(key: str, revision: int = 1) -> AnyDocType:
    """A DocType under this key, with a record of its own and a link to itself."""

    def build() -> AnyDocType:
        class Spot(Record):
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link(key, Ref[Record])), default=None
            )

        return new_define(key, revision, Spot).doctype

    return gives(build)


def seek_of(
    key: str, target: str, written: type[Record] = Record, revision: int = 1
) -> tuple[AnyDocType, object, object]:
    """A row under this key that can wait for ``target`` and has a link to itself."""

    def build() -> tuple[AnyDocType, object, object]:
        class Seek(Record):
            near: Declared[Ref[written] | None] = field(
                Nullable(Link(target, Ref[written])), default=None
            )
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link(key, Ref[Record])), default=None
            )
            at: Declared[int] = field(IntegerField())

        made = new_define(key, revision, Seek).doctype
        return made, Seek.near, Seek.up

    return gives(build)


def row_of(key: str, revision: int = 1) -> tuple[AnyDocType, object, object, object]:
    """A row of ``sample.home`` with a link to ``measure.point`` and one to itself."""

    def build() -> tuple[AnyDocType, object, object, object]:
        class Row(Record):
            near: Declared[Ref[Record] | None] = field(
                Nullable(Link("measure.point", Ref[Record])), default=None
            )
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link(key, Ref[Record])), default=None
            )
            of: Declared[Ref[Record]] = field(Link("sample.home", Ref[Record]))
            at: Declared[int] = field(IntegerField())

        made = new_define(key, revision, Row).doctype
        return made, Row.near, Row.up, Row.of

    return gives(build)


def ends_of(made: Graph, start: str) -> list[tuple[str, Bond, str, str]]:
    return [
        (
            gives(lambda: row[2]),  # noqa: B023  # called at once, in the loop
            gives(lambda: row[3]),  # noqa: B023  # called at once, in the loop
            gives(lambda: row[4]),  # noqa: B023  # called at once, in the loop
            gives(lambda: row[5]),  # noqa: B023  # called at once, in the loop
        )
        for row in links(made)
        if gives(lambda: row[0] == start)  # noqa: B023  # called at once, in the loop
    ]


@pytest.mark.parametrize(("wanted", "other"), PAIRS)
def test_a_target_is_found_by_its_whole_key(wanted: str, other: str) -> None:
    seek, _, _ = seek_of("sample.seek", wanted)
    far, far_near, _ = seek_of("sample.far", other, revision=1)
    mine, theirs = spot_of(wanted), spot_of(other, 2)
    made = graph((seek, far, mine, theirs))
    got = gives(lambda: ends_of(made, "sample.seek")[0][0])
    same = gives(lambda: got == wanted)
    assert same
    got = gives(lambda: ends_of(made, "sample.far")[0][0])
    same = gives(lambda: got == other)
    assert same
    got = [
        one.start
        for one in gives(made.pointing_to, mine)
        if gives(lambda: one.by == "near")  # noqa: B023  # called at once, in the loop
    ]
    want = [seek]
    same = gives(lambda: got == want)
    assert same
    got = [
        one.start
        for one in gives(made.pointing_to, theirs)
        if gives(lambda: one.by == "near")  # noqa: B023  # called at once, in the loop
    ]
    want = [far]
    same = gives(lambda: got == want)
    assert same
    missing = told("sample.seek.near", f"must have its target {wanted}")
    assert refused((seek, theirs)) == missing
    assert refused((seek, theirs), absent=(module_of(other),)) == missing
    # A way back and a tree of the one say nothing of the other, though its revision
    # is another one.
    back = new_way(theirs, "seeks", far, by=far_near)
    tree = new_tree(mine, by=vars(mine.record)["up"])
    made = graph((seek, far, mine, theirs), (back, tree))
    got = gives(lambda: ends_of(made, "sample.far")[0][3])
    same = gives(lambda: got == "sample.seeks")
    assert same
    got = gives(lambda: ends_of(made, "sample.seek")[0][3])
    same = gives(lambda: got == "")
    assert same
    got = gives(lambda: ends_of(made, wanted)[0][1])
    want = Bond.PARENT
    assert got is want
    got = gives(lambda: ends_of(made, other)[0][1])
    want = Bond.LINK
    assert got is want
    # What isn't there, while the key that is alike is.
    gone = told(other, "must be in the registry")
    up = new_tree(theirs, by=vars(theirs.record)["up"])
    assert refused((seek, mine), (up,)) == gone
    alias = new_define(other, 1, mine.record).doctype
    alone = graph((seek, mine))
    got = said(alone.pointing_to, alias)
    want = told(other, "must be in the registry")
    same = gives(lambda: got == want)
    assert same
    got = gives(alone.pointing_to, mine)
    assert got


@pytest.mark.parametrize(("wanted", "other"), PAIRS)
def test_an_absent_key_takes_only_what_is_said_of_it(wanted: str, other: str) -> None:
    seek, near, _ = seek_of("sample.seek", wanted, Point())
    far, far_near, _ = seek_of("sample.far", other, Other())
    backs = (
        new_way(new_define(wanted, 1, Point()).doctype, "seeks", seek, by=near),
        new_way(new_define(other, 2, Other()).doctype, "fars", far, by=far_near),
    )
    for given in (backs, backs[::-1]):
        absent = tuple({module_of(wanted), module_of(other)})
        made = graph((seek, far), given, absent)
        rows = {(row[0], row[2]): row[3] for row in inactive(made)}
        assert rows == {
            ("sample.far", other): "sample.fars",
            ("sample.seek", wanted): "sample.seeks",
        }
    # Another class for the one is told under its own key, whatever the other says.
    wrong = new_way(new_define(wanted, 1, Other()).doctype, "seeks", seek, by=near)
    assert refused((seek, far), (wrong, backs[1]), absent) == told(
        wanted,
        lowest(f"{wanted}.sample.seeks", "sample.seek.near"),
    )
    # Both wrong: the lower key's claimants are named, not those of the other.
    both = (
        wrong,
        new_way(new_define(other, 1, Point()).doctype, "fars", far, by=far_near),
    )
    told_of = {
        wanted: lowest(f"{wanted}.sample.seeks", "sample.seek.near"),
        other: lowest(f"{other}.sample.fars", "sample.far.near"),
    }
    low = min(wanted, other)
    for turn in (1, -1):
        assert refused((seek, far), both[::turn], absent) == told(low, told_of[low])


@pytest.mark.parametrize(("wanted", "other"), PAIRS)
def test_a_source_is_known_by_its_whole_key(wanted: str, other: str) -> None:
    mine, my_near, my_up, my_of = row_of(wanted)
    theirs, _, _, _ = row_of(other, revision=2)
    home = spot_of("sample.home")
    point = spot_of("measure.point")
    at = vars(mine.record)["at"]
    there = (mine, theirs, home, point)
    for kinds, absent in ((there, ()), ((mine, theirs, home), ("measure",))):
        given = (new_way(point, "seeks", mine, by=my_near),)
        tree = new_tree(mine, by=my_up)
        owned = new_owned(mine, by=my_of, order=at)
        made = graph(kinds, (*given, tree), absent)
        backs = {
            (gives(lambda: row[0]), gives(lambda: row[1])): gives(lambda: row[5])  # noqa: B023  # called at once, in the loop
            for row in links(made)
        }
        backs |= {
            (gives(lambda: row[0]), gives(lambda: row[1])): gives(lambda: row[3])  # noqa: B023  # called at once, in the loop
            for row in inactive(made)
        }
        assert backs[wanted, "near"] == f"{module_of(wanted)}.seeks"
        assert backs[other, "near"] == ""
        bonds = {
            (gives(lambda: row[0]), gives(lambda: row[1])): gives(lambda: row[3])  # noqa: B023  # called at once, in the loop
            for row in links(made)
        }
        assert (bonds[wanted, "up"], bonds[other, "up"]) == (Bond.PARENT, Bond.LINK)
        made = graph(kinds, (owned,), absent)
        owners = {
            (gives(lambda: row[0]), gives(lambda: row[1])): (  # noqa: B023  # called at once, in the loop
                gives(lambda: row[3]),  # noqa: B023  # called at once, in the loop
                gives(lambda: row[4]),  # noqa: B023  # called at once, in the loop
            )
            for row in links(made)
        }
        assert owners[wanted, "of"] == (Bond.OWNER, "at")
        assert owners[other, "of"] == (Bond.LINK, "")
    # The source is gone and the one that is alike is there.
    place = f"measure.point.{module_of(wanted)}.seeks"
    lost = told(place, f"must have both ends, and {wanted} isn't there")
    given = (new_way(point, "seeks", mine, by=my_near),)
    assert refused((theirs, home, point), given) == lost
    assert refused((theirs, home), given, ("measure",)) == told(
        place, f"must have both ends, and {min('measure.point', wanted)} isn't there"
    )
    gone = told(wanted, "must be in the registry")
    assert refused((theirs, home, point), (new_tree(mine, by=my_up),)) == gone


@pytest.mark.parametrize(("lower", "higher"), [("seek", "seeker"), ("Seek", "seek")])
def test_of_two_keys_that_are_alike_the_lower_is_told(lower: str, higher: str) -> None:
    point = spot_of("crm.point")
    seeks = [seek_of(f"sample.{name}", "crm.point") for name in (lower, higher)]
    kinds = tuple(one[0] for one in seeks)
    trees = tuple(new_tree(one[0], by=one[2]) for one in seeks)
    ways = tuple(
        new_way(point, name, one[0], by=one[1])
        for name, one in zip(("ones", "twos"), seeks, strict=True)
    )
    stale_ones = tuple(
        new_tree(again[0], by=again[2])
        for again in (
            seek_of(f"sample.{name}", "crm.point", revision=2)
            for name in (higher, lower)
        )
    )
    first = f"sample.{lower}"
    for turn in (1, -1):
        assert refused((point,), trees[::turn], ("crm",)) == told(
            first, "must be in the registry"
        )
        assert refused((*kinds, point), stale_ones[::turn]) == told(
            first,
            f"must be described in revision 1, not 2, as {first}.up says",
        )
    other_classes = tuple(
        new_tree(again[0], by=again[2])
        for again in (
            seek_of(f"sample.{name}", "crm.point") for name in (higher, lower)
        )
    )
    for turn in (1, -1):
        assert refused((*kinds, point), other_classes[::turn]) == told(
            first,
            "must be described with the class that is in the registry, "
            f"unlike {first}.up",
        )
    spots = (spot_of(f"crm.{lower}"), spot_of(f"crm.{higher}"))
    for turn in (1, -1):
        dangling = tuple(
            new_way(spot, "seeks", one, by=by)
            for spot, (one, by, _) in zip(
                spots,
                (
                    seek_of(name, gives(lambda: spot.key))  # noqa: B023  # called at once, in the loop
                    for name, spot in zip(("sample.a", "sample.b"), spots, strict=True)
                ),
                strict=True,
            )
        )
        assert refused((point,), dangling[::turn]) == told(
            f"crm.{lower}.sample.seeks",
            f"must have both ends, and crm.{lower} isn't there",
        )
    assert graph((*kinds, point), ways)


@cache
def Fours() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Fours(Record):
            """Four links whose names are alike."""

            __qualname__ = "Fours"

            near: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )
            nearest: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )
            ear: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )
            Near: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )
            part: Declared[Ref[Record]] = field(Link("sample.home", Ref[Record]))
            parts: Declared[Ref[Record]] = field(Link("sample.home", Ref[Record]))
            art: Declared[Ref[Record]] = field(Link("sample.home", Ref[Record]))
            Part: Declared[Ref[Record]] = field(Link("sample.home", Ref[Record]))
            anear: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )
            apart: Declared[Ref[Record]] = field(Link("sample.home", Ref[Record]))
            gown: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.fours", Ref[Record])), default=None
            )
            Own: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.fours", Ref[Record])), default=None
            )
            own: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.fours", Ref[Record])), default=None
            )
            owner: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.fours", Ref[Record])), default=None
            )
            at: Declared[int] = field(IntegerField())

        return Fours

    return gives(build)


@pytest.mark.parametrize("chosen", ["near", "nearest", "ear", "Near", "anear"])
def test_a_way_back_is_of_the_link_with_that_whole_name(chosen: str) -> None:
    four = new_define("sample.fours", 1, Fours()).doctype
    home, point = spot_of("sample.home"), spot_of("crm.point")
    back = new_way(point, "fours", four, by=vars(Fours())[chosen])
    for kinds, absent in (((four, home, point), ()), ((four, home), ("crm",))):
        made = graph(kinds, (back,), absent)
        rows = {
            gives(lambda: row[1]): gives(lambda: row[5])  # noqa: B023  # called at once, in the loop
            for row in links(made)
            if gives(lambda: row[0] == "sample.fours")  # noqa: B023  # called at once, in the loop
        }
        rows |= {gives(lambda: row[1]): gives(lambda: row[3]) for row in inactive(made)}  # noqa: B023  # called at once, in the loop
        assert [name for name in rows if rows[name]] == [chosen]


@pytest.mark.parametrize("chosen", ["part", "parts", "art", "Part", "apart"])
def test_a_row_is_owned_by_the_link_with_that_whole_name(chosen: str) -> None:
    four = new_define("sample.fours", 1, Fours()).doctype
    home, point = spot_of("sample.home"), spot_of("crm.point")
    owned = new_owned(four, by=vars(Fours())[chosen], order=Fours().at)
    made = graph((four, home, point), (owned,))
    bonds = {
        gives(lambda: row[1]): (gives(lambda: row[3]), gives(lambda: row[4]))  # noqa: B023  # called at once, in the loop
        for row in links(made)
    }
    assert [name for name in bonds if bonds[name] != (Bond.LINK, "")] == [chosen]
    assert bonds[chosen] == (Bond.OWNER, "at")


@pytest.mark.parametrize("chosen", ["own", "owner", "gown", "Own"])
def test_a_tree_is_of_the_link_with_that_whole_name(chosen: str) -> None:
    four = new_define("sample.fours", 1, Fours()).doctype
    home, point = spot_of("sample.home"), spot_of("crm.point")
    made = graph((four, home, point), (new_tree(four, by=vars(Fours())[chosen]),))
    bonds = {gives(lambda: row[1]): gives(lambda: row[3]) for row in links(made)}  # noqa: B023  # called at once, in the loop
    assert [name for name in bonds if bonds[name] is Bond.PARENT] == [chosen]


@cache
def Noted() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Noted(Record):
            """Two fields whose names are alike."""

            __qualname__ = "Noted"

            note: Declared[int] = field(IntegerField(), default=1)
            notes: Declared[int] = field(IntegerField(), default=1)

        return Noted

    return gives(build)


@cache
def Noting() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Noting(Record):
            __qualname__ = "Noting"
            notes: Declared[int] = field(IntegerField(), default=1)

        return Noting

    return gives(build)


@cache
def Bare() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Bare(Record):
            __qualname__ = "Bare"
            at: Declared[int] = field(IntegerField())

        return Bare

    return gives(build)


def noted_with(added: type[Record]) -> tuple[AnyDocType, AnyDocType]:
    """``sample.noted`` plain, and with what ``alpha`` adds to it."""

    def build() -> tuple[AnyDocType, AnyDocType]:
        more = schema_of(Bare()).extended("alpha", schema_of(added))
        plain = new_define("sample.noted", 1, Bare()).doctype
        return plain, new_define("sample.noted", 1, Bare(), schema=more).doctype

    return gives(build)


def test_a_way_back_is_a_field_only_by_its_whole_name() -> None:
    seek, near, _ = seek_of("alpha.seek", "sample.noted")
    plain, noted = noted_with(Noting())
    for name in ("note", "notess", "otes", "Notes", "snotes"):
        assert graph((seek, noted), (new_way(plain, name, seek, by=near),))
    field_too = "must not be a field too"
    assert refused((seek, noted), (new_way(plain, "notes", seek, by=near),)) == told(
        "sample.noted.alpha.notes", field_too
    )
    plain, both = noted_with(Noted())
    other, other_near, _ = seek_of("alpha.other", "sample.noted")
    ways = (
        new_way(plain, "notes", seek, by=near),
        new_way(plain, "note", other, by=other_near),
    )
    for turn in (1, -1):
        assert refused((seek, other, both), ways[::turn]) == told(
            "sample.noted.alpha.note", field_too
        )


@cache
def Mixed() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Mixed(Record):
            """Two links of one target, the longer name first."""

            __qualname__ = "Mixed"

            nearest: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])), default=None
            )
            near: Declared[Ref[Other()] | None] = field(
                Nullable(Link("measure.point", Ref[Other()])), default=None
            )

        return Mixed

    return gives(build)


def test_of_two_claimants_that_are_alike_the_lower_is_named_first() -> None:
    mixed = new_define("sample.mixed", 1, Mixed()).doctype
    assert refused((mixed,), absent=("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of sample.mixed.near"
        " and sample.mixed.nearest",
    )


@cache
def Plainly() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Plainly(Record):
            __qualname__ = "Plainly"
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.plainly", Ref[Record])), default=None
            )

        return Plainly

    return gives(build)


def spot_in(key: str, revision: int = 1) -> tuple[AnyDocType, AnyDocType]:
    """A DocType with a link to itself: plain, and with a field that ``alpha`` adds."""

    def build() -> tuple[AnyDocType, AnyDocType]:
        class Spot(Record):
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link(key, Ref[Record])), default=None
            )

        more = schema_of(Spot).extended("alpha", schema_of(Noting()))
        return (
            new_define(key, revision, Spot).doctype,
            new_define(key, revision, Spot, schema=more).doctype,
        )

    return gives(build)


def up_tree(doctype: AnyDocType) -> Structure:
    return new_tree(doctype, by=vars(doctype.record)["up"])


@pytest.mark.parametrize(("wanted", "other"), PAIRS)
def test_of_two_keys_each_is_judged_by_its_own(wanted: str, other: str) -> None:
    (mine, more), (theirs, _) = spot_in(wanted), spot_in(other, 2)
    both = (more, theirs)
    low = min(wanted, other)
    # A revision, and a class: told of the key that has the fault, with its numbers.
    for key, number, told_as in ((wanted, 1, 3), (other, 2, 4)):
        stale_one = up_tree(gives(lambda: spot_in(key, told_as)[0]))  # noqa: B023  # called at once, in the loop
        rule = (
            f"must be described in revision {gives(lambda: number)}, not {told_as}, "  # noqa: B023  # called at once, in the loop
            f"as {key}.up says"
        )
        right = up_tree(theirs if key == wanted else mine)
        assert refused(both, (stale_one, right)) == told(key, rule)
        wrong_class = up_tree(gives(lambda: spot_in(key, number)[0]))  # noqa: B023  # called at once, in the loop
        rule = (
            f"must be described with the class that is in the registry, unlike {key}.up"
        )
        assert refused(both, (wrong_class, right)) == told(key, rule)
    stale_both = (
        up_tree(gives(lambda: spot_in(wanted, 3)[0])),
        up_tree(gives(lambda: spot_in(other, 4)[0])),
    )
    classes = (
        up_tree(gives(lambda: spot_in(wanted)[0])),
        up_tree(gives(lambda: spot_in(other, 2)[0])),
    )
    numbers = "1, not 3" if low == wanted else "2, not 4"
    for turn in (1, -1):
        got = refused(both, gives(lambda: stale_both[::turn]))  # noqa: B023  # called at once, in the loop
        want = told(low, f"must be described in revision {numbers}, as {low}.up says")
        assert got == want
        got = refused(both, gives(lambda: classes[::turn]))  # noqa: B023  # called at once, in the loop
        want = told(
            low,
            "must be described with the class that is in the registry, "
            f"unlike {low}.up",
        )
        assert got == want
    # A field of the one is none of the other.
    seek, near, _ = seek_of("alpha.seek", wanted)
    far, far_near, _ = seek_of("alpha.far", other)
    assert graph((seek, far, *both), (new_way(theirs, "notes", far, by=far_near),))
    assert refused((seek, far, *both), (new_way(mine, "notes", seek, by=near),)) == (
        told(f"{wanted}.alpha.notes", "must not be a field too")
    )
    # A way back by a newer source that the registry's doesn't carry.
    here, _, _ = seek_of("sample.seek", wanted)
    newer, newer_near, _ = seek_of("sample.seek", other, revision=2)
    ahead = new_way(gives(lambda: spot_in(other)[0]), "seeks", newer, by=newer_near)
    gone = told(
        f"{other}.sample.seeks", f"must have both ends, and {other} isn't there"
    )
    assert refused((here, mine), (ahead,)) == gone
    if module_of(wanted) == module_of(other):
        return
    assert refused((here, mine), (ahead,), (module_of(other),)) == gone
    # What is said of a key that is absent, while one that is alike is there.
    far, far_near, _ = seek_of("sample.far", other, Point())
    farer, farer_near, _ = seek_of("sample.farer", other)
    absent = (module_of(other),)
    ways = tuple(
        new_way(new_define(other, number, Point()).doctype, name, source, by=by)
        for number, name, source, by in (
            (1, "ones", far, far_near),
            (5, "fives", farer, farer_near),
        )
    )
    kinds = (far, farer, more)
    assert refused(kinds, (*ways, up_tree(mine)), absent) == told(
        other,
        f"must be described in one revision, not 1, as {other}.sample.ones says, "
        f"and 5, as {other}.sample.fives says",
    )
    assert graph(kinds, ways[:1], absent)
    odd = new_way(new_define(other, 1, Other()).doctype, "ones", far, by=far_near)
    assert refused(kinds, (odd, up_tree(mine)), absent) == told(
        other,
        lowest(f"{other}.sample.ones", "sample.far.near"),
    )
    # Two class faults in other words, of which the lower key's is told.
    lower = (
        told(
            wanted,
            "must be described with the class that is in the registry, "
            f"unlike {wanted}.up",
        )
        if wanted < other
        else told(other, lowest(f"{other}.sample.ones", "sample.far.near"))
    )
    wrong_here = up_tree(gives(lambda: spot_in(wanted)[0]))
    assert refused(kinds, (odd, wrong_here), absent) == lower


@cache
def Cased() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Cased(Record):
            __qualname__ = "Cased"
            near: Declared[Ref[Point()] | None] = field(
                Nullable(Link("measure.point", Ref[Point()])), default=None
            )
            Near: Declared[Ref[Other()] | None] = field(
                Nullable(Link("measure.point", Ref[Other()])), default=None
            )

        return Cased

    return gives(build)


@cache
def Capital() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Capital(Record):
            __qualname__ = "Capital"
            note: Declared[int] = field(IntegerField(), default=1)
            Note: Declared[int] = field(IntegerField(), default=1)

        return Capital

    return gives(build)


def test_case_decides_which_of_two_is_told_first() -> None:
    cased = new_define("sample.cased", 1, Cased()).doctype
    assert refused((cased,), absent=("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of sample.cased.Near"
        " and sample.cased.near",
    )
    plain, both = noted_with(Capital())
    seek, near, _ = seek_of("alpha.seek", "sample.noted")
    other, other_near, _ = seek_of("alpha.other", "sample.noted")
    ways = (
        new_way(plain, "note", seek, by=near),
        new_way(plain, "Note", other, by=other_near),
    )
    for turn in (1, -1):
        assert refused((seek, other, both), ways[::turn]) == told(
            "sample.noted.alpha.Note", "must not be a field too"
        )
    # A plain name is no field, though an added field ends with it.
    plain, more = noted_with(Noting())
    seek, near, _ = seek_of("sample.seek", "sample.noted")
    assert graph((seek, more), (new_way(plain, "notes", seek, by=near),))


# Quoted names: the module and the name of the class, both whole.


@cache
def Asks() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Asks(Record):
            """Means the ``Point`` at the top of this module."""

            __qualname__ = "Asks"

            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return Asks

    return gives(build)


def renamed(name: str, module: str) -> type[Record]:
    """A record that says in its class statement where it stands."""

    def build() -> type[Record]:
        class Made(Record):
            __module__ = module
            __qualname__ = name
            at: Declared[int] = field(IntegerField())

        return Made

    return gives(build)


@pytest.mark.parametrize(
    ("name", "module"),
    [
        ("Points", __name__),
        ("Poin", __name__),
        ("oint", __name__),
        ("point", __name__),
        ("Point", __name__ + "x"),
        ("Point", __name__[:-1]),
        ("APoint", __name__),
        ("Point", "a" + __name__),
        ("Point", __name__[1:]),
        ("Point", __name__.upper()),
    ],
)
def test_a_quoted_name_means_the_whole_name(name: str, module: str) -> None:
    asks = new_define("sample.asks", 1, Asks()).doctype
    near = new_define("measure.point", 1, renamed(name, module)).doctype
    wrong = told("sample.asks.near", "must be written as the class of measure.point")
    assert refused((asks, near)) == wrong
    back = new_way(near, "asks", asks, by=Asks().near)
    assert refused((asks,), (back,), ("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of measure.point.sample.asks"
        " and sample.asks.near",
    )
    # Beside the one that is meant, a record whose names are alike is no second one.
    point = new_define("measure.point", 1, Point()).doctype
    alike = new_define("survey.point", 1, renamed(name, module)).doctype
    got = [gives(lambda: row[2]) for row in links(graph((asks, point, alike)))]  # noqa: B023  # called at once, in the loop
    want = ["measure.point"]
    assert got == want


# Each quotes a name that begins or ends like its own.


@cache
def APoint() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class APoint(Record):
            __qualname__ = "APoint"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return APoint

    return gives(build)


@cache
def Points() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Points(Record):
            __qualname__ = "Points"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return Points

    return gives(build)


@cache
def Poin() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Poin(Record):
            __qualname__ = "Poin"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return Poin

    return gives(build)


@cache
def oint() -> type[Record]:
    def build() -> type[Record]:
        class oint(Record):  # noqa: N801  # the name is the case
            __qualname__ = "oint"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return oint

    return gives(build)


@cache
def point() -> type[Record]:
    def build() -> type[Record]:
        class point(Record):  # noqa: N801  # the name is the case
            __qualname__ = "point"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return point

    return gives(build)


@pytest.mark.parametrize("asking", [Points, Poin, oint, point, APoint])
def test_a_quoted_name_is_the_record_itself_only_as_a_whole(
    asking: Callable[[], type[Record]],
) -> None:
    asking = asking()
    asks = new_define("sample.asks", 1, asking).doctype
    meant = new_define("measure.point", 1, Point()).doctype
    got = [gives(lambda: row[2]) for row in links(graph((asks, meant)))]  # noqa: B023  # called at once, in the loop
    want = ["measure.point"]
    assert got == want


@cache
def WithNear() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class WithNear(Record):
            __qualname__ = "WithNear"
            near: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )

        return WithNear

    return gives(build)


@cache
def WithNearest() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class WithNearest(Record):
            __qualname__ = "WithNearest"
            nearest: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )

        return WithNearest

    return gives(build)


@cache
def WithAnear() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class WithAnear(Record):
            __qualname__ = "WithAnear"
            anear: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )

        return WithAnear

    return gives(build)


@cache
def WithUpper() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class WithUpper(Record):
            __qualname__ = "WithUpper"
            Near: Declared[Ref[Record] | None] = field(
                Nullable(Link("crm.point", Ref[Record])), default=None
            )

        return WithUpper

    return gives(build)


@cache
def LINKED() -> object:  # noqa: N802  # the name it has
    def build() -> object:
        return {
            "near": WithNear(),
            "nearest": WithNearest(),
            "anear": WithAnear(),
            "Near": WithUpper(),
        }

    return gives(build)


@pytest.mark.parametrize(
    ("linked", "other"), list(permutations(("near", "nearest", "anear", "Near"), 2))
)
def test_a_way_back_is_carried_only_by_the_link_with_its_whole_name(
    linked: str, other: str
) -> None:
    here = new_define("sample.seek", 1, LINKED()[linked]).doctype
    newer = new_define("sample.seek", 2, LINKED()[other]).doctype
    way = new_way(spot_of("crm.point"), "seeks", newer, by=vars(LINKED()[other])[other])
    assert refused((here,), (way,), ("crm",)) == told(
        "crm.point.sample.seeks", "must have both ends, and crm.point isn't there"
    )


@pytest.mark.parametrize(
    ("source", "alike"),
    list(
        permutations(("sample.seek", "sample.seeker", "asample.seek", "Sample.seek"), 2)
    ),
)
def test_a_way_back_is_carried_only_by_its_own_source(source: str, alike: str) -> None:
    here = new_define(source, 1, renamed("Plain", __name__)).doctype
    newer = new_define(source, 2, WithNear()).doctype
    way = new_way(spot_of("crm.point"), "seeks", newer, by=WithNear().near)
    seeker = gives(lambda: seek_of(alike, "crm.point")[0])
    owner = module_of(source)
    assert refused((here, seeker), (way,), ("crm",)) == told(
        f"crm.point.{owner}.seeks", "must have both ends, and crm.point isn't there"
    )


@cache
def AsksLower() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class AsksLower(Record):
            __qualname__ = "AsksLower"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )
            far: Declared[Ref["point"] | None] = field(
                Nullable(Link("measure.point", Ref["point"])), default=None
            )

        return AsksLower

    return gives(build)


@cache
def AsksShorter() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class AsksShorter(Record):
            __qualname__ = "AsksShorter"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )
            far: Declared[Ref["oint"] | None] = field(
                Nullable(Link("measure.point", Ref["oint"])), default=None
            )

        return AsksShorter

    return gives(build)


@cache
def AsksLonger() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class AsksLonger(Record):
            __qualname__ = "AsksLonger"
            near: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )
            far: Declared[Ref["Points"] | None] = field(
                Nullable(Link("measure.point", Ref["Points"])), default=None
            )

        return AsksLonger

    return gives(build)


@pytest.mark.parametrize("asking", [AsksLower, AsksShorter, AsksLonger])
def test_two_quoted_names_that_are_alike_are_two_classes(
    asking: Callable[[], type[Record]],
) -> None:
    asking = asking()
    asks = new_define("sample.asks", 1, asking).doctype
    assert refused((asks,), absent=("measure",)) == told(
        "measure.point",
        "must be described with one class, not those of sample.asks.far"
        " and sample.asks.near",
    )


# A class is itself, not its name: two that say the same of themselves are two.


def one_link_to_measure(written: type[Record]) -> tuple[AnyDocType, object]:
    def build() -> tuple[AnyDocType, object]:
        class Near(Record):
            near: Declared[Ref[written] | None] = field(
                Nullable(Link("measure.point", Ref[written])), default=None
            )

        return new_define("sample.near", 1, Near).doctype, Near.near

    return gives(build)


@pytest.mark.parametrize("name", ["Twin", "Record"])
def test_two_classes_of_one_name_are_two_classes(name: str) -> None:
    mine, other = renamed(name, __name__), renamed(name, __name__)
    near, by = one_link_to_measure(mine)
    meant = new_define("measure.point", 1, mine).doctype
    twin = new_define("measure.point", 1, other).doctype
    got = [gives(lambda: row[2]) for row in links(graph((near, meant)))]  # noqa: B023  # called at once, in the loop
    want = ["measure.point"]
    assert got == want
    wrong = told("sample.near.near", "must be written as the class of measure.point")
    assert refused((near, twin)) == wrong
    assert refused((near,), (new_way(twin, "nears", near, by=by),), ("measure",)) == (
        told(
            "measure.point",
            lowest("measure.point.sample.nears", "sample.near.near"),
        )
    )
    made = graph((near, meant))
    got = said(made.pointing_to, twin)
    want = told("measure.point", "must be in the registry")
    assert got == want


AnyRecord = Record


def called_record() -> type[AnyRecord]:
    """A record of an application that is called ``Record`` itself."""

    def build() -> type[AnyRecord]:
        class Record(AnyRecord):
            at: Declared[int] = field(IntegerField())

        return Record

    return gives(build)


def test_a_record_that_is_called_record_is_not_any_record() -> None:
    near, by = one_link_to_measure(called_record())
    point = new_define("measure.point", 1, Point()).doctype
    assert refused((near, point)) == told(
        "sample.near.near", "must be written as the class of measure.point"
    )
    assert refused((near,), (new_way(point, "nears", near, by=by),), ("measure",)) == (
        told(
            "measure.point",
            lowest("measure.point.sample.nears", "sample.near.near"),
        )
    )


# Two classes that say the same of themselves, at each place where classes are compared.


def test_a_twin_of_the_class_that_a_link_is_written_with_is_refused() -> None:
    old, new = renamed("Hub", __name__), renamed("Hub", __name__)

    def classes() -> type:
        def build() -> type:
            class Spoke(Record):
                hub: Declared[Ref[old] | None] = field(
                    Nullable(Link("sample.hub", Ref[old])), default=None
                )

            return Spoke

        return gives(build)

    Spoke = classes()  # noqa: N806  # the names the records have

    spoke = new_define("sample.spoke", 1, Spoke).doctype
    hub = new_define("sample.hub", 1, new).doctype
    assert refused((spoke, hub)) == told(
        "sample.spoke.hub", "must be written as the class of sample.hub"
    )


def test_a_twin_of_the_class_in_the_registry_describes_nothing() -> None:
    mine, other = renamed("Twin", __name__), renamed("Twin", __name__)
    point = new_define("measure.point", 1, mine).doctype
    twin = new_define("measure.point", 1, other).doctype
    near, by = one_link_to_measure(mine)
    rule = "must be described with the class that is in the registry"
    about_point = new_way(twin, "nears", near, by=by)
    assert refused((near, point), (about_point,)) == told(
        "measure.point", f"{rule}, unlike measure.point.sample.nears"
    )
    # The source of a way back, a tree and an owned row.
    first, second = (
        seek_of("sample.seek", "sample.home"),
        seek_of("sample.seek", "sample.home"),
    )
    home = spot_of("sample.home")
    here = (gives(lambda: first[0]), home)
    for given, place in (
        (
            new_way(
                home, "seeks", gives(lambda: second[0]), by=gives(lambda: second[1])
            ),
            "sample.home.seeks",
        ),
        (
            new_tree(gives(lambda: second[0]), by=gives(lambda: second[2])),
            "sample.seek.up",
        ),
    ):
        want = told("sample.seek", f"{rule}, unlike {place}")
        assert refused(here, (given,)) == want
    rows = [row_of("sample.row") for _ in range(2)]
    measure = spot_of("measure.point")
    meant = spot_of("sample.home")
    owned = new_owned(rows[1][0], by=rows[1][3], order=vars(rows[1][0].record)["at"])
    assert refused((rows[0][0], meant, measure), (owned,)) == told(
        "sample.row", f"{rule}, unlike sample.row.of"
    )


def test_a_class_that_says_it_equals_any_other_describes_nothing() -> None:
    mine = renamed("Twin", __name__)

    def every(_one: type, _other: object) -> bool:
        return True

    def build() -> type[Record]:
        alike = type("Alike", (type(Record),), {"__eq__": every, "__hash__": id})

        class Twin(Record, metaclass=alike):
            at: Declared[int] = field(IntegerField())

        return Twin

    point = new_define("measure.point", 1, mine).doctype
    other = new_define("measure.point", 1, gives(build)).doctype
    near, by = one_link_to_measure(mine)
    about_point = new_way(other, "nears", near, by=by)
    rule = "must be described with the class that is in the registry"
    assert refused((near, point), (about_point,)) == told(
        "measure.point", f"{rule}, unlike measure.point.sample.nears"
    )


def test_twins_are_two_claimants_of_an_absent_key() -> None:
    old, new = renamed("Twin", __name__), renamed("Twin", __name__)

    def classes() -> type:
        def build() -> type:
            class Both(Record):
                near: Declared[Ref[old] | None] = field(
                    Nullable(Link("measure.point", Ref[old])), default=None
                )
                far: Declared[Ref[new] | None] = field(
                    Nullable(Link("measure.point", Ref[new])), default=None
                )

            return Both

        return gives(build)

    Both = classes()  # noqa: N806  # the names the records have

    both = new_define("sample.both", 1, Both).doctype
    assert refused((both,), absent=("measure",)) == told(
        "measure.point", lowest("sample.both.far", "sample.both.near")
    )
    # Two ways back, one about each twin, and links that say nothing of a class.
    seek, near, _ = seek_of("sample.seek", "measure.point")
    far, far_near, _ = seek_of("sample.far", "measure.point")
    ways = tuple(
        new_way(new_define("measure.point", 1, cls).doctype, name, source, by=by)
        for cls, name, source, by in (
            (old, "ones", seek, near),
            (new, "twos", far, far_near),
        )
    )
    assert refused((seek, far), ways, ("measure",)) == told(
        "measure.point",
        lowest("measure.point.sample.ones", "measure.point.sample.twos"),
    )


@pytest.mark.parametrize(
    "written",
    [" b ", "b ", " b", "\tb", "b\t", "b\n", "\nb", "b\u200b", "\uff42", "b\x00"],
)
def test_a_name_that_may_be_absent_is_taken_as_it_is_written(written: str) -> None:
    seek, _, _ = seek_of("sample.seek", "b.point")
    assert graph((seek,), absent=("b",))
    assert refused((seek,), absent=(written,)) == told(
        "may_be_absent", "must be a frozen set of names"
    )
    assert refused((seek,), absent=("b", written)) == told(
        "may_be_absent", "must be a frozen set of names"
    )


# Ways back by an older source, whose links go to a key that is missing.


@pytest.mark.parametrize(("missing", "installed"), PAIRS)
def test_what_an_older_source_says_of_a_missing_key_is_judged_under_that_key(
    missing: str, installed: str
) -> None:
    def sought(target: str, revision: int) -> tuple[AnyDocType, object, object]:
        def classes() -> type:
            def build() -> type:
                class Older(Record):
                    x: Declared[Ref[Record] | None] = field(
                        Nullable(Link(target, Ref[Record])), default=None
                    )
                    y: Declared[Ref[Record] | None] = field(
                        Nullable(Link(target, Ref[Record])), default=None
                    )

                return Older

            return gives(build)

        Older = classes()  # noqa: N806  # the names the records have

        made = new_define("zz.s", revision, Older).doctype
        return made, Older.x, Older.y

    newer, older = sought("q.q", 2), sought(missing, 1)
    other = spot_of(installed, 3)
    point = renamed("Point", __name__)
    ways = tuple(
        new_way(
            new_define(missing, number, point).doctype,
            name,
            gives(lambda: older[0]),
            by=by,
        )
        for number, name, by in (
            (1, "xs", gives(lambda: older[1])),
            (2, "ys", gives(lambda: older[2])),
        )
    )
    said_of = told(
        missing,
        f"must be described in one revision, not 1, as {missing}.zz.xs says, "
        f"and 2, as {missing}.zz.ys says",
    )
    for given in (ways, ways[::-1]):
        got = refused((gives(lambda: newer[0]), other), given, ("q",))
        assert got == said_of


# A class that is only called as another is none of it.


def test_what_is_only_called_a_frozen_set_is_none() -> None:
    def classes() -> type:
        def build() -> type:
            class Mine(frozenset[str]):
                pass

            return Mine

        return gives(build)

    Mine = classes()  # noqa: N806  # the names the records have

    Mine.__name__ = Mine.__qualname__ = "frozenset"
    got = said(Graph, registry(), (), Mine())
    want = told("may_be_absent", "must be a frozen set of names")
    assert got == want


def test_what_is_only_called_a_registry_is_none() -> None:
    def classes() -> type:
        def build() -> type:
            class Registry:
                owners: tuple[object, ...] = ()

            return Registry

        return gives(build)

    Registry = classes()  # noqa: N806  # the names the records have

    got = said(Graph, gives(Registry))
    want = told("registry", "must be a Registry")
    assert got == want


# Asking a graph that has no links: the DocType is judged all the same.


@pytest.mark.parametrize("held", ["nothing", "a DocType", "an inactive link"])
def test_a_graph_without_links_judges_what_it_is_asked(held: str) -> None:
    def classes() -> type:
        def build() -> type:
            class Waiting(Record):
                up: Declared[Ref[Record] | None] = field(
                    Nullable(Link("absent.point", Ref[Record])), default=None
                )

            return Waiting

        return gives(build)

    Waiting = classes()  # noqa: N806  # the names the records have

    lone = new_define("sample.lone", 1, Point()).doctype
    waiting = new_define("sample.waiting", 1, Waiting).doctype
    here = {"nothing": (), "a DocType": (lone,), "an inactive link": (waiting,)}[held]
    made = graph(here, absent=("absent",))
    got = gives(lambda: made.links)
    same = gives(lambda: got == ())
    assert same
    foreign = new_define("sample.foreign", 1, Point()).doctype
    rule = "must be in the registry"
    got = said(made.pointing_to, foreign)
    want = told("sample.foreign", rule)
    same = gives(lambda: got == want)
    assert same
    got = said(made.pointing_to, "sample.lone")
    want = told("doctype", "must be a DocType")
    same = gives(lambda: got == want)
    assert same
    for one in here:
        got = gives(made.pointing_to, one)
        same = gives(lambda: got == ())  # noqa: B023  # called at once, in the loop
        assert same
        later = new_define(gives(lambda: one.key), one.revision + 1, one.record).doctype  # noqa: B023  # called at once, in the loop
        other = new_define(gives(lambda: one.key), one.revision, Bare()).doctype  # noqa: B023  # called at once, in the loop
        for wrong in (later, other):
            got = said(made.pointing_to, wrong)
            want = told(gives(lambda: one.key), rule)  # noqa: B023  # called at once, in the loop
            same = gives(lambda: got == want)  # noqa: B023  # called at once, in the loop
            assert same


def test_a_namesake_of_an_asked_class_is_none_of_it() -> None:
    got = said(Graph, namesake(Registry))
    want = told("registry", "must be a Registry")
    assert got == want
    got = said(Graph, registry(), (), namesake(frozenset))
    want = told("may_be_absent", "must be a frozen set of names")
    assert got == want


def test_the_arguments_are_taken_by_the_names_of_the_paper() -> None:
    here = registry(the_node(), the_item(), kept())
    made = gives(
        Graph, registry=here, structures=(), may_be_absent=frozenset({"measure"})
    )
    got = [one.by for one in gives(made.pointing_to, doctype=kept())]
    want = ["up"]
    assert got == want
    member = gives(lambda: gives(schema_of, Item()).members[0])
    said_of = said(check_waits, where="sample.item.node", member=member, target="m.a")
    rule = "must be optional, since m may be absent"
    assert said_of == told("sample.item.node", rule)


# D-117: a field whose values are references is a ``Link``, whatever kind holds it.


@dataclass(frozen=True)
class Pointing(FieldType[Ref[Record], Absence]):
    """A kind from outside with references as its values: it is no ``Link``."""

    @property
    @override
    def value_type(self) -> type[Ref[Record]]:
        return Ref

    @property
    @override
    def written_type(self) -> type[object]:
        return Ref[Record]

    @override
    def validate(self, value: object) -> Accepted[Ref[Record]] | Rejected[Absence]:
        return Accepted(value) if type(value) is Ref else absence(value)


@final
@dataclass(frozen=True)
class Hidden(Pointing):
    """Notes each question that it is asked."""

    asked: ClassVar[list[str]] = []

    @property
    @override
    def value_type(self) -> type[Ref[Record]]:
        self.asked.append("value_type")
        return Ref

    @property
    @override
    def written_type(self) -> type[object]:
        self.asked.append("written_type")
        return Ref[Record]

    @property
    @override
    def basic(self) -> Field[object, object]:
        self.asked.append("basic")
        return self

    @override
    def validate(self, value: object) -> Accepted[Ref[Record]] | Rejected[Absence]:
        self.asked.append("validate")
        return Accepted(value) if type(value) is Ref else absence(value)


@final
@dataclass(frozen=True)
class Around(Pointing):
    """Another author's kind that holds a real link in a setting."""

    inside: Link[Record]


@dataclass(frozen=True, slots=True)
class Below(Ref[Record]):
    """A reference of a class that somebody built on ``Ref``."""


@final
@dataclass(frozen=True)
class Lower(FieldType[Below, Absence]):
    @property
    @override
    def value_type(self) -> type[Below]:
        return Below

    @override
    def validate(self, value: object) -> Accepted[Below] | Rejected[Absence]:
        return Accepted(value) if type(value) is Below else absence(value)


@final
@dataclass(frozen=True)
class Several(FieldType[tuple[Ref[Record], ...], Absence]):
    """References deeper inside a value: the named limit."""

    @property
    @override
    def value_type(self) -> type[tuple[Ref[Record], ...]]:
        return tuple

    @property
    @override
    def written_type(self) -> type[object]:
        return tuple[Ref[Record], ...]

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[Ref[Record], ...]] | Rejected[Absence]:
        return Accepted(()) if value == () else absence(value)


NOT_A_LINK = "must be a Link, since its values are references"
#: Each kind from outside that holds a reference, and the fields made of it.
NOT_LINKS = ("alone", "null", "around a link", "built on Ref")
#: ``measure.point`` there; absent and it may be; absent and not said.
THREE = {"there": (True, ()), "may": (False, ("measure",)), "not said": (False, ())}


def lone(kind: object, written: object, **given: object) -> AnyDocType:
    """Give ``beta.h`` whose record has one field, ``home``."""

    def build() -> AnyDocType:
        class H(Record):
            home: Declared[written] = field(kind, **given)

        return new_define("beta.h", 1, H).doctype

    return gives(build)


def not_a_link(case: str) -> AnyDocType:
    def build() -> AnyDocType:
        if case == "alone":
            return lone(Hidden(), Ref[Record])
        if case == "null":
            return lone(Nullable(Hidden()), Ref[Record] | None, default=None)
        if case == "around a link":
            return lone(Around(Link("measure.point", Ref[Record])), Ref[Record])
        return lone(Lower(), Below)

    return gives(build)


@pytest.mark.parametrize("state", list(THREE))
@pytest.mark.parametrize("case", NOT_LINKS)
def test_r11_a_reference_that_is_no_link(case: str, state: str) -> None:
    there, absent = THREE[state]
    carrier = not_a_link(case)
    kinds = (carrier, measure_point()) if there else (carrier,)
    got = refused(kinds, absent=absent)
    assert got == told("beta.h.home", NOT_A_LINK)


def test_r11_an_added_field() -> None:
    def build() -> AnyDocType:
        class Near(Record):
            near: Declared[Ref[Record] | None] = field(Nullable(Hidden()), default=None)

        schema = schema_of(Node()).extended("alpha", schema_of(Near))
        return new_define("sample.node", 1, Node(), schema=schema).doctype

    got = refused((gives(build), the_item()))
    assert got == told("sample.node.alpha.near", NOT_A_LINK)


def two_fields(order: str) -> AnyDocType:
    """Give ``beta.h`` with ``a`` and ``b``: a link and a strange kind."""

    def build() -> AnyDocType:
        if order == "link first":

            class H(Record):
                a: Declared[Ref[Record]] = field(Link("measure.point", Ref[Record]))
                b: Declared[Ref[Record]] = field(Hidden())

        else:

            class H(Record):
                a: Declared[Ref[Record]] = field(Hidden())
                b: Declared[Ref[Record]] = field(Link("measure.point", Ref[Record]))

        return new_define("beta.h", 1, H).doctype

    return gives(build)


def test_r5a_the_first_field_is_told() -> None:
    missing = told("beta.h.a", "must have its target measure.point")
    assert refused((two_fields("link first"),)) == missing
    strange = told("beta.h.a", NOT_A_LINK)
    assert refused((two_fields("strange first"),)) == strange
    row = new_define("sample.row", 1, Row()).doctype
    rows = (gives(Owned, row, by=Row().node, order=Row().at),)
    assert refused((two_fields("strange first"),), rows) == strange


def ends(made: Graph) -> list[tuple[str, ...]]:
    """Give start, field and end of each link."""
    return gives(lambda: [one[:3] for one in links(made)])


@pytest.mark.parametrize("written", ["link", "nullable"])
def test_g14_a_link_that_is_one(written: str) -> None:
    nullable = written == "nullable"

    def build() -> object:
        link = Link("measure.point", Ref[Record])
        return Nullable(link) if nullable else link

    kind = gives(build)
    written_as = Ref[Record] | None if nullable else Ref[Record]
    given: dict[str, object] = {"default": None} if nullable else {}
    carrier = lone(kind, written_as, **given)
    made = graph((carrier, measure_point()))
    assert ends(made) == [("beta.h", "home", "measure.point")]
    missing = told("beta.h.home", "must have its target measure.point")
    assert refused((carrier,)) == missing
    if nullable:
        waiting = graph((carrier,), absent=("measure",))
        assert inactive(waiting) == [("beta.h", "home", "measure.point", "")]
    else:
        got = refused((carrier,), absent=("measure",))
        want = "must be optional, since measure may be absent"
        assert got == told("beta.h.home", want)


@pytest.mark.parametrize("state", list(THREE))
def test_g14_references_deeper_inside_a_value(state: str) -> None:
    there, absent = THREE[state]
    carrier = lone(Several(), tuple[Ref[Record], ...], default=())
    kinds = (carrier, measure_point()) if there else (carrier,)
    made = graph(kinds, absent=absent)
    got = (links(made), inactive(made))
    same = gives(lambda: got == ([], []))
    assert same


def test_link_at_alone() -> None:
    def build() -> tuple[Member, Member, Member, Member]:
        link = Link("measure.point", Ref[Record])
        return (
            Member("near", link),
            Member("near", Nullable(link)),
            Member("near", IntegerField()),
            Member("near", Hidden()),
        )

    plain, nullable, number, hidden = gives(build)
    for one in (plain, nullable):
        found = gives(link_at, "sample.a.near", one)
        assert found is not None
        target = gives(lambda: found.target)  # noqa: B023  # called at once, in the loop
        assert target == "measure.point"
    nothing = gives(link_at, "sample.a.near", number)
    assert nothing is None
    got = said(link_at, "sample.a.near", hidden)
    assert got == told("sample.a.near", NOT_A_LINK)
    got = said(link_at, "sample.a.near", "near")
    assert got == told("member", "must be a Member")


def test_a_record_with_such_a_field_is_made_without_a_graph() -> None:
    def build() -> tuple[type[Record], object]:
        class H(Record):
            home: Declared[Ref[Record]] = field(Hidden())

        return H, Ref(measure_point(), UUID(int=1))

    record, reference = gives(build)
    got = gives(record_from, record, {"home": reference})
    assert type(got) is Accepted


def test_g11_no_strange_kind_is_asked_either() -> None:
    carrier = not_a_link("alone")
    here = registry(carrier)
    Hidden().asked.clear()
    got = said(Graph, here)
    assert got == told("beta.h.home", NOT_A_LINK)
    assert Hidden().asked == []


# A ``Member`` keeps the type that its kind told when it was declared.


@final
@dataclass(frozen=True)
class Typed(FieldType[int, Absence]):
    """Counts how often it is asked for the type of its values."""

    asked: ClassVar[list[str]] = []

    @property
    @override
    def value_type(self) -> type[int]:
        self.asked.append("value_type")
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(value) if type(value) is int else absence(value)


def test_a_kind_is_asked_for_its_type_once() -> None:
    Typed().asked.clear()
    first = gives(Member, "count", gives(Typed), default=1)
    assert Typed().asked == ["value_type"]
    schema = gives(Schema, "One", (first,))
    kind = gives(lambda: first.value_type)
    assert kind is int
    judged = gives(first.validate, 2)
    assert type(judged) is Accepted
    longer = gives(schema.extended, "hr", gives(Schema, "Two", (first,)))
    (again,) = gives(longer.part, "hr")
    assert Typed().asked == ["value_type"]
    same = gives(lambda: (again == first, hash(again) == hash(first)))
    assert same == (True, True)
    got = (gives(repr, again), gives(lambda: again.value_type))
    want = (gives(repr, first), int)
    assert got == want
    added_one = gives(lambda: longer.members[1])
    told_of = gives(lambda: (added_one.key, added_one.value_type, added_one.default))
    assert told_of == ("hr.count", int, 1)
    assert_fixed(added_one)


# DEC-042: a circle of required links stays allowed.


def required(target: str, name: str = "next") -> AnyDocType:
    def build() -> AnyDocType:
        class Round(Record):
            __qualname__ = "Round"
            after: Declared[Ref[Record]] = field(Link(target, Ref[Record]))

        return new_define(name, 1, Round).doctype

    return gives(build)


def test_a_required_link_to_itself() -> None:
    made = graph((required("sample.a", "sample.a"),))
    got = ends(made)
    assert got == [("sample.a", "after", "sample.a")]


def test_two_types_that_require_each_other() -> None:
    kinds = (required("sample.b", "sample.a"), required("sample.a", "sample.b"))
    made = graph(kinds)
    got = ends(made)
    assert got == [
        ("sample.a", "after", "sample.b"),
        ("sample.b", "after", "sample.a"),
    ]


def test_a_circle_that_an_extension_adds_with_a_default() -> None:
    first = required("sample.b", "sample.a")

    def build() -> AnyDocType:
        start = Ref(first, UUID(int=1))

        class Back(Record):
            back: Declared[Ref[Record]] = field(
                Link("sample.a", Ref[Record]), default=start
            )

        schema = schema_of(Plain()).extended("alpha", schema_of(Back))
        return new_define("sample.b", 1, Plain(), schema=schema).doctype

    made = graph((first, gives(build)))
    got = ends(made)
    assert got == [
        ("sample.a", "after", "sample.b"),
        ("sample.b", "alpha.back", "sample.a"),
    ]


# DEC-043, 4: who says an old revision or another class is named.


def item_in(revision: int) -> AnyDocType:
    return new_define("sample.item", revision, Item()).doctype


def owned_at(doctype: AnyDocType) -> Structure:
    own = vars(doctype.record)
    return new_owned(doctype, by=own["node"], order=own["position"])


def back_at(doctype: AnyDocType) -> Structure:
    return new_way(the_node(), "items", doctype, by=vars(doctype.record)["node"])


def other_item() -> AnyDocType:
    """``sample.item`` in the revision of the registry, with another class."""

    def build() -> AnyDocType:
        class Item(Record):
            node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
            position: Declared[int] = field(IntegerField())

        return new_define("sample.item", 2, Item).doctype

    return gives(build)


OLD = "must be described in revision 2, not"
ELSE = "must be described with the class that is in the registry, unlike"


#: Who says what is wrong, in the cases of the design.
SAID = (
    "owned",
    "back",
    "both",
    "the lower revision",
    "too long to show",
    "too long to show, by a way back",
    "another class",
    "another class, said by the higher name",
    "another class, said by both",
    "right",
)


def said_case(case: str) -> tuple[tuple[Structure, ...], str]:
    def build() -> tuple[tuple[Structure, ...], str]:
        old, here, other = item_in(1), item_in(2), other_item()
        cases: dict[str, tuple[tuple[Structure, ...], str]] = {
            "owned": ((owned_at(old),), f"{OLD} 1, as sample.item.node says"),
            "back": ((back_at(old),), f"{OLD} 1, as sample.node.items says"),
            "both": (
                (owned_at(old), back_at(old)),
                f"{OLD} 1, as sample.item.node says",
            ),
            "the lower revision": (
                (owned_at(item_in(3)), back_at(old)),
                f"{OLD} 1, as sample.node.items says",
            ),
            "too long to show": (
                (owned_at(item_in(HUGE)),),
                f"{OLD} int, as sample.item.node says",
            ),
            "too long to show, by a way back": (
                (back_at(item_in(HUGE)),),
                f"{OLD} int, as sample.node.items says",
            ),
            "another class": ((owned_at(other),), f"{ELSE} sample.item.node"),
            "another class, said by the higher name": (
                (owned_at(here), back_at(other)),
                f"{ELSE} sample.node.items",
            ),
            "another class, said by both": (
                (owned_at(other), back_at(other)),
                f"{ELSE} sample.item.node",
            ),
            "right": ((owned_at(here), back_at(here)), ""),
        }
        assert tuple(cases) == SAID
        return cases[case]

    return gives(build)


@pytest.mark.parametrize("case", SAID)
def test_who_says_it_is_named(case: str) -> None:
    given, rule = said_case(case)
    want = told("sample.item", rule) if rule else "made"
    kinds = (the_node(), item_in(2))
    for order in (given, gives(lambda: given[::-1])):
        got = refused(kinds, order)
        assert got == want


def test_who_says_it_of_an_absent_doctype() -> None:
    both = two_of(Point(), Point())
    ways = tuple(
        new_way(
            new_define("measure.point", number, Point()).doctype,
            name,
            both,
            by=vars(both.record)[link],
        )
        for number, name, link in ((2, "as", "near"), (1, "bs", "far"))
    )
    want = told(
        "measure.point",
        "must be described in one revision, not 1, "
        "as measure.point.sample.bs says, and 2, as measure.point.sample.as says",
    )
    for order in (ways, ways[::-1]):
        got = refused((both,), order, ("measure",))
        assert got == want


def quoting_itself(key: str) -> AnyDocType:
    """A record at the top level, as it says, that names itself between quotes."""

    def build() -> AnyDocType:
        class Twin(Record):
            __qualname__ = "Twin"
            up: Declared[Ref["Twin"] | None] = field(
                Nullable(Link(key, Ref["Twin"])), default=None
            )

        return new_define(key, 1, Twin).doctype

    return gives(build)


def test_two_records_of_one_name_may_each_quote_itself() -> None:
    made = graph((quoting_itself("sample.first"), quoting_itself("sample.second")))
    got = ends(made)
    assert got == [
        ("sample.first", "up", "sample.first"),
        ("sample.second", "up", "sample.second"),
    ]


def test_the_lowest_of_equal_revisions_is_named() -> None:
    # Two equal numbers that are two objects, as numbers read at runtime are.
    def build() -> tuple[Structure, ...]:
        number = "3000000"
        first, second = item_in(int(number)), item_in(int(number))
        return (
            new_way(the_node(), "others", first, by=vars(first.record)["other"]),
            back_at(second),
        )

    ways = gives(build)
    want = told("sample.item", f"{OLD} 3000000, as sample.node.items says")
    kinds = (the_node(), item_in(2))
    for order in (ways, gives(lambda: ways[::-1])):
        got = refused(kinds, order)
        assert got == want


def test_the_lowest_of_equal_revisions_of_an_absent_doctype_is_named() -> None:
    both = two_of(Point(), Point())
    third, near = one_link_to_measure(Point())

    def build() -> tuple[Structure, ...]:
        said_of = (
            ("zs", both, vars(both.record)["near"], "3000000"),
            ("cs", both, vars(both.record)["far"], "3000000"),
            ("bs", third, near, "1"),
        )
        return tuple(
            new_way(
                new_define("measure.point", int(number), Point()).doctype,
                name,
                source,
                by=by,
            )
            for name, source, by, number in said_of
        )

    ways = gives(build)
    want = told(
        "measure.point",
        "must be described in one revision, not 1, as measure.point.sample.bs says, "
        "and 3000000, as measure.point.sample.cs says",
    )
    for order in (ways, gives(lambda: ways[::-1])):
        got = refused((both, third), order, ("measure",))
        assert got == want


def test_a_member_shows_what_it_showed() -> None:
    one = gives(Member, "count", gives(Typed), default=1)
    got = gives(repr, one)
    kind = gives(repr, gives(Typed))
    assert got == f"Member(name='count', field={kind}, default=1, source='')"


def test_of_two_dangling_ways_back_the_lowest_name_is_told() -> None:
    def build() -> tuple[Structure, ...]:
        other = new_define("sample.other", 1, Tag()).doctype
        return tags_back(), new_way(the_node(), "units", other, by=Tag().node)

    ways = gives(build)
    want = told("sample.node.tags", "must have both ends, and sample.tag isn't there")
    for order in (ways, gives(lambda: ways[::-1])):
        got = refused((the_node(), the_item()), order)
        assert got == want


def test_an_extension_of_an_absent_target_is_judged_once_it_is_there() -> None:
    near, by = one_link_to_measure(Point())

    def build() -> tuple[AnyDocType, Structure]:
        class Added(Record):
            nears: Declared[int] = field(IntegerField(), default=1)

        schema = schema_of(Point()).extended("sample", schema_of(Added))
        point = new_define("measure.point", 1, Point(), schema=schema).doctype
        return point, new_way(point, "nears", near, by=by)

    point, way = gives(build)
    waiting = graph((near,), (way,), ("measure",))
    assert inactive(waiting) == [
        ("sample.near", "near", "measure.point", "sample.nears")
    ]
    got = refused((near, point), (way,))
    assert got == told("measure.point.sample.nears", "must not be a field too")


def test_a_graph_matches_by_no_place() -> None:
    got = gives(getattr, Graph, "__match_args__")
    assert got == ()


def test_the_targets_revision_too_long_to_show_is_told_of_a_way_back() -> None:
    node = stale(Node(), "sample.node", HUGE)
    back = new_way(node, "items", the_item(), by=Item().node)
    assert refused((the_node(), the_item()), (back,)) == told(
        "sample.node",
        "must be described in revision 1, not int, as sample.node.items says",
    )


def test_g12_each_order_of_extensions_is_one_graph_whatever_is_given() -> None:
    plain = gives(schema_of, Plain())
    alpha, beta = added("alpha"), added("beta")
    extended = (
        gives(lambda: plain.extended("alpha", alpha).extended("beta", beta)),
        gives(lambda: plain.extended("beta", beta).extended("alpha", alpha)),
    )
    structures = (node_tree(), owned_item(), items_back())
    absent = frozenset({"alpha", "beta"})
    for schema in extended:
        one = new_define("sample.plain", 1, Plain(), schema=schema).doctype
        want = graph((one, the_item(), the_node()), structures, absent)
        for kinds in permutations((one, the_item(), the_node())):
            here = new_registry((new_owner("sample", kinds),))
            for order in permutations(structures):
                made = gives(Graph, here, order, absent)
                same = gives(lambda: made == want)  # noqa: B023  # called at once, in the loop
                assert same


def test_r4a_either_of_two_records_of_one_name_is_written_as_its_class() -> None:
    def classes() -> type:
        def build() -> type:
            class Both(Record):
                one: Declared[Ref[Tag()]] = field(Link("sample.tag", Ref[Tag()]))
                two: Declared[Ref[Doubled()]] = field(
                    Link("sample.second", Ref[Doubled()])
                )

            return Both

        return gives(build)

    both = new_define("sample.both", 1, classes()).doctype
    second = new_define("sample.second", 1, Doubled()).doctype
    made = graph((the_node(), the_item(), the_tag(), second, both))
    got = [one for one in ends(made) if one[0] == "sample.both"]
    assert got == [
        ("sample.both", "one", "sample.tag"),
        ("sample.both", "two", "sample.second"),
    ]


@pytest.mark.parametrize("make", [Hostile, huge], ids=["cannot be shown", "huge"])
def test_r7a_a_name_that_cannot_be_shown(make: Callable[[], object]) -> None:
    names = frozenset({make()})
    answer = said(Graph, registry(the_node(), the_item()), (), names)
    assert answer == told("may_be_absent", "must be a frozen set of names")


@pytest.mark.parametrize("state", list(THREE))
@pytest.mark.parametrize("case", NOT_LINKS)
def test_r11_an_added_reference_that_is_no_link(case: str, state: str) -> None:
    there, absent = THREE[state]
    carrier = not_a_link(case)

    def build() -> AnyDocType:
        extra = schema_of(carrier.record)
        schema = schema_of(Node()).extended("alpha", extra)
        return new_define("sample.node", 1, Node(), schema=schema).doctype

    kinds = (gives(build), the_item())
    kinds = (*kinds, measure_point()) if there else kinds
    assert refused(kinds, absent=absent) == told("sample.node.alpha.home", NOT_A_LINK)


def test_r2a_each_fault_of_one_waiting_link_in_its_order() -> None:
    def build() -> tuple[AnyDocType, ...]:
        start = Ref(measure_point(), UUID(int=7))
        link = Link("measure.point", Ref["Nowhere"])

        class Neither(Record):
            near: Declared[Ref["Nowhere"]] = field(link, default=start)  # noqa: F821

        class Preset(Record):
            near: Declared[Ref["Nowhere"] | None] = field(  # noqa: F821
                Nullable(link), default=start
            )

        return tuple(
            new_define("sample.from", 1, one).doctype for one in (Neither, Preset)
        )

    rules = (
        "must be optional, since measure may be absent",
        "must not have a reference as its default, since measure may be absent",
    )
    for one, rule in zip(gives(build), rules, strict=True):
        got = refused((one,), absent=("measure",))
        assert got == told("sample.from.near", rule)


def test_r4a_its_own_key_is_refused_beside_the_one_at_the_top() -> None:
    own = new_define("sample.inner", 1, Outer().Item).doctype
    got = refused((the_node(), the_item(), own))
    assert got == wrong("sample.inner.up", "sample.inner")


def test_r11_the_first_of_two_is_told() -> None:
    def build() -> tuple[AnyDocType, AnyDocType]:
        class Two(Record):
            a: Declared[Ref[Record]] = field(Hidden())
            b: Declared[Ref[Record]] = field(Hidden())

        class Next(Record):
            a: Declared[Ref[Record]] = field(Hidden())

        return (
            new_define("beta.h", 1, Two).doctype,
            new_define("beta.i", 1, Next).doctype,
        )

    for order in permutations(gives(build)):
        assert refused(order) == told("beta.h.a", NOT_A_LINK)


@pytest.mark.parametrize("case", ["another class", "too long to show"])
def test_r5_a_source_is_judged_while_its_target_is_absent(case: str) -> None:
    def build() -> tuple[AnyDocType, str]:
        class Twin(Record):
            near: Declared[Ref[Node()] | None] = field(
                Nullable(Link("sample.node", Ref[Node()])), default=None
            )

        name = "sample.node.measure.marks"
        if case == "another class":
            other = new_define("measure.mark", 1, Twin).doctype
            return other, f"{ELSE} {name}"
        long = new_define("measure.mark", HUGE, Foreign()).doctype
        return long, f"must be described in revision 1, not int, as {name} says"

    source, rule = gives(build)
    back = new_way(the_node(), "marks", source, by=vars(source.record)["near"])
    got = refused((foreign_mark(),), (back,), ("sample",))
    assert got == told("measure.mark", rule)


def test_r12_the_registrys_revision_too_long_to_show() -> None:
    got = refused((the_node(), item_in(HUGE)), (back_at(item_in(1)),))
    rule = "must be described in revision int, not 1, as sample.node.items says"
    assert got == told("sample.item", rule)


def counted_class() -> type[Record]:
    """A record with an outside kind, a link that waits and a link to itself."""

    def build() -> type[Record]:
        class Counted(Record):
            kind: Declared[str] = field(Counting()(), default="x")
            far: Declared[Ref[Record] | None] = field(
                Nullable(Link("far.thing", Ref[Record])), default=None
            )
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.counted", Ref[Record])), default=None
            )

        return Counted

    return gives(build)


def count_the_kinds(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Note each of the four questions to the kinds of the core that are used here.

    An outside kind can't count what is asked of a link that is found, and the
    cases of ``graph`` and ``refused`` declare the core's own kinds.
    """
    asked: list[str] = []

    def noted(name: str, was: property) -> property:
        def read(kind: object) -> object:
            asked.append(name)
            return was.__get__(kind)

        return property(read)

    def judged(was: Callable[[object, object], object]) -> Callable[..., object]:
        def validate(kind: object, value: object) -> object:
            asked.append("validate")
            return was(kind, value)

        return validate

    for one in (Link, Nullable, IntegerField, TextField):
        for name in ("value_type", "written_type", "basic"):
            was = inspect.getattr_static(one, name)
            monkeypatch.setattr(one, name, noted(name, was))
        was = inspect.getattr_static(one, "validate")
        monkeypatch.setattr(one, "validate", judged(was))
    return asked


def test_g11_no_kind_is_asked_on_any_way(monkeypatch: pytest.MonkeyPatch) -> None:
    first, second = counted_class(), counted_class()
    counted = new_define("sample.counted", 1, first).doctype
    later = new_define("sample.counted", 2, first).doctype
    twin = new_define("sample.counted", 1, second).doctype

    def build() -> tuple[type[Record], type[Record], type[Record], Member]:
        class Pointing(Record):
            to: Declared[Ref[Record]] = field(Link("sample.counted", Ref[Record]))
            at: Declared[int] = field(IntegerField())
            kind: Declared[str] = field(Counting()(), default="x")

        class Lost(Record):
            near: Declared[Ref[Record]] = field(Link("sample.gone", Ref[Record]))
            kind: Declared[str] = field(Counting()(), default="x")

        class Needs(Record):
            near: Declared[Ref[Record]] = field(Link("far.thing", Ref[Record]))
            kind: Declared[str] = field(Counting()(), default="x")

        return Pointing, Lost, Needs, Member("near", Hidden())

    Pointing, Lost, Needs, strange = gives(build)  # noqa: N806
    pointing = new_define("sample.pointing", 1, Pointing).doctype
    lost = new_define("sample.lost", 1, Lost).doctype
    needs = new_define("sample.needs", 1, Needs).doctype
    own = vars(pointing.record)
    back = new_way(counted, "ways", pointing, by=own["to"])
    structures = (
        new_tree(counted, by=vars(first)["up"]),
        new_owned(pointing, by=own["to"], order=own["at"]),
        back,
    )
    stale_tree = (new_tree(later, by=vars(first)["up"]),)
    twin_tree = (new_tree(twin, by=vars(second)["up"]),)
    here, alone = registry(counted, pointing), registry(counted)
    unknown, waiting = registry(counted, lost), registry(counted, needs)
    members = gives(lambda: counted.schema.members)
    absent = frozenset({"far"})
    Counting().asked.clear()
    Hidden().asked.clear()
    of_built_in = count_the_kinds(monkeypatch)

    made = gives(Graph, here, structures, absent)

    refusals = [
        said(Graph, unknown, (), absent),
        said(Graph, waiting, (), absent),
        said(Graph, alone, stale_tree, absent),
        said(Graph, alone, twin_tree, absent),
        said(Graph, alone, (back,), absent),
    ]
    assert refusals == [
        told("sample.lost.near", "must have its target sample.gone"),
        told("sample.needs.near", "must be optional, since far may be absent"),
        told(
            "sample.counted",
            "must be described in revision 1, not 2, as sample.counted.up says",
        ),
        told(
            "sample.counted",
            "must be described with the class that is in the registry, "
            "unlike sample.counted.up",
        ),
        told(
            "sample.counted.ways",
            "must have both ends, and sample.pointing isn't there",
        ),
    ]

    found = [gives(link_at, "sample.counted.x", one) is not None for one in members]
    assert found == [False, True, True]
    refused_link = said(link_at, "sample.counted.x", strange)
    assert refused_link == told("sample.counted.x", NOT_A_LINK)

    there = gives(made.pointing_to, counted)
    nothing = gives(made.pointing_to, pointing)
    none = len(nothing)
    assert len(there) == 2
    assert none == 0
    refusals = [
        said(made.pointing_to, later),
        said(made.pointing_to, "sample.counted"),
    ]
    assert refusals == [
        told("sample.counted", "must be in the registry"),
        told("doctype", "must be a DocType"),
    ]

    refusals = [
        said(Graph, "sample", structures, absent),
        said(Graph, here, structures, {"far"}),
        said(Graph, here, structures, frozenset({"a b"})),
        said(Graph, here, list(structures), absent),
        said(made.pointing_to, twin),
        said(made.pointing_to, lost),
    ]
    names = told("may_be_absent", "must be a frozen set of names")
    assert refusals == [
        told("registry", "must be a Registry"),
        names,
        names,
        told("structures", "must be a tuple of structures"),
        told("sample.counted", "must be in the registry"),
        told("sample.lost", "must be in the registry"),
    ]

    again = gives(Graph, here, structures, absent)
    plain = gives(Graph, here, (), absent)
    same = gives(lambda: (made == again, made == plain, hash(made) == hash(again)))
    assert same == (True, False, True)
    shown = gives(lambda: (made, made.links[0], made.inactive[0]))
    for one in shown:
        gives(repr, one)
    assert Counting().asked == []
    assert Hidden().asked == []
    assert of_built_in == []


def test_g11_no_kind_is_asked_of_added_fields_beside_quotes() -> None:
    def build() -> tuple[type[Record], type[Record], type[Record], type[Record]]:
        class Added(Record):
            kind: Declared[str] = field(Counting()(), default="x")

        class Inner(Record):
            up: Declared[Ref["Inner"] | None] = field(
                Nullable(Link("sample.inner", Ref["Inner"])), default=None
            )

        class Outer(Record):
            __qualname__ = "Outer"  # written as a class at the top level is
            up: Declared[Ref["Outer"] | None] = field(
                Nullable(Link("sample.outer", Ref["Outer"])), default=None
            )

        class Astray(Record):
            up: Declared[Ref["Outer"] | None] = field(
                Nullable(Link("sample.astray", Ref["Outer"])), default=None
            )

        return Added, Inner, Outer, Astray

    Added, Inner, Outer, Astray = gives(build)  # noqa: N806

    def extended(key: str, record: type[Record]) -> AnyDocType:
        more = gives(lambda: schema_of(record).extended("alpha", schema_of(Added)))
        return new_define(key, 1, record, schema=more).doctype

    inner = extended("sample.inner", Inner)
    outer = extended("sample.outer", Outer)
    astray = extended("sample.astray", Astray)
    Counting().asked.clear()
    made = graph((inner, outer))
    assert len(made.links) == 2
    assert refused((astray,)) == wrong("sample.astray.up", "sample.astray")
    assert Counting().asked == []
