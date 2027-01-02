"""Everything that may come in (``lets_in``), at every place where the graph takes it.

The table of DEC-026 (2) for K08b; ``docs/kernel-plan/evidence/K08b.md`` says which
test holds which cell. Every expected answer is worked out here from names.
"""

from functools import cache
from itertools import combinations, product

import lets_in
import pytest
from fixed import gives, said

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.graph import Bond, Graph, check_waits
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree

HERE = "sample.node"
HOME = "hub.home"


@cache
def branch(key: str, twin: str = "") -> type[Record]:
    """A record with a link to itself, one to the home and a number; a twin too."""

    def build() -> type[Record]:
        class Branch(Record):
            __doc__ = twin
            home: Declared[Ref[Record]] = field(Link(HOME, Ref[Record]))
            at: Declared[int] = field(IntegerField())
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link(key, Ref[Record])), default=None
            )

        return Branch

    return gives(build)


@cache
def plain_record() -> type[Record]:
    def build() -> type[Record]:
        class Home(Record):
            at: Declared[int] = field(IntegerField())

        return Home

    return gives(build)


@cache
def pointer(link: Link[Record], default: object = None) -> type[Record]:
    """A record at the top level, as it says of itself, with one optional link."""

    def build() -> type[Record]:
        class Quoter(Record):
            __qualname__ = "Quoter"
            near: Declared[Ref[Record] | None] = field(Nullable(link), default=default)

        return Quoter

    return gives(build)


@cache
def pointer_of(written: str) -> type[Record]:
    """The same with a link of the list, its type written as the link has it."""

    def build() -> type[Record]:
        node = lets_in.node()
        link = gives(lets_in.links)[written]
        if written == "record":
            return pointer(link)
        if written == "class":

            class ByClass(Record):
                __qualname__ = "Quoter"
                near: Declared[Ref[node] | None] = field(Nullable(link), default=None)

            return ByClass

        class ByName(Record):
            __qualname__ = "Quoter"
            near: Declared[Ref["Node"] | None] = field(  # noqa: F821  # as the list has it
                Nullable(link), default=None
            )

        return ByName

    return gives(build)


@cache
def mark(key: str, at: str = "") -> type[Record]:
    """One record for each module that has one: a class has one key."""

    def build() -> type[Record]:
        class Mark(Record):
            __doc__ = at

            near: Declared[Ref[Record] | None] = field(
                Nullable(Link(key, Ref[Record])), default=None
            )

        return Mark

    return gives(build)


def made_of(
    key: str, record: type[Record], revision: int = 1, schema: Schema | None = None
) -> AnyDocType:
    return gives(define, key, revision, record, schema=schema).doctype


def family(key: str = HERE) -> dict[str, AnyDocType]:
    """The forms of ``lets_in.doctypes``, of a record that has links."""
    record = branch(key)
    with_more = {
        "extended": gives(lets_in.extended, record, "hr", "notes"),
        "extended otherwise": gives(lets_in.extended, record, "hr", "x"),
        "other source": gives(lets_in.extended, record, "custom", "notes"),
        "other default": gives(lets_in.extended, record, "hr", "notes", default=2),
        "other setting": gives(lets_in.extended, record, "hr", "notes", lowest=1),
    }
    found = {
        name: made_of(key, record, schema=schema) for name, schema in with_more.items()
    }
    found["plain"] = made_of(key, record)
    for revision in (2, 9, 10):
        found[f"revision {revision}"] = made_of(key, record, revision)
    found["another class"] = made_of(key, branch(key, "twin"))
    got = set(found)
    want = set(gives(lets_in.doctypes))
    assert got == want, "the list has grown"
    return found


def counted(name: str) -> tuple[int, str]:
    """What makes a form itself: its revision and its record, not its schema."""
    revision = {"revision 2": 2, "revision 9": 9, "revision 10": 10}.get(name, 1)
    return revision, "other" if name == "another class" else "first"


def told(where: str, rule: str) -> str:
    return f"DefinitionError: {where}: {rule}"


#: How a structure at each place is named: a way back whole, others by the link.
NAMED: dict[str, str] = {
    "way target": f"{HERE}.ref.marks",
    "tree": f"{HERE}.up",
    "owned": f"{HERE}.home",
    "way source": f"{HOME}.sample.branches",
    "way to itself": f"{HERE}.kids",
}


