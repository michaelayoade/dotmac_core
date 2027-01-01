"""The small world of ``check_structures``, gone through completely (DEC-023).

``docs/K07b-structure.md`` names it. The answer and its words are reckoned here from the
paper's table, and from what is written by hand beside each structure. The file is apart
so that it runs last: every other test is quicker to notice a fault.
"""

from collections import Counter
from collections.abc import Iterable, Iterator
from itertools import (
    chain,
    combinations,
    combinations_with_replacement,
    permutations,
    product,
)
from typing import cast

from fixed import gives
from stops import walked

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import DefinitionError
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import (
    Owned,
    Reverse,
    Structure,
    Tree,
)

# The world of docs/K07b-structure.md. Beside each structure stands what it says,
# written by hand: the reckoning below reads this and nothing of the structure itself.
type Said = tuple[str, ...]
type Entry = tuple[Structure, Said | None]
# The setting and the rule of the refusal; ``None``: nothing is refused.
type Answer = tuple[str, str] | None
# What one structure was made of: its class, its DocTypes and its texts, by name.
type Made = tuple[type[object], dict[str, object], dict[str, str]]


def owns(key: str, owner: str, by: str, order: str, revision: str = "1") -> Said:
    link = f"{key}.{by} to {owner}"
    return ("owned", key, owner, link, f"{key}.{order}", revision)


def comes_back(at: str, whole: str, link: str) -> Said:
    return ("back", f"{at}.{whole}", link)


def an_owned(rows: object, by: str, order: str, owner: str) -> Made:
    texts = {"by": by, "order": order, "owner": owner}
    return Owned, {"doctype": rows}, texts


def a_tree(rows: object, by: str) -> Made:
    return Tree, {"doctype": rows}, {"by": by}


def a_back(at: object, name: str, source: object, by: str, key: str) -> Made:
    texts = {"name": name, "by": by, "key": key}
    return Reverse, {"doctype": at, "source": source}, texts


