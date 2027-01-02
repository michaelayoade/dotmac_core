"""The small world of ``docs/K08b-graph.md``: every case, against a plain reckoning.

``reckoned`` works out from the paper, on names alone, what has to come of a case. It
calls no part of the core. The case is then built and given to ``Graph``, and the answer
is taken apart into plain things: objects by class, fields by value and type,
each DocType by identity, each collection by its class and length (DEC-023).
"""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from functools import cache, partial
from itertools import combinations, permutations, product
from uuid import UUID

import pytest
from fixed import gives, read, said
from graph_other import QuotesPoint

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.graph import Bond, Connection, Graph, Inactive
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree

# The values of the world, as words. ``docs/K08b-graph.md`` says what each one is.
MEASURE = ("there", "absent, may be", "absent, may not")
ALPHA_LINK = tuple(
    product(("required", "none", "null", "reference"), ("right", "wrong"))
)
BETA_LINK = (
    ("null", "right"),
    ("null", "wrong"),
    ("null", "any"),
    ("required", "right"),
    ("null", "quoted"),
    ("null", "misquoted"),
    ("null", "elsewhere"),
)
#: The links beside which all that ``sample`` declares is gone through.
PAIRS = (
    (("null", "right"), ("null", "right")),
    (("null", "right"), ("null", "any")),
    (("none", "wrong"), ("null", "right")),
    (("required", "right"), ("required", "right")),
)
ALPHA_WAY = ("", "right", "revision", "class")
BETA_WAY = ("", "right", "class")
SAMPLE = (
    "nothing",
    "owned",
    "owned twice",
    "owned in revision 2",
    "owned, not there",
    "tree",
    "tree of another class",
    "dangling",
    "kids",
    "kids of revision 2",
    "owned and tree",
    "name of a field",
    "two not there",
    "two dangling",
    "two in revision 2",
    "way back to itself",
)

Case = tuple[str, tuple[str, str], tuple[str, str], str, str, str]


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


def held_by(given: tuple[Structure, ...]) -> list[int]:
    """Say which objects the structures and their DocTypes hold."""
    parts = [*given, *(one.doctype for one in given)]
    return [id(read(one, name.name)) for one in parts for name in fields(one)]


type Row_ = tuple[str, str, str, str, str]
type Way = tuple[str, str, str, str, int, str]


def reckoned(case: Case) -> "str | Shown":
    """Give the message of the case, or its links and inactive links."""
    measure, alpha, beta, alpha_way, beta_way, sample = case
    kinds = {"alpha.mark", "beta.mark", "sample.node", "sample.row"}
    if measure == "there":
        kinds.add("measure.point")
    if sample == "name of a field":
        kinds.add("alpha.note")

    # What goes together comes before everything else.
    if sample == "owned twice":
        return (
            "sample.row: must be owned once, "
            "not again by sample.row.node to sample.node"
        )
    # A name between quotes says what the class of that name says.
    beta = (beta[0], {"quoted": "right", "misquoted": "wrong"}.get(beta[1], beta[1]))
    every: list[Row_] = [
        ("alpha.mark", "node", "measure.point", *alpha),
        ("alpha.note", "node", "sample.node", "null", "any"),
        ("beta.mark", "node", "measure.point", *beta),
        ("sample.node", "parent", "sample.node", "null", "any"),
        ("sample.row", "node", "sample.node", "required", "right"),
    ]
    links = [one for one in every if one[0] in kinds]
    ways = ways_of(alpha_way, beta_way, sample)
    message = (
        of_links(links, kinds, measure)
        or of_ends(ways, kinds, sample)
        or of_revisions(ways, measure, sample)
        or of_classes(ways, links, measure, sample)
    )
    return message or graph_of(links, ways, kinds, sample)


def of_links(links: list[Row_], kinds: set[str], measure: str) -> str:
    """Each link, by the key of its DocType, all of one before the next."""
    for start, by, target, form, written in links:
        place = f"{start}.{by}"
        if target not in kinds:
            if measure != "absent, may be":
                return f"{place}: must have its target {target}"
            if form == "required":
                return f"{place}: must be optional, since measure may be absent"
            if form == "reference":
                rule = "must not have a reference as its default"
                return f"{place}: {rule}, since measure may be absent"
        elif written in ("wrong", "elsewhere"):
            return f"{place}: must be written as the class of {target}"
    return ""


def ways_of(alpha_way: str, beta_way: str, sample: str) -> list[Way]:
    """Give target, whole name, source, link, revision and class of each way back."""
    ways: list[Way] = []
    if alpha_way:
        revision = 2 if alpha_way == "revision" else 1
        written = "Other" if alpha_way == "class" else "Point"
        ways.append(
            ("measure.point", "alpha.notes", "alpha.mark", "node", revision, written)
        )
    if beta_way:
        written = "Other" if beta_way == "class" else "Point"
        ways.append(("measure.point", "beta.notes", "beta.mark", "node", 1, written))
    if sample == "dangling":
        ways.append(("sample.node", "gone", "sample.lost", "node", 1, "Node"))
    if sample == "two dangling":
        ways.append(("sample.node", "gone", "sample.lost", "node", 1, "Node"))
        ways.append(("sample.node", "away", "sample.away", "node", 1, "Node"))
    if sample == "way back to itself":
        ways.append(("sample.node", "children", "sample.node", "parent", 1, "Node"))
    if sample.startswith("kids"):
        ways.append(("sample.node", "kids", "sample.row", "node", 1, "Node"))
    if sample == "name of a field":
        ways.append(("sample.node", "alpha.notes", "alpha.note", "node", 1, "Node"))
    return ways