def differs(held: str, given: str, place: str) -> str | None:
    """What a structure about ``given`` is told where the registry has ``held``."""
    (mine, my_class), (other, other_class) = counted(held), counted(given)
    if mine != other:
        rule = f"must be described in revision {mine}, not {other}"
        return told(HERE, f"{rule}, as {NAMED[place]} says")
    if my_class != other_class:
        rule = "must be described with the class that is in the registry"
        return told(HERE, f"{rule}, unlike {NAMED[place]}")
    return None


def graph(
    owners: tuple[Owner, ...],
    structures: tuple[Structure, ...] = (),
    absent: frozenset[str] = frozenset(),
) -> Graph:
    made = gives(Graph, gives(Registry, owners), structures, absent)
    assert type(made) is Graph
    return made


def asked(made: Graph, one: AnyDocType) -> list[tuple[str, str]]:
    return [
        (gives(lambda: link.start.key), link.by)  # noqa: B023  # called at once, in the loop
        for link in gives(made.pointing_to, one)
    ]


def seen(made: Graph) -> list[tuple[str, str, str, str, str]]:
    """Each link of one start: by, bond, order, way back; inactive ones too."""
    links = [
        (gives(lambda: at.start.key), at.by, at.bond.value, at.order, at.reverse)  # noqa: B023  # called at once, in the loop
        for at in made.links
    ]
    gone = [
        (gives(lambda: at.start.key), at.by, "inactive", "", at.reverse)  # noqa: B023  # called at once, in the loop
        for at in made.inactive
    ]
    return sorted(links + gone)


# The places. ``pointing`` says whether the registry holds a mark that links there.

PLACES = ("asked", "way target", "tree", "owned", "way source", "way to itself")
#: Only these take a DocType without links, so ``lets_in.doctypes`` itself.
BARE_PLACES = ("asked", "way target")
PRESENCE = ("there", "there, listed", "may be absent", "absent")


def structures_at(place: str, given: AnyDocType) -> tuple[Structure, ...]:
    record = given.record
    home = made_of(HOME, plain_record())
    if place == "way target":
        source = made_of("ref.mark", mark(HERE))
        return (gives(Reverse, given, "marks", source, by=vars(mark(HERE))["near"]),)
    if place == "tree":
        return (gives(Tree, given, by=vars(record)["up"]),)
    if place == "owned":
        by, order = vars(record)["home"], vars(record)["at"]
        return (gives(Owned, given, by=by, order=order),)
    if place == "way source":
        return (gives(Reverse, home, "branches", given, by=vars(record)["home"]),)
    if place == "way to itself":
        return (gives(Reverse, given, "kids", given, by=vars(record)["up"]),)
    return ()


def expected(place: str, presence: str, held: str, given: str) -> str:
    there = presence.startswith("there")
    if presence == "absent" and place in BARE_PLACES:
        return told("ref.mark.near", f"must have its target {HERE}")
    missing = told(HERE, "must be in the registry")
    if place == "asked":
        same = there and counted(held) == counted(given)
        return "made" if same else missing
    if there:
        return differs(held, given, place) or "made"
    called = "hub.home.sample.branches" if place == "way source" else f"{HERE}.kids"
    dangling = told(called, f"must have both ends, and {HERE} isn't there")
    return {"way target": "made", "tree": missing, "owned": missing}.get(
        place, dangling
    )


def said_in_a_link(place: str, made: Graph) -> None:
    """What a structure that is taken says of its link."""
    by_link = {(row[0], row[1]): row[2:] for row in seen(made)}
    if place == "tree":
        assert by_link[HERE, "up"] == ("parent", "", "")
    if place == "owned":
        assert by_link[HERE, "home"] == ("owner", "at", "")
    if place == "way source":
        assert by_link[HERE, "home"] == ("link", "", "sample.branches")
    if place == "way to itself":
        assert by_link[HERE, "up"] == ("link", "", "kids")
    if place == "way target":
        state = "link" if gives(lambda: made.inactive == ()) else "inactive"
        assert by_link["ref.mark", "near"] == (state, "", "ref.marks")