def small_world() -> tuple[list[Entry], list[Made]]:
    """Declare the DocTypes of the world and make each of its structures."""

    # Not ``Node``: Python keeps one ``Ref["Node"]`` for the whole process, and
    # ``test_link.py`` writes it first with a subclass of ``str``.
    class Knot(Record):
        parent: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"])), default=None
        )
        mirror: Declared[Ref["Knot"] | None] = field(
            Nullable(Link("sample.node", Ref["Knot"])), default=None
        )
        holder: Declared[Ref["Item"]] = field(Link("sample.item", Ref["Item"]))
        keeper: Declared[Ref["Point"]] = field(Link("sample.point", Ref["Point"]))
        rank: Declared[int] = field(IntegerField())
        depth: Declared[int] = field(IntegerField())

    class Item(Record):
        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        point: Declared[Ref["Point"]] = field(Link("sample.point", Ref["Point"]))
        parent: Declared[Ref["Item"] | None] = field(
            Nullable(Link("sample.item", Ref["Item"])), default=None
        )
        position: Declared[int] = field(IntegerField())
        weight: Declared[int] = field(IntegerField())

    class Point(Record):
        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        tag: Declared[Ref["Tag"]] = field(Link("sample.tag", Ref["Tag"]))
        line: Declared[int] = field(IntegerField())
        column: Declared[int] = field(IntegerField())

    class Tag(Record):
        point: Declared[Ref[Point]] = field(Link("sample.point", Ref[Point]))
        spot: Declared[int] = field(IntegerField())

    class Row(Record):
        node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
        position: Declared[int] = field(IntegerField())

    node = define("sample.node", 1, Knot).doctype
    item = define("sample.item", 1, Item).doctype
    point = define("sample.point", 1, Point).doctype
    tag = define("sample.tag", 1, Tag).doctype
    again = define("sample.item", 2, Row).doctype
    case = define("sample.case", 1, Row).doctype
    alpha_item = define("alpha.item", 1, Row).doctype
    alpha_case = define("alpha.case", 1, Row).doctype
    beta_item = define("beta.item", 1, Row).doctype

    at, item_at = "sample.node", "sample.item"
    owned: list[Entry] = [
        (
            gives(Owned, item, by=Item.node, order=Item.position),
            owns("sample.item", "sample.node", "node", "position"),
        ),
        (
            gives(Owned, node, by=Knot.holder, order=Knot.rank),
            owns("sample.node", "sample.item", "holder", "rank"),
        ),
        (
            gives(Owned, node, by=Knot.keeper, order=Knot.depth),
            owns("sample.node", "sample.point", "keeper", "depth"),
        ),
        (
            gives(Owned, item, by=Item.point, order=Item.weight),
            owns("sample.item", "sample.point", "point", "weight"),
        ),
        (
            gives(Owned, point, by=Point.node, order=Point.line),
            owns("sample.point", "sample.node", "node", "line"),
        ),
        (
            gives(Owned, point, by=Point.tag, order=Point.column),
            owns("sample.point", "sample.tag", "tag", "column"),
        ),
        (
            gives(Owned, tag, by=Tag.point, order=Tag.spot),
            owns("sample.tag", "sample.point", "point", "spot"),
        ),
        (
            gives(Owned, again, by=Row.node, order=Row.position),
            owns("sample.item", "sample.node", "node", "position", revision="2"),
        ),
    ]
    trees: list[Entry] = [
        (gives(Tree, node, by=Knot.parent), ("tree",)),
        (gives(Tree, item, by=Item.parent), ("tree",)),
    ]
    backs: list[Entry] = [
        (
            gives(Reverse, node, "items", item, by=Item.node),
            comes_back(at, "items", "sample.item.node"),
        ),
        (
            gives(Reverse, node, "items", case, by=Row.node),
            comes_back(at, "items", "sample.case.node"),
        ),
        (
            gives(Reverse, node, "others", item, by=Item.node),
            comes_back(at, "others", "sample.item.node"),
        ),
        (
            gives(Reverse, node, "items", alpha_item, by=Row.node),
            comes_back(at, "alpha.items", "alpha.item.node"),
        ),
        (
            gives(Reverse, node, "items", beta_item, by=Row.node),
            comes_back(at, "beta.items", "beta.item.node"),
        ),
        (
            gives(Reverse, node, "items", alpha_case, by=Row.node),
            comes_back(at, "alpha.items", "alpha.case.node"),
        ),
        (
            gives(Reverse, node, "Below", node, by=Knot.parent),
            comes_back(at, "Below", "sample.node.parent"),
        ),
        (
            gives(Reverse, node, "Below", node, by=Knot.mirror),
            comes_back(at, "Below", "sample.node.mirror"),
        ),
        (
            gives(Reverse, node, "under", node, by=Knot.parent),
            comes_back(at, "under", "sample.node.parent"),
        ),
        (
            gives(Reverse, item, "items", item, by=Item.parent),
            comes_back(item_at, "items", "sample.item.parent"),
        ),
    ]
    # What each was made of, in the same order, written by hand.
    made = [
        an_owned(item, "node", "position", "sample.node"),
        an_owned(node, "holder", "rank", "sample.item"),
        an_owned(node, "keeper", "depth", "sample.point"),
        an_owned(item, "point", "weight", "sample.point"),
        an_owned(point, "node", "line", "sample.node"),
        an_owned(point, "tag", "column", "sample.tag"),
        an_owned(tag, "point", "spot", "sample.point"),
        an_owned(again, "node", "position", "sample.node"),
        a_tree(node, "parent"),
        a_tree(item, "parent"),
        a_back(node, "items", item, "node", "items"),
        a_back(node, "items", case, "node", "items"),
        a_back(node, "others", item, "node", "others"),
        a_back(node, "items", alpha_item, "node", "alpha.items"),
        a_back(node, "items", beta_item, "node", "beta.items"),
        a_back(node, "items", alpha_case, "node", "alpha.items"),
        a_back(node, "Below", node, "parent", "Below"),
        a_back(node, "Below", node, "mirror", "Below"),
        a_back(node, "under", node, "parent", "under"),
        a_back(item, "items", item, "parent", "items"),
    ]
    # One that is no structure, for the first rule of the table.
    return [*owned, *trees, *backs, (cast("Structure", node), None)], made