def of_ends(ways: list[Way], kinds: set[str], sample: str) -> str:
    """An owned row is about a DocType that is there; a way back doesn't dangle."""
    if sample == "owned, not there":
        return "sample.lost: must be in the registry"
    if sample == "two not there":
        return "sample.away: must be in the registry"
    dangling = []
    for target, whole, source, _, _, _ in ways:
        gone = [key for key in (target, source) if key not in kinds]
        # A link to an absent target is here inactive, and takes its way back along.
        if gone and gone != ["measure.point"]:
            dangling.append((target, whole, min(gone)))
    if not dangling:
        return ""
    target, whole, lost = min(dangling)
    return f"{target}.{whole}: must have both ends, and {lost} isn't there"


def lowest_saying(ways: list[Way], key: str, number: int) -> str:
    """Name the lowest way back that says this revision of this key."""
    return min(
        f"{way[0]}.{way[1]}" for way in ways if way[0] == key and way[4] == number
    )


def of_revisions(ways: list[Way], measure: str, sample: str) -> str:
    """Revisions of every key come before any class; the lowest key first."""
    numbers = {way[4] for way in ways if way[0] == "measure.point"}
    says = {number: lowest_saying(ways, "measure.point", number) for number in numbers}
    if measure == "there" and 2 in numbers:
        rule = "must be described in revision 1, not 2"
        return f"measure.point: {rule}, as {says[2]} says"
    if measure != "there" and len(numbers) > 1:
        rule = f"must be described in one revision, not 1, as {says[1]} says"
        return f"measure.point: {rule}, and 2, as {says[2]} says"
    old = "must be described in revision 1, not 2"
    if sample == "two in revision 2":
        return f"sample.node: {old}, as sample.node.parent says"
    if sample == "owned in revision 2":
        return f"sample.row: {old}, as sample.row.node says"
    if sample == "kids of revision 2":
        return f"sample.row: {old}, as sample.node.kids says"
    return ""


def of_classes(ways: list[Way], links: list[Row_], measure: str, sample: str) -> str:
    """Classes, and last the names of fields."""
    registry = "must be described with the class that is in the registry"
    about = [way for way in ways if way[0] == "measure.point"]
    unlike = [f"{way[0]}.{way[1]}" for way in about if way[5] != "Point"]
    if measure == "there" and unlike:
        return f"measure.point: {registry}, unlike {min(unlike)}"
    if measure != "there":
        classes = {
            "right": "Point",
            "wrong": "Other",
            "elsewhere": "Point of another module",
        }
        claims = [
            (f"{start}.{by}", classes[written])
            for start, by, target, _, written in links
            if target == "measure.point" and written != "any"
        ]
        claims += [(f"{way[0]}.{way[1]}", way[5]) for way in about]
        for (first, one), (second, other) in combinations(sorted(claims), 2):
            if one != other:
                rule = "must be described with one class, not those of"
                return f"measure.point: {rule} {first} and {second}"
    if sample == "tree of another class":
        return f"sample.node: {registry}, unlike sample.node.parent"
    if sample == "name of a field":
        return "sample.node.alpha.notes: must not be a field too"
    return ""


def graph_of(
    links: list[Row_], ways: list[Way], kinds: set[str], sample: str
) -> "Shown":
    """Give the links and the inactive links of a case that has a graph."""
    backs = {(way[2], way[3]): way[1] for way in ways}
    active: list[tuple[str, ...]] = []
    inactive: list[tuple[str, ...]] = []
    for start, by, target, _, _ in links:
        back = backs.get((start, by), "")
        if target not in kinds:
            inactive.append((start, by, target, back))
            continue
        bond, order = "link", ""
        if (start, by) == ("sample.row", "node") and sample.startswith("owned"):
            bond, order = "owner", "at"
        if (start, by) == ("sample.node", "parent") and sample.endswith("tree"):
            bond = "parent"
        active.append((start, by, target, bond, order, back))
    return active, inactive


# The records of the world.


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
def Node() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Node(Record):
            __qualname__ = "Node"
            parent: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.node", Ref[Record])), default=None
            )

        return Node

    return gives(build)


@cache
def Changed() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Changed(Record):
            __qualname__ = "Changed"
            parent: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.node", Ref[Record])), default=None
            )

        return Changed

    return gives(build)


@cache
def Added() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Added(Record):
            __qualname__ = "Added"
            notes: Declared[int] = field(IntegerField(), default=1)

        return Added

    return gives(build)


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
def Loop() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Loop(Record):
            __qualname__ = "Loop"
            parent: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.away", Ref[Record])), default=None
            )

        return Loop

    return gives(build)


@cache
def Note() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Note(Record):
            __qualname__ = "Note"
            node: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.node", Ref[Record])), default=None
            )

        return Note

    return gives(build)


@cache
def QuotedPoint() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class QuotedPoint(Record):
            __qualname__ = "QuotedPoint"
            node: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return QuotedPoint

    return gives(build)