@pytest.mark.parametrize("presence", PRESENCE)
@pytest.mark.parametrize("whose", ["the list", "with links"])
def test_every_form_at_every_place(whose: str, presence: str) -> None:
    bare = whose == "the list"
    forms = gives(lets_in.doctypes) if bare else family()
    again = gives(lets_in.doctypes) if bare else family()
    places = BARE_PLACES if bare else PLACES
    there = presence.startswith("there")
    absent = frozenset({"sample"}) if presence in PRESENCE[1:3] else frozenset[str]()
    cells = 0
    for held, place in product(forms, places):
        owners = [gives(Owner, "hub", (made_of(HOME, plain_record()),))]
        if place in ("asked", "way target"):
            owners.append(gives(Owner, "ref", (made_of("ref.mark", mark(HERE)),)))
        if there:
            owners.append(gives(Owner, "sample", (forms[held],)))
        registry = gives(Registry, tuple(owners))
        givens = [("the same object", held, forms[held])]
        givens += [(name, name, one) for name, one in again.items()]
        for label, name, given in givens:
            want = expected(place, presence, held, name)
            structures = structures_at(place, given)
            cell = (held, label, place)
            if place == "asked" and presence != "absent":
                made = gives(Graph, registry, (), absent)
                got = said(made.pointing_to, given)
                assert got == want, cell
                if want == "made":
                    ends = [("ref.mark", "near")] + ([] if bare else [(HERE, "up")])
                    assert asked(made, given) == ends, cell
            else:
                got = said(Graph, registry, structures, absent)
                assert got == want, cell
                if want == "made":
                    said_in_a_link(place, gives(Graph, registry, structures, absent))
            cells += 1
    assert cells == len(forms) * len(places) * (len(again) + 1)
    assert cells > 0


@pytest.mark.parametrize(
    ("held", "given"), [("plain", "extended"), ("extended", "plain")]
)
@pytest.mark.parametrize("place", PLACES)
def test_the_extended_and_the_plain_doctype_are_one(
    held: str, given: str, place: str
) -> None:
    forms = family()
    owners = (
        gives(Owner, "hub", (made_of(HOME, plain_record()),)),
        gives(Owner, "ref", (made_of("ref.mark", mark(HERE)),)),
        gives(Owner, "sample", (gives(lambda: forms[held]),)),
    )
    made = graph(owners, structures_at(place, gives(lambda: forms[given])))
    said_in_a_link(place, made)
    got = asked(made, gives(lambda: forms[given]))
    want = [("ref.mark", "near"), (HERE, "up")]
    assert got == want


# Two sayings, each in every form.


def two_ways(
    one: AnyDocType, other: AnyDocType, key: str = HERE
) -> tuple[Structure, ...]:
    return tuple(
        gives(
            Reverse,
            about,
            "marks",
            made_of(f"{gives(lambda: at)}.mark", mark(key, at)),  # noqa: B023  # called at once, in the loop
            by=vars(mark(key, at))["near"],
        )
        for at, about in (("aa", one), ("bb", other))
    )


def two_marks() -> tuple[Owner, ...]:
    def build() -> tuple[Owner, ...]:
        return tuple(
            Owner(at, (made_of(f"{at}.mark", mark(HERE, at)),)) for at in ("aa", "bb")
        )

    return gives(build)


def test_two_forms_said_of_an_absent_doctype() -> None:
    first, second = gives(lets_in.doctypes), gives(lets_in.doctypes)
    registry = gives(Registry, two_marks())
    may = frozenset({"sample"})
    answers = set[str]()
    for one, other in product(first, second):
        (a, a_class), (b, b_class) = counted(one), counted(other)
        if a != b:
            low, high = sorted((a, b))
            at = ("aa", "bb") if a < b else ("bb", "aa")
            rule = f"must be described in one revision, not {low}, as {HERE}.{at[0]}"
            want = told(
                HERE, f"{rule}.marks says, and {high}, as {HERE}.{at[1]}.marks says"
            )
        elif a_class != b_class:
            who = f"{HERE}.aa.marks and {HERE}.bb.marks"
            want = told(HERE, f"must be described with one class, not those of {who}")
        else:
            want = "made"
        given = two_ways(first[one], second[other])
        got = said(Graph, registry, given, may)
        assert got == want, (one, other)
        answers.add(want)
    assert len(answers) > 3
    assert "made" in answers