def lowest_twice(texts: Iterable[str]) -> str | None:
    return min((text for text, n in Counter(texts).items() if n > 1), default=None)


def listed(names: Iterable[str]) -> str:
    """Give each once, in order, as a sentence says them: ``a, b and c``."""
    ordered = sorted(set(names))
    head, last = ordered[:-1], ordered[-1]
    return f"{', '.join(head)} and {last}" if head else last


def named_owners(owned: list[Said]) -> str:
    """Give what the paper names of those that own one DocType."""
    links, orders, held = ({one[i] for one in owned} for i in (3, 4, 5))
    if len(links) > 1:
        return f"by {listed(links)}"
    if len(orders) > 1:
        return f"by {listed(links)} in the orders {listed(orders)}"
    if len(held) > 1:
        return f"by {listed(links)} in revisions {listed(held)}"
    return f"again by {listed(links)}"


def reckoned(said_by_them: tuple[Said | None, ...]) -> Answer:
    """Work out from the paper's table the first rule broken."""
    known = [one for one in said_by_them if one is not None]
    if len(known) != len(said_by_them):
        return "structures", "must be a tuple of structures"
    owned = [one for one in known if one[0] == "owned"]
    twice = lowest_twice(one[1] for one in owned)
    if twice is not None:
        named = named_owners([one for one in owned if one[1] == twice])
        return twice, f"must be owned once, not {named}"
    owner = {one[1]: one[2] for one in owned}
    # Everything above a key, taken as many steps as there are owners.
    above: dict[str, set[str]] = {}
    for key, direct in owner.items():
        met = {direct}
        for _ in owner:
            met |= {owner[other] for other in met if other in owner}
        above[key] = met
    round_again = sorted(key for key in owner if key in above[key])
    if round_again:
        return ", ".join(sorted(above[round_again[0]])), "must not own each other"
    backs = [one for one in known if one[0] == "back"]
    name = lowest_twice(one[1] for one in backs)
    if name is not None:
        links = [one[2] for one in backs if one[1] == name]
        again = "" if len(set(links)) > 1 else "again "
        return name, f"must be there once, not {again}for {listed(links)}"
    link = lowest_twice(one[2] for one in backs)
    if link is not None:
        names = [one[1] for one in backs if one[2] == link]
        return link, f"must have one way back, not {listed(names)}"
    return None


# Of ``every_tuple``: 9,724 up to three and 42,441 of four; of ``kept_apart``: 15,528.
TUPLES = 67_693


def every_tuple(size: int) -> Iterator[tuple[int, ...]]:
    """Give the places of the tuples that the paper's rule takes, of ``size`` kinds.

    Up to three: every tuple. Four: every choice of four, with repeats, as listed, with
    every one of them first once; so each two of them also stand both ways round.
    """
    for length in range(4):
        yield from product(range(size), repeat=length)
    for chosen in combinations_with_replacement(range(size), 4):
        turned = [chosen[first:] + chosen[:first] for first in range(4)]
        yield from dict.fromkeys(turned)  # each one once


def clashes(said_by_them: list[Said | None]) -> Iterator[tuple[int, ...]]:
    """Give each two or three that are refused, though no part of them is."""
    for size in (2, 3):
        for places in combinations_with_replacement(range(len(said_by_them)), size):
            parts = tuple(said_by_them[place] for place in places)
            fewer = combinations(parts, size - 1)
            if reckoned(parts) is not None and all(reckoned(f) is None for f in fewer):
                yield places