@cache
def QuotedOther() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class QuotedOther(Record):
            __qualname__ = "QuotedOther"
            node: Declared[Ref["Other"] | None] = field(
                Nullable(Link("measure.point", Ref["Other"])), default=None
            )

        return QuotedOther

    return gives(build)


def mark(key: str, form: str, written: str) -> tuple[AnyDocType, object]:
    """Declare the record of one author, and give its DocType and its link."""

    def build() -> tuple[AnyDocType, object]:
        if written == "elsewhere":
            return new_define(key, 1, QuotesPoint()).doctype, QuotesPoint().node
        if written == "quoted":
            return new_define(key, 1, QuotedPoint()).doctype, QuotedPoint().node
        if written == "misquoted":
            return new_define(key, 1, QuotedOther()).doctype, QuotedOther().node
        cls: type[Record] = {"right": Point(), "wrong": Other(), "any": Record}[written]
        link = Link("measure.point", Ref[cls])
        if form == "required":

            class Required(Record):
                node: Declared[Ref[cls]] = field(link)

            return new_define(key, 1, Required).doctype, Required.node
        if form == "none":

            class Plain(Record):
                node: Declared[Ref[cls] | None] = field(Nullable(link))

            return new_define(key, 1, Plain).doctype, Plain.node
        there = new_define("measure.point", 1, Point()).doctype
        value = None if form == "null" else Ref(there, UUID(int=1))

        class Given(Record):
            node: Declared[Ref[cls] | None] = field(Nullable(link), default=value)

        return new_define(key, 1, Given).doctype, Given.node

    return gives(build)


@cache
def the_node() -> AnyDocType:
    return new_define("sample.node", 1, Node()).doctype


@cache
def node_more() -> AnyDocType:
    def build() -> AnyDocType:
        return new_define(
            "sample.node",
            1,
            Node(),
            schema=schema_of(Node()).extended("alpha", schema_of(Added())),
        ).doctype

    return gives(build)


@cache
def the_row() -> AnyDocType:
    return new_define("sample.row", 1, Row()).doctype


@cache
def row_two() -> AnyDocType:
    return new_define("sample.row", 2, Row()).doctype


@cache
def lost_row() -> AnyDocType:
    return new_define("sample.lost", 1, Row()).doctype


@cache
def the_note() -> AnyDocType:
    return new_define("alpha.note", 1, Note()).doctype


@cache
def away_row() -> AnyDocType:
    return new_define("sample.away", 1, Row()).doctype


@cache
def about_point() -> dict[str, AnyDocType]:
    return {
        "right": new_define("measure.point", 1, Point()).doctype,
        "revision": new_define("measure.point", 2, Point()).doctype,
        "class": new_define("measure.point", 1, Other()).doctype,
    }


def structures_of(sample: str) -> tuple[Structure, ...]:
    """Give what ``sample`` and ``alpha.note`` declare in this case."""
    owned = new_owned(the_row(), by=Row().node, order=Row().at)
    tree = new_tree(the_node(), by=Node().parent)
    changed = new_define("sample.node", 1, Changed()).doctype
    declared: dict[str, tuple[Structure, ...]] = {
        "nothing": (),
        "owned": (owned,),
        "owned twice": (owned, owned),
        "owned in revision 2": (new_owned(row_two(), by=Row().node, order=Row().at),),
        "owned, not there": (new_owned(lost_row(), by=Row().node, order=Row().at),),
        "tree": (tree,),
        "tree of another class": (new_tree(changed, by=Changed().parent),),
        "dangling": (new_way(the_node(), "gone", lost_row(), by=Row().node),),
        "kids": (new_way(the_node(), "kids", the_row(), by=Row().node),),
        "kids of revision 2": (new_way(the_node(), "kids", row_two(), by=Row().node),),
        "owned and tree": (owned, tree),
        "name of a field": (new_way(the_node(), "notes", the_note(), by=Note().node),),
        "two not there": (
            new_owned(lost_row(), by=Row().node, order=Row().at),
            new_tree(new_define("sample.away", 1, Loop()).doctype, by=Loop().parent),
        ),
        "two dangling": (
            new_way(the_node(), "gone", lost_row(), by=Row().node),
            new_way(the_node(), "away", away_row(), by=Row().node),
        ),
        "two in revision 2": (
            new_owned(row_two(), by=Row().node, order=Row().at),
            new_tree(new_define("sample.node", 2, Node()).doctype, by=Node().parent),
        ),
        "way back to itself": (
            new_way(the_node(), "children", the_node(), by=Node().parent),
        ),
    }
    return declared[sample]


def text(value: object) -> object:
    """Give a text that is nothing but a text; anything else shows as what it is."""
    return value if type(value) is str else ("no plain text", value)


def here_is(one: object, doctypes: dict[str, AnyDocType]) -> object:
    """Give the key of a DocType that is the very one of the registry."""
    for key, mine in doctypes.items():
        if one is mine:
            return key
    return ("not a DocType of the registry", one)


def row(one: object, doctypes: dict[str, AnyDocType]) -> object:
    if type(one) is Connection:
        bond = one.bond.value if type(one.bond) is Bond else ("no bond", one.bond)
        return (
            here_is(one.start, doctypes),
            text(one.by),
            here_is(one.end, doctypes),
            text(bond),
            text(one.order),
            text(one.reverse),
        )
    if type(one) is Inactive:
        start = here_is(one.start, doctypes)
        return (start, text(one.by), text(gives(lambda: one.target)), text(one.reverse))
    return ("neither a connection nor inactive", one)