@pytest.mark.parametrize("held", ["plain", "revision 2", "another class"])
def test_two_forms_said_of_a_doctype_that_is_there(held: str) -> None:
    forms, others = family(), family()
    registry = gives(
        Registry,
        (
            gives(Owner, "hub", (made_of(HOME, plain_record()),)),
            gives(Owner, "sample", (gives(lambda: forms[held]),)),
        ),
    )
    answers = set[str]()
    for one, other in product(forms, others):
        tree = structures_at("tree", gives(lambda: forms[one]))  # noqa: B023  # called at once, in the loop
        given = (*tree, *structures_at("way source", gives(lambda: others[other])))  # noqa: B023  # called at once, in the loop
        # The way back's name is the lower one, so it is asked first.
        sayings = ((other, "way source"), (one, "tree"))
        wrong = [at for at in sayings if counted(at[0])[0] != counted(held)[0]]
        if wrong:
            want = differs(held, *min(wrong, key=lambda at: counted(at[0])[0]))
        else:
            want = differs(held, *sayings[0]) or differs(held, *sayings[1]) or "made"
        got = said(Graph, registry, given)
        assert got == want, (one, other)
        answers.add(str(want))
    assert "made" in answers
    assert len(answers) > 2


# Counts: none to three.

REVISIONS = (1, 2, 9, 10)


@pytest.mark.parametrize("there", [0, 1, 2], ids=["absent", "revision 1", "2"])
def test_none_to_three_revisions_said_of_one_key(there: int) -> None:
    modules = ("aa", "bb", "cc")
    marks = tuple(made_of(f"{at}.mark", mark(HERE, at)) for at in modules)
    owners = [gives(Owner, at, (one,)) for at, one in zip(modules, marks, strict=True)]
    if there:
        owners.append(gives(Owner, "sample", (made_of(HERE, plain_record(), there),)))
    registry = gives(Registry, tuple(owners))
    may = frozenset[str]() if there else frozenset({"sample"})
    cases = 0
    for count in lets_in.HOW_MANY:
        for said_of in product(REVISIONS, repeat=count):
            given = tuple(
                gives(
                    Reverse,
                    made_of(HERE, plain_record(), revision),
                    "marks",
                    source,
                    by=vars(mark(HERE, at))["near"],
                )
                for revision, source, at in zip(said_of, marks, modules, strict=False)
            )
            wrong = sorted(set(said_of) - {there})
            saying = list(zip(said_of, modules, strict=False))
            says = {
                number: f"{HERE}.{min(at for n, at in saying if n == number)}.marks"
                for number in wrong
            }
            if there and wrong:
                rule = f"must be described in revision {there}, not {wrong[0]}"
                want = told(HERE, f"{rule}, as {says[wrong[0]]} says")
            elif not there and len(wrong) > 1:
                low, high = wrong[:2]
                rule = f"must be described in one revision, not {low}, as {says[low]}"
                want = told(HERE, f"{rule} says, and {high}, as {says[high]} says")
            else:
                want = "made"
            got = said(Graph, registry, given, may)
            assert got == want, said_of
            cases += 1
    assert cases == 1 + 4 + 16 + 64


def claimer(written: type[Record], at: str) -> type[Record]:
    """A record of one module whose link says this class."""

    def build() -> type[Record]:
        class Claim(Record):
            __doc__ = at
            near: Declared[Ref[written] | None] = field(
                Nullable(Link(HERE, Ref[written])), default=None
            )

        return Claim

    return gives(build)


def test_none_to_three_classes_said_of_one_absent_key() -> None:
    classes = {
        "first": gives(lets_in.node),
        "second": gives(lets_in.other_node),
        "any": Record,
    }
    answers = set[str]()
    for count in lets_in.HOW_MANY:
        for written in product(classes, repeat=count):
            modules = ("aa", "bb", "cc")[:count]
            owners = tuple(
                gives(Owner, at, (made_of(f"{at}.mark", claimer(classes[one], at)),))
                for at, one in zip(modules, written, strict=True)
            )
            claims = [
                (f"{at}.mark.near", one)
                for at, one in zip(modules, written, strict=True)
                if one != "any"
            ]
            differing = [
                f"{a} and {b}" for (a, x), (b, y) in combinations(claims, 2) if x != y
            ]
            want = "made"
            if differing:
                rule = f"must be described with one class, not those of {differing[0]}"
                want = told(HERE, rule)
            registry = gives(Registry, owners)
            may = frozenset({"sample"})
            got = said(Graph, registry, (), may)
            assert got == want, written
            answers.add(want)
    assert len(answers) > 2