def kept_apart(said_by_them: list[Said | None]) -> Iterator[tuple[int, ...]]:
    """Give the paper's rules (a), (b) and (c): a clash among the other kinds."""
    of: dict[str, list[int]] = {"owned": [], "tree": [], "back": []}
    module: dict[int, str] = {}
    for place, one in enumerate(said_by_them):
        if one is not None:
            of[one[0]].append(place)
            if one[0] == "back":
                module[place] = one[2].split(".")[0]
    first = {
        name: next(p for p in of["back"] if module[p] == name)
        for name in ("alpha", "beta")
    }
    for clash in clashes(said_by_them):
        kind = next(name for name, places in of.items() if clash[0] in places)
        one, other = (places for name, places in of.items() if name != kind)
        # (a) four, in every order: one of each other kind, or one beside three.
        beside = product(one, other) if len(clash) == 2 else zip(one + other)
        for fillers in beside:
            yield from dict.fromkeys(permutations(clash + fillers))
        if len(clash) == 3:
            # (c) a circle of three beside both other kinds, in every order.
            for fillers in product(one, other):
                yield from dict.fromkeys(permutations(clash + fillers))
            continue
        # (b) five of three modules, in every order.
        theirs = {module.get(place, "sample") for place in clash}
        third = first["beta" if "beta" not in theirs else "alpha"]
        if kind != "back":
            fillers = (of["tree"][0], first["alpha"], first["beta"])
        elif theirs == {"sample"}:
            fillers = (of["owned"][0], first["alpha"], first["beta"])
        else:
            fillers = (of["owned"][0], of["tree"][0], third)
        yield from dict.fromkeys(permutations(clash + fillers))


def test_what_the_small_world_is_made_of() -> None:
    """S1, S2, S11: each part of each of the world, by its class and value."""
    world, made = gives(small_world)
    assert len(world) == 21, "the size that the paper names"
    for (structure, _), (kind, doctypes, texts) in zip(world, made, strict=False):
        assert type(structure) is kind, "the class"
        for name, doctype in doctypes.items():
            got = gives(getattr, structure, name)
            assert got is doctype, name
        for name, text in texts.items():
            value = gives(getattr, structure, name)
            assert (type(value), value) == (str, text), name
    assert len(made) == 20, "all but the one that is no structure"


def told_by(given: tuple[Structure, ...]) -> object:
    """Take apart what one call answers: ``None``, or the two words of a refusal."""
    try:
        answer: object = walked(given)
    except Exception as raised:  # noqa: BLE001  # its class and words are asserted
        if type(raised) is not DefinitionError:
            return repr(raised)
        setting, rule = raised.setting, raised.rule
        if type(setting) is not str or type(rule) is not str:
            return "a part that is no str", repr(raised)
        return setting, rule
    return None if answer is None else ("answered", answer)


def test_every_tuple_of_the_small_world() -> None:
    """S7, R5 to R9, R13, R16: the small world of the paper (DEC-023)."""
    world, _ = gives(small_world)
    said_by_them = [one for _, one in world]
    wrong: list[tuple[tuple[int, ...], Answer, object]] = []
    reckonings: dict[tuple[int, ...], Answer] = {}
    seen = 0
    for places in chain(every_tuple(len(world)), kept_apart(said_by_them)):
        seen += 1
        given = tuple(world[place][0] for place in places)
        # By the paper the order changes no answer: reckoned once for each choice.
        chosen = tuple(sorted(places))
        if chosen not in reckonings:
            reckonings[chosen] = reckoned(tuple(said_by_them[p] for p in chosen))
        want = reckonings[chosen]
        got = gives(told_by, given)
        if got != want:
            wrong.append((places, want, got))
    assert seen == TUPLES, "every tuple of the rules was gone through"
    assert (len(wrong), wrong[:3]) == (0, []), "(places in the world, paper, program)"