def rows(many: object, doctypes: dict[str, AnyDocType]) -> object:
    if type(many) is not tuple:
        return ("no tuple", many)
    parts: tuple[object, ...] = many
    return [row(one, doctypes) for one in parts]


type Shown = tuple[list[tuple[str, ...]], list[tuple[str, ...]]]


@dataclass
class Asked:
    """A graph that was made, with what it was made of and what the paper says."""

    made: Graph
    registry: Registry
    doctypes: dict[str, AnyDocType]
    expected: Shown

    def differs(self) -> list[object]:
        """Ask for all it has, and for what points to each DocType."""
        made = self.made
        links, gone = self.expected
        answer = (
            type(made) is Graph and made.registry is self.registry,
            rows(made.links, gives(lambda: self.doctypes)),
            rows(made.inactive, gives(lambda: self.doctypes)),
        )
        wrong: list[object] = []
        if answer != (True, links, gone):
            wrong.append((self.expected, answer))
        for key, doctype in gives(lambda: self.doctypes).items():
            found = gives(made.pointing_to, doctype)
            ending = [one for one in links if gives(lambda: one[2] == key)]  # noqa: B023  # called at once, in the loop
            same = [id(one) for one in made.links if one.end is doctype]
            told = rows(found, gives(lambda: self.doctypes))
            if told != ending or [id(one) for one in found] != same:
                wrong.append(("pointing_to", key, ending, told))
        return wrong


@dataclass(frozen=True)
class Place:
    """A registry, its DocTypes by their keys, and what may be absent."""

    registry: Registry
    doctypes: dict[str, AnyDocType]
    absent: frozenset[str]


class Side:
    """Ask graphs; the one before is asked again after the next one is made."""

    def __init__(self) -> None:
        self.before: Asked | None = None
        self.count = 0
        self.made = 0
        self.wrong: list[object] = []

    def ask(
        self,
        case: object,
        given: tuple[Structure, ...],
        place: Place,
        expected: str | Shown,
    ) -> None:
        registry, absent = place.registry, place.absent
        self.count += 1
        answer = said(Graph, registry, given, absent)
        if isinstance(expected, str) or answer != "made":
            if answer != f"DefinitionError: {expected}":
                self.wrong.append((case, expected, answer))
            return
        self.made += 1
        graph = gives(Graph, registry, given, absent)
        asked = Asked(graph, registry, gives(lambda: place.doctypes), expected)
        self.wrong += [(case, one) for one in asked.differs()]
        if self.before is not None:
            self.wrong += [
                (case, "the one before", one) for one in self.before.differs()
            ]
        self.before = asked


def compared(
    case: Case,
    given: tuple[Structure, ...],
    here: tuple[Place, Place],
    side: Side,
) -> None:
    """Give every order of what is given; say what differs from the paper."""
    expected = reckoned(case)
    before = held_by(given)
    for turn, order in enumerate(permutations(given)):
        side.ask((case, turn), order, here[turn % 2], expected)
    if held_by(given) != before:
        side.wrong.append((case, "what was given stays as it was"))


def cases(alpha: tuple[str, str], beta: tuple[str, str]) -> list[tuple[str, str, str]]:
    """Give the ways back and what ``sample`` declares that go with two links.

    Every pair of links goes with every pair of ways back while ``sample`` declares
    nothing; what it declares goes with every pair of ways back for four pairs.
    """
    samples = SAMPLE if (alpha, beta) in PAIRS else SAMPLE[:1]
    return list(product(ALPHA_WAY, BETA_WAY, samples))


def test_the_small_world() -> None:
    marks = {
        (key, *link): mark(key, *link)
        for key, links in (("alpha.mark", ALPHA_LINK), ("beta.mark", BETA_LINK))
        for link in links
    }
    there = new_define("measure.point", 1, Point()).doctype
    side = Side()
    for measure, alpha, beta in product(MEASURE, ALPHA_LINK, BETA_LINK):
        mine, my_link = marks["alpha.mark", *alpha]
        theirs, their_link = marks["beta.mark", *beta]
        point = (new_owner("measure", (there,)),) if measure == "there" else ()
        absent = frozenset({"measure"} if measure == "absent, may be" else ())
        registries = {}
        kinds = {}
        for field_there in (False, True):
            node = node_more() if field_there else the_node()
            alphas = (mine, the_note()) if field_there else (mine,)
            row_of = the_row()
            every = [*alphas, theirs, node, row_of]
            every += [there] if measure == "there" else []
            kinds[field_there] = {gives(lambda: one.key): one for one in every}  # noqa: B023  # called at once, in the loop
            owners = (
                new_owner("alpha", alphas),
                new_owner("beta", (theirs,)),
                new_owner("sample", (node, row_of)),
                *point,
            )
            registries[field_there] = (
                Place(new_registry(owners), kinds[field_there], absent),
                Place(new_registry(owners[::-1]), kinds[field_there], absent),
            )
        backs = {
            "alpha": {
                name: new_way(
                    gives(lambda: about_point()[name]),  # noqa: B023  # called at once, in the loop
                    "notes",
                    mine,
                    by=my_link,
                )
                for name in ALPHA_WAY[1:]
            },
            "beta": {
                name: new_way(
                    gives(lambda: about_point()[name]),  # noqa: B023  # called at once, in the loop
                    "notes",
                    theirs,
                    by=their_link,
                )
                for name in BETA_WAY[1:]
            },
        }
        for alpha_way, beta_way, sample in cases(alpha, beta):
            given = structures_of(sample)
            if alpha_way:
                given += (backs["alpha"][alpha_way],)
            if beta_way:
                given += (backs["beta"][beta_way],)
            case = (measure, alpha, beta, alpha_way, beta_way, sample)
            field_there = sample == "name of a field"
            here = registries[field_there]
            compared(case, given, here, side)
    assert side.wrong[:3] == [], f"{len(side.wrong)} differ from the paper"
    assert (side.count, side.made) == (19224, 584), "the whole world was gone through"