@pytest.mark.parametrize("count", lets_in.HOW_MANY)
def test_none_to_three_of_one_name_for_a_quoted_name(count: int) -> None:
    # With none, the record under the key is not called that.
    called = "Node" if count else "Other"
    named = []
    for _ in range(max(count, 1)):

        def classes() -> type:
            def build() -> type:
                class Node(Record):
                    __qualname__ = called
                    at: Declared[int] = field(IntegerField())

                return Node  # noqa: B023  # called at once, in the loop

            return gives(build)

        Node = classes()  # noqa: N806  # the names the records have

        named.append(Node)
    held = tuple(
        made_of(HERE if not at else f"{HERE}{at}", record)
        for at, record in enumerate(named)
    )
    quoter = made_of("ref.mark", pointer_of("quoted"))
    registry = gives(
        Registry, (gives(Owner, "sample", held), gives(Owner, "ref", (quoter,)))
    )
    refusal = told("ref.mark.near", f"must be written as the class of {HERE}")
    got = said(Graph, registry)
    want = "made" if count == 1 else refusal
    assert got == want


def with_added(fields: tuple[Member, ...]) -> Schema:
    """The plain record's schema with these added; none added is the own one."""

    def build() -> Schema:
        own = schema_of(plain_record())
        if not fields:
            return own
        return gives(own.extended, "hr", gives(Schema, "Added", fields))

    return gives(build)


@pytest.mark.parametrize("count", lets_in.HOW_MANY)
def test_none_to_three_of_each_thing_that_is_given(count: int) -> None:
    names = ("a", "b", "c")[:count]
    empty = graph(tuple(gives(Owner, at, ()) for at in names))
    got = gives(lambda: (empty.links, empty.inactive))
    want_2 = ((), ())
    assert got == want_2
    records = tuple(made_of(f"sample.{at}", plain_record_of(at)) for at in names)
    many = graph((gives(Owner, "sample", records),))
    assert [asked(many, one) for one in records] == [[]] * count
    # Links of one record to one absent key, with as many names that may be absent.
    fields = tuple(
        gives(
            lambda: Member(at, Nullable(Link(f"{at}.point", Ref[Record])), default=None)  # noqa: B023  # called at once, in the loop
        )
        for at in names
    )
    carrier = made_of(HERE, plain_record(), schema=with_added(fields))
    waiting = graph((gives(Owner, "sample", (carrier,)),), absent=frozenset(names))
    got = [(gone.by, gives(lambda: gone.target)) for gone in waiting.inactive]  # noqa: B023  # called at once, in the loop
    want_2 = [(f"hr.{at}", f"{at}.point") for at in names]
    assert got == want_2
    # Links that end at one DocType.
    to_one = tuple(
        gives(lambda: Member(at, Nullable(Link(HERE, Ref[Record])), default=None))  # noqa: B023  # called at once, in the loop
        for at in names
    )
    target = made_of(HERE, plain_record(), schema=with_added(to_one))
    made = graph((gives(Owner, "sample", (target,)),))
    assert asked(made, target) == [(HERE, f"hr.{at}") for at in names]
    # One tree said so often is one; an owned row said twice is K07b's refusal.
    home = gives(Owner, "hub", (made_of(HOME, plain_record()),))
    node = gives(lambda: family()["plain"])
    owners = (home, gives(Owner, "sample", (node,)))
    trees = tuple(gives(lambda: structures_at("tree", node)[0]) for _ in names)
    bonds = {link.by: link.bond for link in graph(owners, trees).links}
    assert bonds["up"] is (Bond.PARENT if count else Bond.LINK)
    rows = tuple(gives(lambda: structures_at("owned", node)[0]) for _ in names)
    rule = f"must be owned once, not again by {HERE}.home to {HOME}"
    want = told(HERE, rule) if count > 1 else "made"
    got = said(Graph, gives(Registry, owners), rows)
    assert got == want


@cache
def plain_record_of(name: str) -> type[Record]:
    def build() -> type[Record]:
        class Named(Record):
            __doc__ = name
            at: Declared[int] = field(IntegerField())

        return Named

    return gives(build)