# Two more worlds: two modules that may be absent at once, and three modules in a row.

#: Source, link and target; then the class that the link is written with.
type Stated = tuple[str, str, str, str]
#: Target, whole name, source, link, revision and class that a way back says.
type Said = tuple[str, str, str, str, int, str]
type Present = dict[str, tuple[int, str]]
STATES = ("there", "may", "may not")


def reckoned_apart(
    kinds: Present,
    there: set[str],
    may: set[str],
    links: list[Stated],
    ways: list[Said],
) -> str | Shown:
    """Say what has to come of optional links and ways back, after the paper."""
    names = Counter(f"{way[0]}.{way[1]}" for way in ways)
    twice = sorted(name for name, number in names.items() if number > 1)
    if twice:
        claim = sorted(
            {f"{way[2]}.{way[3]}" for way in ways if f"{way[0]}.{way[1]}" == twice[0]}
        )
        again = "" if len(claim) > 1 else "again "
        said = " and ".join(claim)  # never more than two in these worlds
        return f"{twice[0]}: must be there once, not {again}for {said}"
    for start, by, target, written in links:
        owner = target.partition(".")[0]
        if target not in kinds:
            if owner in there or owner not in may:
                return f"{start}.{by}: must have its target {target}"
        elif written not in (kinds[target][1], "any"):
            return f"{start}.{by}: must be written as the class of {target}"
    message = revisions_apart(kinds, ways) or classes_apart(kinds, links, ways)
    if message:
        return message
    backs = {(way[2], way[3]): way[1] for way in ways}
    active: list[tuple[str, ...]] = []
    inactive: list[tuple[str, ...]] = []
    for start, by, target, _ in links:
        back = backs.get((start, by), "")
        if target in kinds:
            active.append((start, by, target, "link", "", back))
        else:
            inactive.append((start, by, target, back))
    return active, inactive


def lowest_saying_of(ways: list[Said], key: str, number: int) -> str:
    """The same in these worlds, where a way back is told by its parts."""
    return min(
        f"{way[0]}.{way[1]}" for way in ways if way[0] == key and way[4] == number
    )


def revisions_apart(kinds: Present, ways: list[Said]) -> str:
    for key in sorted({way[0] for way in ways}):
        said_of = {way[4] for way in ways if way[0] == key}
        if key in kinds:
            others = sorted(said_of - {kinds[key][0]})
            if others:
                rule = f"must be described in revision {kinds[key][0]}"
                says = lowest_saying_of(ways, key, others[0])
                return f"{key}: {rule}, not {others[0]}, as {says} says"
        elif len(said_of) > 1:
            first, other = sorted(said_of)[:2]
            said = [
                f"{one}, as {lowest_saying_of(ways, key, one)} says"
                for one in (first, other)
            ]
            rule = f"must be described in one revision, not {said[0]}"
            return f"{key}: {rule}, and {said[1]}"
    return ""


def classes_apart(kinds: Present, links: list[Stated], ways: list[Said]) -> str:
    keys = {way[0] for way in ways} | {one[2] for one in links if one[2] not in kinds}
    for key in sorted(keys):
        said_of = [(f"{way[0]}.{way[1]}", way[5]) for way in ways if way[0] == key]
        if key in kinds:
            unlike = [name for name, cls in said_of if cls != kinds[key][1]]
            if unlike:
                rule = "must be described with the class that is in the registry"
                return f"{key}: {rule}, unlike {min(unlike)}"
            continue
        said_of += [
            (f"{start}.{by}", written)
            for start, by, target, written in links
            if target == key and written != "any"
        ]
        for (first, one), (second, other) in combinations(sorted(said_of), 2):
            if one != other:
                rule = "must be described with one class, not those of"
                return f"{key}: {rule} {first} and {second}"
    return ""


@cache
def Spot() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Spot(Record):
            __qualname__ = "Spot"
            at: Declared[int] = field(IntegerField())

        return Spot

    return gives(build)


@cache
def CLASSES() -> object:  # noqa: N802  # the name it has
    def build() -> object:
        return {
            "Point": Point(),
            "Spot": Spot(),
            "Other": Other(),
            "any": Record,
        }

    return gives(build)