# Keys, names of modules, names of links and of ways back.

ALL_KEYS = tuple(dict.fromkeys((*lets_in.KEYS, *lets_in.LIKE_KEYS)))


@pytest.mark.parametrize("held", ALL_KEYS)
def test_every_key_beside_every_other(held: str) -> None:
    mine = made_of(held, branch(held))
    home = made_of(HOME, plain_record())
    owners = (
        gives(Owner, "hub", (home,)),
        gives(Owner, held.partition(".")[0], (mine,)),
    )
    registry = gives(Registry, owners)
    made = gives(Graph, registry)
    cases = 0
    for other in ALL_KEYS:
        one, same = made_of(other, branch(other)), other == held
        module = other.partition(".")[0]
        missing = told(other, "must be in the registry")
        got = said(made.pointing_to, one)
        want_2 = "made" if same else missing
        assert got == want_2, other
        for place in ("tree", "owned"):
            want = "made" if same else missing
            got = said(Graph, registry, structures_at(place, one))
            assert got == want, other
        called = f"hub.home.{module}.branches"
        lost = told(called, f"must have both ends, and {other} isn't there")
        given = structures_at("way source", one)
        got = said(Graph, registry, given)
        want_2 = "made" if same else lost
        assert got == want_2, other
        marked = made_of("ref.mark", mark(other))
        with_mark = gives(Registry, (*owners, gives(Owner, "ref", (marked,))))
        by = vars(mark(other))["near"]
        way = (gives(Reverse, one, "marks", marked, by=by),)
        target = told("ref.mark.near", f"must have its target {other}")
        got = said(Graph, with_mark, way)
        want_2 = "made" if same else target
        assert got == want_2, other
        waits = same or module != held.partition(".")[0]
        may = frozenset({module})
        got = said(Graph, with_mark, way, may)
        want_2 = "made" if waits else target
        assert got == want_2
        cases += 1
    assert cases == len(ALL_KEYS)
    assert cases > 0


MODULES = tuple(
    dict.fromkeys((*lets_in.LIKE_SOURCES, *(key.partition(".")[0] for key in ALL_KEYS)))
)


@pytest.mark.parametrize("module", MODULES)
def test_every_name_of_a_module_that_may_be_absent(module: str) -> None:
    key = f"{module}.point"
    registry = gives(
        Registry, (gives(Owner, "ref", (made_of("ref.mark", mark(key)),)),)
    )
    cases = 0
    for name in MODULES:
        want = (
            "made"
            if name == module
            else told("ref.mark.near", f"must have its target {key}")
        )
        got = said(Graph, registry, (), frozenset({name}))
        assert got == want, name
        cases += 1
    assert cases == len(MODULES)
    assert cases > 0


LINK_NAMES = (*lets_in.FIELD_NAMES, *lets_in.ADDED_ONLY)


@pytest.mark.parametrize("source", lets_in.SOURCES)
def test_every_name_of_an_added_link(source: str) -> None:
    members = tuple(
        gives(
            lambda: Member(name, Nullable(Link("aim.point", Ref[Record])), default=None)  # noqa: B023  # called at once, in the loop
        )
        for name in LINK_NAMES
    )
    added = gives(
        gives(schema_of, plain_record()).extended,
        source,
        gives(Schema, "Added", members),
    )
    one = made_of(HERE, plain_record(), schema=added)
    point = made_of("aim.point", plain_record_of("point"))
    owners = (gives(Owner, "sample", (one,)),)
    full = graph((*owners, gives(Owner, "aim", (point,))))
    want = [f"{source}.{name}" for name in LINK_NAMES]
    assert [link.by for link in full.links] == want
    assert asked(full, point) == [(HERE, by) for by in want]
    gone = graph(owners, absent=frozenset({"aim"}))
    assert [link.by for link in gone.inactive] == want


OWN = ("name", "id", "a_b", "a1")  # ``class`` is no field of a record's own