def two_links(key: str, near: str, far: str) -> tuple[AnyDocType, object, object]:
    """Declare a record with a link to ``measure.point`` and one to ``survey.point``."""

    def build() -> tuple[AnyDocType, object, object]:
        first, second = CLASSES()[near], CLASSES()[far]

        class Two(Record):
            near: Declared[Ref[first] | None] = field(
                Nullable(Link("measure.point", Ref[first])), default=None
            )
            far: Declared[Ref[second] | None] = field(
                Nullable(Link("survey.point", Ref[second])), default=None
            )

        return new_define(key, 1, Two).doctype, Two.near, Two.far

    return gives(build)


def one_link(key: str, target: str, written: str) -> tuple[AnyDocType, object]:
    def build() -> tuple[AnyDocType, object]:
        cls = CLASSES()[written]

        class Step(Record):
            next: Declared[Ref[cls] | None] = field(
                Nullable(Link(target, Ref[cls])), default=None
            )

        return new_define(key, 1, Step).doctype, Step.next

    return gives(build)


def spoken(target: str, revision: int, written: str) -> AnyDocType:
    """A DocType as a structure describes it."""
    return new_define(target, revision, CLASSES()[written]).doctype


@dataclass(frozen=True)
class World:
    """The modules of a case, and what may be absent."""

    owners: tuple[Owner, ...]
    doctypes: dict[str, AnyDocType]
    absent: frozenset[str]


def both_orders(
    side: Side,
    case: object,
    given: tuple[Structure, ...],
    world: World,
    expected: str | Shown,
) -> None:
    before = held_by(given)
    for turn, order in enumerate((given, gives(lambda: given[::-1]))):
        owners = world.owners[::-1] if turn else world.owners
        place = Place(new_registry(owners), gives(lambda: world.doctypes), world.absent)
        side.ask((case, turn), order, place, expected)
    if held_by(given) != before:
        side.wrong.append((case, "what was given stays as it was"))


#: What a module says of the other's DocType in a way back: revision and class.
ABSENT_WAYS: dict[tuple[str, str], tuple[tuple[int, str] | None, ...]] = {
    ("alpha", "measure"): (None, (1, "Point"), (2, "Point"), (1, "Other")),
    ("beta", "measure"): (None, (1, "Point")),
    ("alpha", "survey"): (None, (2, "Spot")),
    ("beta", "survey"): (None, (2, "Spot"), (3, "Spot"), (2, "Point")),
}


def test_the_small_world_of_two_absent_owners() -> None:
    side = Side()
    points = {
        "measure": spoken("measure.point", 1, "Point"),
        "survey": spoken("survey.point", 2, "Spot"),
    }
    mine, my_near, my_far = two_links("alpha.two", "Point", "Spot")
    betas = {
        (near, far): two_links("beta.two", near, far)
        for near, far in product(("Point", "Other"), ("Spot", "Point"))
    }
    for states, written in product(product(STATES, STATES), betas):
        theirs, their_near, their_far = betas[written]
        state = dict(zip(("measure", "survey"), states, strict=True))
        there = {"alpha", "beta"} | {name for name in state if state[name] == "there"}
        may = {name for name in state if state[name] == "may"}
        owners = (new_owner("alpha", (mine,)), new_owner("beta", (theirs,)))
        owners += tuple(
            new_owner(name, (points[name],))
            for name in ("measure", "survey")
            if name in there
        )
        doctypes = {"alpha.two": mine, "beta.two": theirs}
        kinds: Present = {"alpha.two": (1, "Two"), "beta.two": (1, "Two")}
        for name in there & set(points):
            doctypes[f"{name}.point"] = points[name]
            kinds[f"{name}.point"] = (1, "Point") if name == "measure" else (2, "Spot")
        links = [
            ("alpha.two", "near", "measure.point", "Point"),
            ("alpha.two", "far", "survey.point", "Spot"),
            ("beta.two", "near", "measure.point", written[0]),
            ("beta.two", "far", "survey.point", written[1]),
        ]
        declared = {"alpha": (mine, my_near, my_far)}
        declared["beta"] = (theirs, their_near, their_far)
        choices: list[list[tuple[Said, Structure] | None]] = []
        for (module, name), values in ABSENT_WAYS.items():
            source, near, far = declared[module]
            by, link = (near, "near") if name == "measure" else (far, "far")
            one_of: list[tuple[Said, Structure] | None] = [None]
            for revision, cls in filter(None, values):
                way = (f"{name}.point", f"{module}.twos", f"{module}.two", link)
                about = spoken(f"{name}.point", revision, cls)
                back = new_way(about, "twos", source, by=by)
                one_of.append(((*way, revision, cls), back))
            choices.append(one_of)
        for chosen in product(*choices):
            ways = [one[0] for one in chosen if one]
            given = tuple(one[1] for one in chosen if one)
            expected = reckoned_apart(kinds, there, may, links, ways)
            case = (states, written, ways)
            both_orders(
                side, case, given, World(owners, doctypes, frozenset(may)), expected
            )
    assert side.wrong[:3] == [], f"{len(side.wrong)} differ from the paper"
    assert (side.count, side.made) == (4608, 162), "the whole world was gone through"


def said_twice(
    way: Said, make: Callable[[], Structure]
) -> list[tuple[list[Said], tuple[Structure, ...]]]:
    """Give a way back: not said, said, the same twice, and two equal ones."""
    once = make()
    return [
        ([], ()),
        ([way], (once,)),
        ([way, way], (once, once)),
        ([way, way], (once, make())),
    ]


def test_the_small_world_of_three_modules_in_a_row() -> None:
    side = Side()
    point = spoken("measure.point", 1, "Point")
    firsts = {cls: one_link("alpha.step", "beta.step", cls) for cls in ("any", "Other")}
    seconds = {
        cls: one_link("beta.step", "measure.point", cls) for cls in ("Point", "Other")
    }
    for beta, measure, first, second in product(STATES, STATES, firsts, seconds):
        mine, my_link = firsts[first]
        theirs, their_link = seconds[second]
        state = {"beta": beta, "measure": measure}
        there = {"alpha"} | {name for name in state if state[name] == "there"}
        may = {name for name in state if state[name] == "may"}
        doctypes = {"alpha.step": mine}
        kinds: Present = {"alpha.step": (1, "Step")}
        owners = (new_owner("alpha", (mine,)),)
        links = [("alpha.step", "next", "beta.step", first)]
        if "beta" in there:
            doctypes["beta.step"] = theirs
            kinds["beta.step"] = (1, "Step")
            owners += (new_owner("beta", (theirs,)),)
            links.append(("beta.step", "next", "measure.point", second))
        if "measure" in there:
            doctypes["measure.point"] = point
            kinds["measure.point"] = (1, "Point")
            owners += (new_owner("measure", (point,)),)
        about = ("beta.step", "alpha.users", "alpha.step", "next", 1, "Step")
        chain = said_twice(about, partial(new_way, theirs, "users", mine, by=my_link))
        end = ("measure.point", "beta.users", "beta.step", "next", 1, "Point")
        ends = said_twice(end, partial(new_way, point, "users", theirs, by=their_link))
        for one, other in product(
            chain,
            ends if "beta" in there else gives(lambda: ends[:1]),  # noqa: B023  # called at once, in the loop
        ):
            ways, given = one[0] + other[0], one[1] + other[1]
            expected = reckoned_apart(kinds, there, may, links, ways)
            case = (beta, measure, first, second, ways)
            both_orders(
                side, case, given, World(owners, doctypes, frozenset(may)), expected
            )
    assert side.wrong[:3] == [], f"{len(side.wrong)} differ from the paper"
    assert (side.count, side.made) == (576, 56), "the whole world was gone through"


# Equality. Graphs of the three worlds, their connections and their inactive links.

LINK_FIELDS = ("start", "by", "end", "bond", "order", "reverse")
GONE_FIELDS = ("start", "by", "target", "reverse")
GRAPH_FIELDS = ("registry", "links", "inactive")


@cache
def Ranked() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Ranked(Record):
            """A row with two fields that can order it."""

            __qualname__ = "Ranked"

            node: Declared[Ref[Node()]] = field(Link("sample.node", Ref[Node()]))
            at: Declared[int] = field(IntegerField())
            rank: Declared[int] = field(IntegerField())

        return Ranked

    return gives(build)


type Declaration = tuple[AnyDocType, object]


@cache
def declared_once() -> tuple[
    Declaration, Declaration, Declaration, Declaration, Declaration
]:
    """Declare each record once, so that two calls make equal things apart."""
    step, step_by = one_link("alpha.step", "beta.step", "any")
    two, near, _ = two_links("alpha.two", "Point", "Spot")
    return (
        mark("alpha.mark", "null", "right"),
        mark("beta.mark", "null", "any"),
        (step, step_by),
        one_link("beta.step", "measure.point", "Point"),
        (two, near),
    )


def anew(one: AnyDocType) -> AnyDocType:
    return new_define(gives(lambda: one.key), one.revision, one.record).doctype


def made_of(
    owners: tuple[Owner, ...],
    given: tuple[Structure, ...] = (),
    absent: tuple[str, ...] = (),
) -> Graph:
    return gives(Graph, new_registry(owners), given, frozenset(absent))


def graphs_of_the_worlds() -> list[Graph]:
    """Give real graphs, some differing in one thing only. Every call makes all anew."""
    mine, theirs, first, second, paired = declared_once()
    alpha, my_link = anew(mine[0]), mine[1]
    beta, their_link = anew(theirs[0]), theirs[1]
    node, row_of = the_node(), new_define("sample.row", 1, Ranked()).doctype
    sample = new_owner("sample", (node, row_of))
    modules = (new_owner("alpha", (alpha,)), new_owner("beta", (beta,)), sample)
    point = spoken("measure.point", 1, "Point")
    there = (*modules, new_owner("measure", (point,)))
    by_rank = new_owned(row_of, by=Ranked().node, order=Ranked().rank)
    by_at = new_owned(row_of, by=Ranked().node, order=Ranked().at)
    back = new_way(spoken("measure.point", 1, "Point"), "notes", alpha, by=my_link)
    other = new_way(spoken("measure.point", 1, "Point"), "notes", beta, by=their_link)
    step, step_by = anew(first[0]), first[1]
    next_step = anew(second[0])
    chain = (new_owner("alpha", (step,)),)
    with_beta = (*chain, new_owner("beta", (next_step,)))
    users = new_way(next_step, "users", step, by=step_by)
    two, near = anew(paired[0]), paired[1]
    pair = (new_owner("alpha", (two,)),)
    twos = new_way(spoken("measure.point", 1, "Point"), "twos", two, by=near)
    absent = ("measure",)
    return [
        made_of(there),
        made_of((*there, new_owner("gamma", ()))),
        made_of(there, (new_tree(node, by=Node().parent),)),
        made_of(there, (new_way(node, "kids", row_of, by=Ranked().node),)),
        made_of(there, (by_at,)),
        made_of(there, (by_rank,)),
        made_of(there, (back,)),
        made_of(there, (other,)),
        made_of(modules, absent=absent),
        made_of(modules, (back,), absent),
        made_of(modules, (other,), absent),
        made_of(chain, absent=("beta",)),
        made_of((*chain, new_owner("measure", (point,))), absent=("beta",)),
        made_of(chain, (users,), ("beta",)),
        made_of(with_beta, absent=absent),
        made_of(with_beta, (users,), absent),
        made_of(pair, absent=("measure", "survey")),
        made_of(pair, (twos,), ("measure", "survey")),
    ]