@cache
def own_names() -> type[Record]:
    def build() -> type[Record]:
        class Own(Record):
            name: Declared[Ref[Record] | None] = field(
                Nullable(Link(HERE, Ref[Record])), default=None
            )
            id: Declared[Ref[Record] | None] = field(
                Nullable(Link(HERE, Ref[Record])), default=None
            )
            a_b: Declared[Ref[Record] | None] = field(
                Nullable(Link(HERE, Ref[Record])), default=None
            )
            a1: Declared[Ref[Record] | None] = field(
                Nullable(Link(HERE, Ref[Record])), default=None
            )

        return Own

    return gives(build)


@pytest.mark.parametrize("by", OWN)
def test_every_name_of_a_link_of_its_own_in_a_structure(by: str) -> None:
    assert tuple(n for n in lets_in.FIELD_NAMES if n != "class") == OWN
    one = made_of(HERE, own_names())
    link = vars(own_names())[by]
    owners = (gives(Owner, "sample", (one,)),)
    tree = graph(owners, (gives(Tree, one, by=link),))
    assert [at.by for at in tree.links if at.bond is Bond.PARENT] == [by]
    way = graph(owners, (gives(Reverse, one, "kids", one, by=link),))
    assert [(at.by, at.reverse) for at in way.links if at.reverse] == [(by, "kids")]


def named_field(source: str, name: str) -> tuple[AnyDocType, AnyDocType]:
    """The DocType with one added number, and without it."""
    record = gives(lets_in.node)
    added = gives(lets_in.extended, record, source, name)
    return made_of(HERE, record, schema=added), made_of(HERE, record)


def way_from(module: str, name: str, about: AnyDocType) -> tuple[Reverse, Owner]:
    def build() -> tuple[Reverse, Owner]:
        source = made_of(f"{module}.mark", mark(HERE))
        way = gives(Reverse, about, name, source, by=vars(mark(HERE))["near"])
        return way, Owner(module, (source,))

    return gives(build)


@pytest.mark.parametrize(
    ("sources", "names"),
    [
        (lets_in.LIKE_SOURCES, lets_in.LIKE_NAMES),
        (lets_in.SOURCES, LINK_NAMES),
    ],
    ids=["alike", "of the list"],
)
def test_every_name_of_a_way_back_beside_every_added_field(
    sources: tuple[str, ...], names: tuple[str, ...]
) -> None:
    pairs = tuple(product(sources, names))
    cases = 0
    for source, name in pairs:
        held, bare = named_field(source, name)
        for module, called in pairs:
            for kept, about in product((held, bare), repeat=2):
                way, owner = way_from(module, called, about)
                registry = gives(Registry, (gives(Owner, "sample", (kept,)), owner))
                want = "made"
                if kept is held and (module, called) == (source, name):
                    where = f"{HERE}.{source}.{name}"
                    want = told(where, "must not be a field too")
                got = said(Graph, registry, (way,))
                assert got == want, (source, name, called)
                cases += 1
    assert cases == len(pairs) ** 2 * 4
    assert cases > 0


# Defaults and links of the list: the only places that take an ID or a class.


def defaults() -> dict[str, object]:
    found: dict[str, object] = {"null": None}
    found.update(gives(lets_in.refs))
    return found


def requiring(link: Link[Record]) -> type[Record]:
    """A record whose link must be given."""

    def build() -> type[Record]:
        class Needs(Record):
            near: Declared[Ref[Record]] = field(link)

        return Needs

    return gives(build)


def without_default(link: Link[Record]) -> type[Record]:
    """A record whose link may be null and has no default."""

    def build() -> type[Record]:
        class Bare(Record):
            near: Declared[Ref[Record] | None] = field(Nullable(link))

        return Bare

    return gives(build)


@pytest.mark.parametrize("presence", ["there", "may be absent", "absent"])
def test_every_default_and_every_id_of_a_link(presence: str) -> None:
    there = presence == "there"
    links = {**defaults(), "required": "required", "none": "none"}
    for label, default in links.items():
        link = gives(lambda: Link(HERE, Ref[Record]))
        if label == "required":
            record = requiring(link)
        elif label == "none":
            record = without_default(link)
        else:
            record = pointer(link, default)
        owners = [gives(Owner, "ref", (made_of("ref.mark", record),))]
        if there:
            node = gives(lets_in.doctypes)["plain"]
            owners.append(gives(Owner, "sample", (node,)))
        may = frozenset({"sample"}) if presence == "may be absent" else frozenset()
        since = "since sample may be absent"
        optional = told("ref.mark.near", f"must be optional, {since}")
        rule = f"must not have a reference as its default, {since}"
        reference = told("ref.mark.near", rule)
        want = "made"
        if presence == "absent":
            want = told("ref.mark.near", f"must have its target {HERE}")
        elif not there and label == "required":
            want = optional
        elif not there and label in lets_in.IDS:
            want = reference
        registry = gives(Registry, tuple(owners))
        got = said(Graph, registry, (), may)
        assert got == want, label
        member = gives(lambda: gives(schema_of, record).members[0])  # noqa: B023  # called at once, in the loop
        alone = {"required": optional, "null": "made", "none": "made"}
        waits = said(check_waits, "ref.mark.near", member, HERE)
        assert waits == alone.get(label, reference), label
    assert set(lets_in.IDS) < set(links)