def said_of(doctype: AnyDocType) -> tuple[str, int, int]:
    return gives(lambda: doctype.key), doctype.revision, id(doctype.record)


def parts_of(made: Graph) -> tuple[object, object, object]:
    """Read every field of a graph into plain things."""
    owners = tuple(
        (owner.name, tuple(said_of(one) for one in gives(lambda: owner.doctypes)))  # noqa: B023  # called at once, in the loop
        for owner in made.registry.owners
    )
    active = tuple(
        (
            said_of(one.start),
            one.by,
            said_of(one.end),
            one.bond.value,
            one.order,
            one.reverse,
        )
        for one in made.links
    )
    gone = tuple(
        (said_of(one.start), one.by, gives(lambda: one.target), one.reverse)  # noqa: B023  # called at once, in the loop
        for one in made.inactive
    )
    return owners, active, gone


def test_graphs_are_equal_exactly_if_their_parts_are() -> None:
    graphs, again = graphs_of_the_worlds(), graphs_of_the_worlds()
    every = [*graphs, *again]
    wrong = []
    for (at, one), (to, two) in product(enumerate(every), repeat=2):
        same = parts_of(one) == parts_of(two)
        told = gives(lambda: (one == two, one != two, len({one, two})))  # noqa: B023  # called at once, in the loop
        if told != (same, not same, 1 if same else 2):
            wrong.append((at, to, same, told))
        if same and gives(hash, one) != gives(hash, two):
            wrong.append((at, to, "one hash"))
    assert wrong[:3] == [], f"{len(wrong)} pairs"
    count = gives(lambda: len({*every}))
    assert count == len(graphs), "no two of the list have the same parts"


def differs_in(one: object, other: object, names: tuple[str, ...]) -> list[str]:
    return [
        name
        for name in names
        if gives(lambda: getattr(one, name) != getattr(other, name))  # noqa: B023  # called at once, in the loop
    ]


def unequal(one: object, other: object) -> None:
    __tracebackhide__ = True
    equal = gives(lambda: (one == other, other == one))
    assert equal == (False, False)
    unlike = gives(lambda: (one != other, other != one))
    assert unlike == (True, True)
    count = gives(lambda: len({one, other}))
    assert count == 2


@pytest.mark.parametrize(
    ("first", "second", "name"),
    [(0, 1, "registry"), (0, 2, "links"), (8, 9, "inactive")],
)
def test_two_graphs_that_differ_in_one_field(
    first: int, second: int, name: str
) -> None:
    graphs = graphs_of_the_worlds()
    one, other = gives(lambda: graphs[first]), gives(lambda: graphs[second])
    assert differs_in(one, other, GRAPH_FIELDS) == [name]
    unequal(one, other)


def test_connections_and_inactive_links_that_differ_in_one_field() -> None:
    graphs = graphs_of_the_worlds()
    link = gives(lambda: graphs[0].links[-1])
    gone = gives(lambda: graphs[8].inactive[0])
    node = new_define("sample.node", 2, Node()).doctype
    start = new_define("sample.row", 2, Ranked()).doctype
    values: dict[str, object] = {
        "start": start,
        "by": "other",
        "end": node,
        "bond": Bond.PARENT,
        "order": "at",
        "reverse": "kids",
        "target": "survey.point",
    }
    for one, names in ((link, LINK_FIELDS), (gone, GONE_FIELDS)):
        for name in names:
            other = gives(replace, one, **{name: values[name]})
            got = differs_in(one, other, names)
            want = [name]
            assert got == want
            unequal(one, other)
        apart = gives(replace, one)
        assert apart is not one
        got = (one == apart, apart == one, len({one, apart}))
        want = (True, True, 1)
        assert got == want
        got = gives(hash, one)
        want = gives(hash, apart)
        assert got == want


def test_what_a_graph_its_connections_and_inactive_links_show() -> None:
    graphs = graphs_of_the_worlds()
    shown = (
        (gives(lambda: graphs[0].links[0]), LINK_FIELDS),
        (gives(lambda: graphs[8].inactive[0]), GONE_FIELDS),
        (gives(lambda: graphs[0]), GRAPH_FIELDS),
    )
    for one, names in shown:
        got = tuple(part.name for part in fields(type(one)))
        assert got == names
        parts = ", ".join(
            f"{gives(lambda: name)}={read(one, name)!r}"  # noqa: B023  # called at once, in the loop
            for name in names
        )
        got = gives(repr, one)
        want = f"{type(one).__name__}({parts})"
        assert got == want