@pytest.mark.parametrize("presence", ["there", "may be absent"])
@pytest.mark.parametrize("written", ["class", "quoted", "record"])
def test_every_link_of_the_list_beside_every_form(written: str, presence: str) -> None:
    quoter = made_of("ref.mark", pointer_of(written))
    cases = 0
    for name, held in gives(lets_in.doctypes).items():
        owners = [gives(Owner, "ref", (quoter,))]
        may = frozenset({"sample"})
        want = "made"
        if presence == "there":
            owners.append(gives(Owner, "sample", (held,)))
            # No record of the list is the ``Node`` of this module.
            another = written == "class" and counted(name)[1] == "other"
            if written == "quoted" or another:
                rule = f"must be written as the class of {HERE}"
                want = told("ref.mark.near", rule)
        got = said(Graph, gives(Registry, tuple(owners)), (), may)
        assert got == want, name
        cases += 1
    want_2 = len(gives(lets_in.doctypes))
    assert cases == want_2
    assert cases > 0


def test_the_place_and_the_key_are_told_as_they_are_given() -> None:
    required = gives(lambda: gives(schema_of, branch(HERE)).members[0])
    got = required.name
    assert got == "home"
    cases = 0
    for where, key in product(ALL_KEYS, ALL_KEYS):
        module = key.partition(".")[0]
        rule = f"must be optional, since {module} may be absent"
        got = said(check_waits, where, required, key)
        want = told(where, rule)
        assert got == want
        cases += 1
    assert cases == len(ALL_KEYS) ** 2


def test_a_registry_of_none_and_of_one() -> None:
    empty = gives(Registry, ())
    node = gives(lambda: family()["plain"])
    missing = told(HERE, "must be in the registry")
    for place in ("tree", "owned"):
        got = said(Graph, empty, structures_at(place, node))
        assert got == missing, place
    # Both ends of a way back are gone: the lower key is told.
    lost = told(
        "hub.home.sample.branches", "must have both ends, and hub.home isn't there"
    )
    got = said(Graph, empty, structures_at("way source", node))
    assert got == lost
    # One DocType, whose link is inactive and takes its way back along.
    marked = made_of("ref.mark", mark(HERE))
    by = vars(mark(HERE))["near"]
    way = gives(Reverse, node, "marks", marked, by=by)
    one = graph((gives(Owner, "ref", (marked,)),), (way,), frozenset({"sample"}))
    assert [(gone.by, gone.reverse) for gone in one.inactive] == [("near", "ref.marks")]


def test_a_name_of_another_class_disturbs_no_later_quoted_name() -> None:
    def classes() -> type:
        def build() -> type:
            class Word(str):
                __slots__ = ()

            return Word

        return gives(build)

    Word = classes()  # noqa: N806  # the names the records have

    rule = "must be written with a record class or its name"
    got = said(lambda: Ref[Word("Node")])
    want = told("Ref", rule)
    assert got == want

    def classes() -> type:
        def build() -> type:
            class Node(Record):
                __qualname__ = "Node"
                near: Declared[Ref["Node"] | None] = field(
                    Nullable(Link(HERE, Ref["Node"])), default=None
                )

            return Node

        return gives(build)

    Node = classes()  # noqa: N806  # the names the records have

    made = graph((gives(Owner, "sample", (made_of(HERE, Node),)),))
    got = [(link.by, gives(lambda: link.end.key)) for link in made.links]  # noqa: B023  # called at once, in the loop
    want = [("near", HERE)]
    assert got == want
