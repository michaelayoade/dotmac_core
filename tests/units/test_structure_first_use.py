"""K07b from its first use: each test declares, then states a sentence of the paper.

``test_structure.py`` declares while it loads, so a fault that refuses a valid
declaration stops the loading there. Nothing here is declared before a test runs.
Each test name points to a table of ``docs/K07b-structure.md``.

Equal texts are objects of their own, so that ``is`` isn't taken for ``==``.
"""

from dataclasses import dataclass, replace
from functools import partial
from itertools import permutations
from operator import eq
from types import SimpleNamespace
from typing import TYPE_CHECKING, override
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, gives, read, said
from stops import walked

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree
from dotmac_core.text_field import TextField

if TYPE_CHECKING:
    from collections.abc import Callable


def shelf_and_box() -> SimpleNamespace:
    """Declare a shelf that stands under shelves, and boxes that stand on it."""

    @dataclass(frozen=True, slots=True, kw_only=True)
    class Stretched(IntegerField):
        """A class built on ``IntegerField``."""

    class Early(Record):
        at: Declared[int] = field(IntegerField())

    # A DocType of the same key, for a default to refer to before ``Shelf`` is one.
    early = define(anew("sample.shelf"), 1, Early).doctype

    class Shelf(Record):
        parent: Declared[Ref["Shelf"] | None] = field(
            Nullable(Link(anew("sample.shelf"), Ref["Shelf"])), default=None
        )
        above: Declared[Ref["Shelf"]] = field(Link(anew("sample.shelf"), Ref["Shelf"]))
        beside: Declared[Ref["Box"] | None] = field(
            Nullable(Link(anew("sample.box"), Ref["Box"])), default=None
        )
        rank: Declared[int] = field(IntegerField())

    class Box(Record):
        shelf: Declared[Ref[Shelf]] = field(Link(anew("sample.shelf"), Ref[Shelf]))
        other: Declared[Ref[Shelf]] = field(Link(anew("sample.shelf"), Ref[Shelf]))
        maybe: Declared[Ref[Shelf] | None] = field(
            Nullable(Link(anew("sample.shelf"), Ref[Shelf]))
        )
        preset: Declared[Ref[Shelf]] = field(
            Link(anew("sample.shelf"), Ref[Shelf]), default=Ref(early, UUID(int=1))
        )
        itself: Declared[Ref["Box"]] = field(Link(anew("sample.box"), Ref["Box"]))
        place: Declared[int] = field(IntegerField())
        size: Declared[int] = field(IntegerField())
        loose: Declared[int | None] = field(Nullable(IntegerField()))
        fixed: Declared[int] = field(IntegerField(), default=1)
        label: Declared[str] = field(TextField(max_length=9))
        longer: Declared[int] = field(Stretched())

    shelf = define(anew("sample.shelf"), 2, Shelf).doctype
    box = define(anew("sample.box"), 3, Box).doctype
    return SimpleNamespace(Shelf=Shelf, Box=Box, shelf=shelf, box=box)


def test_an_owned_is_made_with_its_parts() -> None:
    """S1: an owner and an order, all four parts."""
    one = gives(shelf_and_box)
    owned = gives(Owned, one.box, by=one.Box.shelf, order=one.Box.place)
    assert type(owned) is Owned, "a required link and a required number make an Owned"
    # Read inside ``gives``: a part that was never set raises.
    parts = gives(lambda: (owned.doctype, owned.by, owned.order, owned.owner))
    assert parts == (one.box, "shelf", "place", "sample.shelf"), "the parts of an Owned"


def test_a_tree_is_made_with_its_parts() -> None:
    """S2: a tree by an optional link to itself."""
    one = gives(shelf_and_box)
    tree = gives(Tree, one.shelf, by=one.Shelf.parent)
    assert type(tree) is Tree, "an optional link to itself makes a Tree"
    parts = gives(lambda: (tree.doctype, tree.by))
    assert parts == (one.shelf, "parent"), "the parts of a Tree"


def test_a_way_back_is_made_with_its_parts() -> None:
    """S5: a way back for a required link and for a tree."""
    one = gives(shelf_and_box)
    back = gives(Reverse, one.shelf, "boxes", one.box, by=one.Box.shelf)
    assert type(back) is Reverse, "a link that comes here makes a way back"
    parts = gives(lambda: (back.doctype, back.name, back.source, back.by))
    assert parts == (one.shelf, "boxes", one.box, "shelf"), "the parts of a way back"
    below = gives(Reverse, one.shelf, "below", one.shelf, by=one.Shelf.parent)
    assert type(below) is Reverse, "an optional link to itself has a way back"


def test_what_goes_together_passes() -> None:
    """S7: ``check_structures`` answers nothing for the example."""
    one = gives(shelf_and_box)
    owned = gives(Owned, one.box, by=one.Box.shelf, order=one.Box.place)
    assert type(owned) is Owned, "the example's Owned is made"
    tree = gives(Tree, one.shelf, by=one.Shelf.parent)
    assert type(tree) is Tree, "the example's Tree is made"
    back = gives(Reverse, one.shelf, "boxes", one.box, by=one.Box.shelf)
    assert type(back) is Reverse, "the example's way back is made"
    below = gives(Reverse, one.shelf, "below", one.shelf, by=one.Shelf.parent)
    assert type(below) is Reverse, "the example's way back to itself is made"
    answer = gives(walked, (owned, tree, back, below))
    assert answer is None, "what does not contradict itself passes"


def test_an_owned_never_changes() -> None:
    """S10: frozen, with slots."""
    one = gives(shelf_and_box)
    owned = gives(Owned, one.box, by=one.Box.shelf, order=one.Box.place)
    assert type(owned) is Owned, "an Owned is made"
    assert_fixed(owned)


def test_a_tree_never_changes() -> None:
    """S10: frozen, with slots."""
    one = gives(shelf_and_box)
    tree = gives(Tree, one.shelf, by=one.Shelf.parent)
    assert type(tree) is Tree, "a Tree is made"
    assert_fixed(tree)


def test_a_way_back_never_changes() -> None:
    """S10: frozen, with slots."""
    one = gives(shelf_and_box)
    back = gives(Reverse, one.shelf, "boxes", one.box, by=one.Box.shelf)
    assert type(back) is Reverse, "a way back is made"
    assert_fixed(back)


def test_replace_with_fresh_declarations_is_like_a_new_one() -> None:
    """R11: ``owner`` isn't given: it is taken from the link each time."""
    one = gives(shelf_and_box)
    old = gives(Owned, one.box, by=one.Box.shelf, order=one.Box.place)
    assert type(old) is Owned, "the Owned that is replaced is made"
    again = gives(replace, old, by=one.Box.other, order=one.Box.size)
    assert type(again) is Owned, "replace with fresh declarations makes an Owned"
    new = gives(Owned, one.box, by=one.Box.other, order=one.Box.size)
    got = gives(eq, again, new)
    assert got, "it is equal to a new one"


def test_a_doctype_is_asked_of_every_declaration() -> None:
    """``doctype``, and then ``source``, is a ``DocType``."""
    one = gives(shelf_and_box)
    wrong = "DefinitionError: doctype: must be a DocType"
    got = said(lambda: Owned(7, by=one.Box.shelf, order=one.Box.place))
    assert got == wrong
    got = said(lambda: Tree(7, by=one.Shelf.parent))
    assert got == wrong
    got = said(lambda: Reverse(7, "boxes", one.box, by=one.Box.shelf))
    assert got == wrong
    got = said(lambda: Reverse(one.shelf, "boxes", 7, by=one.Box.shelf))
    assert got == ("DefinitionError: source: must be a DocType")


def test_the_link_of_an_owned() -> None:
    """The link is its own, never null, without a default, to another DocType."""
    one = gives(shelf_and_box)
    link = "DefinitionError: sample.box: by must be a required link of its own"
    for by in (one.Box.maybe, one.Box.preset, one.Box.place, one.Shelf.above):
        got = said(lambda by=by: Owned(one.box, by=by, order=one.Box.place))
        assert got == link
    got = said(lambda: Owned(one.box, by=one.Box.itself, order=one.Box.place))
    assert got == ("DefinitionError: sample.box: must not own itself")


def test_the_order_of_an_owned() -> None:
    """The order is its own ``IntegerField``, never null, without a default."""
    one = gives(shelf_and_box)
    rule = "order must be a required whole number of its own"
    for order in (
        one.Shelf.rank,
        one.Box.loose,
        one.Box.fixed,
        one.Box.label,
        one.Box.longer,
    ):
        answer = said(lambda order=order: Owned(one.box, by=one.Box.shelf, order=order))
        assert answer == f"DefinitionError: sample.box: {rule}"


def test_the_link_of_a_tree() -> None:
    """The link is its own, ``Nullable``, and points to its own DocType."""
    one = gives(shelf_and_box)
    rule = "by must be an optional link of its own to itself"
    for by in (
        one.Shelf.above,
        read(one.Shelf, "beside"),
        one.Box.maybe,
        one.Shelf.rank,
    ):
        answer = said(lambda by=by: Tree(one.shelf, by=by))
        assert answer == f"DefinitionError: sample.shelf: {rule}"


def test_the_name_of_a_way_back() -> None:
    """The name is a name, and no field of the record that is pointed to."""
    one = gives(shelf_and_box)
    got = said(lambda: Reverse(one.shelf, "a.b", one.box, by=one.Box.shelf))
    assert got == (
        "DefinitionError: a.b: must be ASCII letters, digits and _, "
        "starting with a letter"
    )
    taken = said(lambda: Reverse(one.shelf, anew("rank"), one.box, by=one.Box.shelf))
    assert taken == "DefinitionError: sample.shelf.rank: must not be a field too"


def test_the_link_of_a_way_back() -> None:
    """The link is ``source``'s own, and points to ``doctype``."""
    one = gives(shelf_and_box)
    wrong = "DefinitionError: sample.shelf.boxes: by must be a link of its own from "
    for by in (one.Box.itself, one.Shelf.above, one.Box.place):
        answer = said(lambda by=by: Reverse(one.shelf, "boxes", one.box, by=by))
        assert answer == f"{wrong}sample.box to sample.shelf"


def test_what_is_no_tuple_of_the_three() -> None:
    """A tuple of these three, which may be empty; a class built on one is not one."""
    one = gives(shelf_and_box)

    class Own(tuple[object, ...]):
        __slots__ = ()

    class Owning(Owned):
        pass

    class Growing(Tree):
        pass

    class Returning(Reverse):
        pass

    wrong = "DefinitionError: structures: must be a tuple of structures"
    nothing = gives(walked, ())
    assert nothing is None, "an empty tuple passes"
    for given in (
        [],
        Own(),
        (one.box,),
        (object.__new__(Owning),),
        (object.__new__(Growing),),
        (object.__new__(Returning),),
    ):
        got = said(lambda given=given: walked(given))
        assert got == wrong


def made_owned(doctype: object, by: object, order: object) -> object:
    """Make an ``Owned``, and assert that it was made."""
    one = gives(Owned, doctype, by=by, order=order)
    assert type(one) is Owned, "rows with a link and a number make an Owned"
    return one


def rows(*owned: tuple[str, str]) -> tuple[object, ...]:
    """Give one ``Owned`` for each pair of the key of rows and that of their owner."""
    made = []
    for key, owner in owned:

        class Row(Record):
            up: Declared[Ref[Record]] = field(Link(anew(owner), Ref[Record]))
            at: Declared[int] = field(IntegerField())

        made.append(
            gives(made_owned, define(anew(key), 1, Row).doctype, Row.up, Row.at)
        )
    return tuple(made)


def checked(*owned: tuple[str, str]) -> str:
    """Say what ``check_structures`` says of those rows: they are made before."""
    given = gives(rows, *owned)
    return said(lambda: walked(given))


def test_a_doctype_is_owned_once() -> None:
    """By one link, in one order; the lowest key is told first."""
    one = gives(shelf_and_box)
    box, place = one.box, one.Box.place
    given = (
        gives(made_owned, box, one.Box.shelf, place),
        gives(made_owned, box, one.Box.other, place),
    )
    got = said(lambda: walked(given))
    assert got == (
        "DefinitionError: sample.box: must be owned once, not by "
        "sample.box.other to sample.shelf and sample.box.shelf to "
        "sample.shelf"
    )


def test_owners_do_not_go_round() -> None:
    """A circle names those in it, in the order of their keys."""
    wrong = "must not own each other"
    a, b, c = "sample.a", "sample.b", "sample.c"
    assert checked((b, a), (a, b)) == f"DefinitionError: {a}, {b}: {wrong}"
    assert checked((a, c), (c, b), (b, a)) == (
        f"DefinitionError: {a}, {b}, {c}: {wrong}"
    )
    # Not who only leads to it.
    assert checked((a, b), (b, c), (c, b)) == f"DefinitionError: {b}, {c}: {wrong}"


def test_what_does_not_go_round_passes() -> None:
    """A chain of owners, and half a circle, are no circle."""
    assert checked(("sample.a", "sample.b"), ("sample.b", "sample.c")) == "made"
    assert checked(("sample.a", "sample.b")) == "made"


def made_back(declared: list[tuple[object, str, object, object]]) -> tuple[object, ...]:
    """Make each way back, and assert that it was made."""
    structures = []
    for target, name, source, by in declared:
        one = gives(Reverse, target, name, source, by=by)
        assert type(one) is Reverse, "a link that comes here makes a way back"
        structures.append(one)
    return tuple(structures)


def test_a_name_back_and_a_link_are_there_once() -> None:
    """A name back is there once; a link has one way back."""
    one = gives(shelf_and_box)

    shelf, box, by, other = one.shelf, one.box, one.Box.shelf, one.Box.other
    name_twice = gives(
        made_back, [(shelf, "boxes", box, by), (shelf, "boxes", box, other)]
    )
    link_twice = gives(
        made_back, [(shelf, "boxes", box, by), (shelf, "cases", box, by)]
    )
    got = said(lambda: walked(name_twice))
    assert got == (
        "DefinitionError: sample.shelf.boxes: must be there once, not for "
        "sample.box.other and sample.box.shelf"
    )
    got = said(lambda: walked(link_twice))
    assert got == (
        "DefinitionError: sample.box.shelf: must have one way back, not "
        "sample.shelf.boxes and sample.shelf.cases"
    )


def modules() -> SimpleNamespace:
    """Declare a node of ``sample``, and items that point to it from three modules."""

    class Node(Record):
        rank: Declared[int] = field(IntegerField())

    node = define(anew("sample.node"), 1, Node).doctype

    class Item(Record):
        node: Declared[Ref[Node]] = field(Link(anew("sample.node"), Ref[Node]))

    class Loose(Record):
        at: Declared[int] = field(IntegerField())

    keys = ("sample.item", "sample.case", "alpha.item", "alpha.case", "beta.item")
    made = {key.replace(".", "_"): define(anew(key), 1, Item).doctype for key in keys}
    loose = define(anew("alpha.loose"), 1, Loose).doctype
    return SimpleNamespace(node=node, by=Item.node, at=Loose.at, loose=loose, **made)


def test_a_way_back_is_called_by_its_module_and_name() -> None:
    """S11: the plain name in the target's module, ``module.name`` from another."""
    one = gives(modules)
    node, by = one.node, one.by
    name = anew("notes")
    near, far = gives(
        made_back, [(node, name, one.sample_item, by), (node, name, one.alpha_item, by)]
    )
    got = gives(lambda: (near.name, near.key))
    assert got == ("notes", "notes"), "of this module"
    got = gives(lambda: (far.name, far.key))
    assert got == ("notes", "alpha.notes"), "of another"


def test_two_modules_may_give_one_name() -> None:
    """S12: in either order, and beside the module of the target."""
    one = gives(modules)
    node, by = one.node, one.by
    given = gives(
        made_back,
        [
            (node, "notes", one.alpha_item, by),
            (node, "notes", one.beta_item, by),
            (node, "notes", one.sample_item, by),
        ],
    )
    other = given[::-1]
    forward = gives(walked, given)
    assert forward is None, "one plain name from three modules passes"
    backward = gives(walked, other)
    assert backward is None, "and in the other order"


def test_one_name_twice_in_another_module_is_refused() -> None:
    """R13: the whole name is there once."""
    one = gives(modules)
    node, by = one.node, one.by
    given = gives(
        made_back,
        [(node, "notes", one.alpha_item, by), (node, "notes", one.alpha_case, by)],
    )
    other = given[::-1]
    wrong = (
        "DefinitionError: sample.node.alpha.notes: must be there once, not for "
        "alpha.case.node and alpha.item.node"
    )
    got = said(lambda: walked(given))
    assert got == wrong
    got = said(lambda: walked(other))
    assert got == wrong


def test_another_module_may_use_the_name_of_a_field() -> None:
    """S13: its whole name is another, so a field added later breaks nothing."""
    one = gives(modules)
    node, by, source = one.node, one.by, one.alpha_item
    back = gives(Reverse, node, "rank", source, by=by)
    assert type(back) is Reverse, "a field of the target doesn't take the name"
    got = gives(lambda: back.key)
    assert got == "alpha.rank", "its whole name"


def test_its_own_module_may_not_use_the_name_of_a_field() -> None:
    """R14: there the whole name is the plain one."""
    one = gives(modules)
    node, by, source = one.node, one.by, one.sample_item
    got = said(lambda: Reverse(node, "rank", source, by=by))
    assert got == ("DefinitionError: sample.node.rank: must not be a field too")


def test_a_refused_link_is_told_by_the_whole_name() -> None:
    """R15: a way back of another module, over what is no link to here."""
    one = gives(modules)
    node, source, at = one.node, one.loose, one.at
    got = said(lambda: Reverse(node, "notes", source, by=at))
    assert got == (
        "DefinitionError: sample.node.alpha.notes: "
        "by must be a link of its own from alpha.loose to sample.node"
    )


def test_two_that_differ_only_in_module_are_unequal() -> None:
    """S14: the same record, name and link; another module."""
    one = gives(modules)
    node, by = one.node, one.by
    first, second = gives(
        made_back,
        [(node, "notes", one.alpha_item, by), (node, "notes", one.beta_item, by)],
    )
    got = gives(lambda: first == second)
    assert got is False, "they aren't equal"


def test_the_lowest_whole_name_is_told_first() -> None:
    """R16: ``alpha.zeta`` is lower than ``beta``, though ``zeta`` isn't."""
    one = gives(modules)
    node, by = one.node, one.by
    given = gives(
        made_back,
        [
            (node, "beta", one.sample_item, by),
            (node, "beta", one.sample_case, by),
            (node, "zeta", one.alpha_item, by),
            (node, "zeta", one.alpha_case, by),
        ],
    )
    other = given[::-1]
    wrong = (
        "DefinitionError: sample.node.alpha.zeta: must be there once, not for "
        "alpha.case.node and alpha.item.node"
    )
    got = said(lambda: walked(given))
    assert got == wrong
    got = said(lambda: walked(other))
    assert got == wrong


def test_the_same_tuple_is_refused_every_time() -> None:
    """R17: asked at once again, and again after a valid one, it is the same."""
    one = gives(shelf_and_box)
    shelf, box, by, other = one.shelf, one.box, one.Box.shelf, one.Box.other
    valid = gives(made_back, [(shelf, "boxes", box, by)])
    wrong: list[tuple[object, str]] = [
        ([], "structures: must be a tuple of structures"),
        ((box,), "structures: must be a tuple of structures"),
        (
            (
                gives(made_owned, box, by, one.Box.place),
                gives(made_owned, box, other, one.Box.place),
            ),
            (
                "sample.box: must be owned once, not by sample.box.other to "
                "sample.shelf and sample.box.shelf to sample.shelf"
            ),
        ),
        (
            gives(rows, ("sample.a", "sample.b"), ("sample.b", "sample.a")),
            "sample.a, sample.b: must not own each other",
        ),
        (
            gives(made_back, [(shelf, "boxes", box, by), (shelf, "boxes", box, other)]),
            (
                "sample.shelf.boxes: must be there once, not for sample.box.other and "
                "sample.box.shelf"
            ),
        ),
        (
            gives(made_back, [(shelf, "boxes", box, by), (shelf, "cases", box, by)]),
            (
                "sample.box.shelf: must have one way back, not sample.shelf.boxes and "
                "sample.shelf.cases"
            ),
        ),
    ]
    for given, words in wrong:
        refused = f"DefinitionError: {words}"
        got = said(lambda given=given: walked(given))
        assert got == refused, "first"
        got = said(lambda given=given: walked(given))
        assert got == refused, "again"
        passed = gives(walked, valid)
        assert passed is None, "a valid one"
        passed = gives(walked, valid)
        assert passed is None, "the valid one again"
        got = said(lambda given=given: walked(given))
        assert got == refused, "after"


def test_the_same_wrong_call_is_refused_every_time() -> None:
    """R17: no declaration remembers that it was asked."""
    one = gives(shelf_and_box)
    shelf, box, place = one.shelf, one.box, one.Box.place
    owned = "DefinitionError: sample.box: "
    calls: list[tuple[Callable[[], object], str]] = [
        (
            partial(Owned, box, by=one.Box.maybe, order=place),
            f"{owned}by must be a required link of its own",
        ),
        (
            partial(Owned, box, by=one.Box.itself, order=place),
            f"{owned}must not own itself",
        ),
        (
            partial(Owned, box, by=one.Box.shelf, order=one.Box.loose),
            f"{owned}order must be a required whole number of its own",
        ),
        (
            partial(Tree, shelf, by=one.Shelf.above),
            (
                "DefinitionError: sample.shelf: "
                "by must be an optional link of its own to itself"
            ),
        ),
        (
            partial(Reverse, shelf, "rank", box, by=one.Box.shelf),
            "DefinitionError: sample.shelf.rank: must not be a field too",
        ),
        (
            partial(Reverse, shelf, "boxes", box, by=one.Box.itself),
            (
                "DefinitionError: sample.shelf.boxes: "
                "by must be a link of its own from sample.box to sample.shelf"
            ),
        ),
        (
            partial(Reverse, shelf, "a.b", box, by=one.Box.shelf),
            (
                "DefinitionError: a.b: must be ASCII letters, digits and _, "
                "starting with a letter"
            ),
        ),
    ]
    for call, refused in calls:
        got = said(call)
        assert got == refused, "first"
        got = said(call)
        assert got == refused, "again"
        gives(Owned, box, by=one.Box.shelf, order=place)
        gives(Tree, shelf, by=one.Shelf.parent)
        gives(Reverse, shelf, "boxes", box, by=one.Box.shelf)
        got = said(call)
        assert got == refused, "after valid ones"


def test_modules_with_alike_names_stay_apart() -> None:
    """S15: only the very same module is the target's; its case counts."""

    expected = {
        "crm": "items",
        "crmplus": "crmplus.items",  # begins with the target's module
        "acrm": "acrm.items",  # ends with it
        "cr": "cr.items",  # shorter, its beginning
        "rm": "rm.items",  # shorter, its end
        "Crm": "Crm.items",  # differs in case only
        "crM": "crM.items",
        "c_rm": "c_rm.items",  # one character more
        "cr_m": "cr_m.items",
        "crm_": "crm_.items",
        "crm2": "crm2.items",  # a digit after it
        "crm0": "crm0.items",
    }

    def declare() -> tuple[object, ...]:
        class Node(Record):
            rank: Declared[int] = field(IntegerField())

        node = define(anew("crm.node"), 1, Node).doctype
        longer = define(anew("crmplus.node"), 1, Node).doctype

        class Item(Record):
            node: Declared[Ref[Node]] = field(Link(anew("crm.node"), Ref[Node]))

        class Other(Record):
            node: Declared[Ref[Node]] = field(Link(anew("crmplus.node"), Ref[Node]))

        backs = [
            (node, "items", define(anew(f"{module}.item"), 1, Item).doctype, Item.node)
            for module in expected
        ]
        source = define(anew("crm.other"), 1, Other).doctype
        return (node, longer, source, Other.node, *gives(made_back, backs))

    _, longer, source, by, *ways = gives(declare)
    given = tuple(ways)
    named = [read(way, "key") for way in given]
    assert named == list(expected.values()), "the whole name"
    backward = given[::-1]
    got = gives(walked, given)
    assert got is None, "all stand together"
    got = gives(walked, backward)
    assert got is None, "in either order"
    (short,) = gives(made_back, [(longer, "items", source, by)])
    short_key = read(short, "key")
    assert short_key == "crm.items", "a shorter source module"


def test_the_hash_of_an_owned_is_that_of_all_its_parts() -> None:
    """S8: ``==`` and ``hash`` are a data class's, over every part, the owner too."""
    one = gives(shelf_and_box)
    owned = gives(Owned, one.box, by=one.Box.shelf, order=one.Box.place)
    assert type(owned) is Owned, "an Owned is made"
    # No two valid ones differ in the owner alone, so ``==`` can't show it.
    parts = (one.box, "shelf", "place", "sample.shelf")
    got = gives(hash, owned)
    got_2 = gives(hash, parts)
    assert got == got_2, "every part is hashed"


#: Keys one step from ``sample.shelf``: each is another key.
NEAR = (
    "sample.shel",
    "sample.shelf_",
    "sample.shel_f",
    "sample.shelf0",
    "sample.shelf2",
    "sample.Shelf",
    "sample.shelF",
    "sampl.shelf",
    "sam_ple.shelf",
    "sample2.shelf",
)


def pointing(key: str, target: str) -> SimpleNamespace:
    """Declare rows of ``key`` whose links, one required and one not, say ``target``."""

    class Row(Record):
        up: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        maybe: Declared[Ref[Record] | None] = field(
            Nullable(Link(anew(target), Ref[Record])), default=None
        )
        at: Declared[int] = field(IntegerField())

    return SimpleNamespace(Row=Row, doctype=define(anew(key), 1, Row).doctype)


@pytest.mark.parametrize("near", NEAR)
def test_a_key_near_the_owners_own_is_another(near: str) -> None:
    """``Owned`` refuses only the very same key: this link goes to another."""
    one = gives(pointing, "sample.shelf", near)
    owned = gives(Owned, one.doctype, by=one.Row.up, order=one.Row.at)
    owner = read(owned, "owner")
    assert owner == near


@pytest.mark.parametrize("near", NEAR)
def test_a_link_to_a_near_key_is_no_link_to_itself(near: str) -> None:
    """``Tree``: the link points to its own DocType, not to one near it."""
    one = gives(pointing, "sample.shelf", near)
    got = said(lambda: Tree(one.doctype, by=one.Row.maybe))
    assert got == (
        "DefinitionError: sample.shelf: "
        "by must be an optional link of its own to itself"
    )


@pytest.mark.parametrize("near", NEAR)
def test_a_link_to_a_near_key_does_not_come_here(near: str) -> None:
    """``Reverse``: the link points to ``doctype``, not to one near it."""
    shelf = gives(shelf_and_box).shelf
    one = gives(pointing, "sample.row", near)
    got = said(lambda: Reverse(shelf, "rows", one.doctype, by=one.Row.maybe))
    assert got == (
        "DefinitionError: sample.shelf.rows: "
        "by must be a link of its own from sample.row to sample.shelf"
    )


@pytest.mark.parametrize("near", NEAR)
def test_near_keys_are_owned_each_once_and_close_no_circle(near: str) -> None:
    """All together: a key is the whole key, as a row and as an owner."""
    assert checked(("sample.shelf", "sample.top"), (near, "sample.top")) == "made"
    assert checked(("sample.shelf", "sample.mid"), ("sample.mid", near)) == "made"
    assert checked((near, "sample.mid"), ("sample.mid", "sample.shelf")) == "made"


def rows_at(key: str, target: str) -> tuple[type[Record], object]:
    """Declare rows of ``key`` with links of near names, all to ``target``."""

    class Source(Record):
        up: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        on: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        u_p: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        up_: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        up2: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        Up: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))
        u: Declared[Ref[Record]] = field(Link(anew(target), Ref[Record]))

    return Source, define(anew(key), 1, Source).doctype


def backs_of(*ways: tuple[str, str, str, str]) -> tuple[object, ...]:
    """Give a way back for each target key, name, source key and name of its link."""
    made = []
    targets: dict[str, object] = {}
    sources: dict[tuple[str, str], tuple[type[Record], object]] = {}
    for target, name, key, link in ways:
        if target not in targets:

            class Target(Record):
                rank: Declared[int] = field(IntegerField())

            targets[target] = define(anew(target), 1, Target).doctype
        if (key, target) not in sources:
            sources[key, target] = gives(rows_at, key, target)
        row, source = sources[key, target]
        back = gives(Reverse, targets[target], name, source, by=vars(row)[link])
        made.append(back)
    return tuple(made)


@pytest.mark.parametrize("near", NEAR)
def test_near_keys_have_their_own_ways_back(near: str) -> None:
    """One name at two near targets is there once each; so is a link of a source."""
    at_targets = gives(
        backs_of,
        ("sample.shelf", "rows", "sample.row", "up"),
        (near, "rows", "sample.row", "on"),
    )
    got = gives(walked, at_targets)
    assert got is None
    of_sources = gives(
        backs_of,
        ("sample.top", "rows", "sample.shelf", "up"),
        ("sample.top", "others", near, "up"),
    )
    got = gives(walked, of_sources)
    assert got is None


@pytest.mark.parametrize("link", ["u_p", "up_", "up2", "Up", "u"])
def test_two_links_with_near_names_each_have_a_way_back(link: str) -> None:
    given = gives(
        backs_of,
        ("sample.top", "rows", "sample.row", "up"),
        ("sample.top", "others", "sample.row", link),
    )
    got = gives(walked, given)
    assert got is None


@pytest.mark.parametrize(
    "name",
    [
        " boxes",
        "boxes ",
        "boxes\t",
        "boxes\n",
        "box\u200bes",
        "box\x00es",
        "\uff42oxes",
        "boxe\u017f",
        "box\u00e9s",
        "boxe\u0301s",
    ],
)
def test_a_name_that_only_looks_like_a_name_is_refused(name: str) -> None:
    """``Reverse``: the name is a name (K04), as it was given."""
    one = gives(shelf_and_box)
    got = said(lambda: Reverse(one.shelf, name, one.box, by=one.Box.shelf))
    assert got == (
        f"DefinitionError: {name}: must be ASCII letters, digits and _, "
        "starting with a letter"
    )


@pytest.mark.parametrize("name", ["ran_k", "rank_", "Rank", "ranK", "ranks", "ran"])
def test_a_name_near_a_fields_name_is_free(name: str) -> None:
    """``Reverse``: only the very name of a field of the target is taken."""
    one = gives(shelf_and_box)
    back = gives(Reverse, one.shelf, name, one.box, by=one.Box.shelf)
    got = gives(lambda: (back.name, back.key))
    assert got == (name, name)


class Agreeing(type):
    """A class of classes that calls each of its own equal to every other."""

    @override
    def __eq__(cls, other: object) -> bool:
        return True

    @override
    def __hash__(cls) -> int:
        return 0


def passing_for(name: str) -> object:
    """Give an object whose class says it is the class of that name of the module."""
    said_so = {"__module__": "dotmac_core.structure", "__qualname__": name}
    return type(name, (), said_so)()


@pytest.mark.parametrize("name", ["Owned", "Tree", "Reverse"])
def test_a_class_that_says_it_is_one_of_the_three_is_none(name: str) -> None:
    other = gives(passing_for, name)
    got = said(lambda: walked((other,)))
    assert got == "DefinitionError: structures: must be a tuple of structures"


def test_a_tuple_class_that_calls_itself_equal_is_no_tuple() -> None:
    class Own(tuple[object, ...], metaclass=Agreeing):
        __slots__ = ()

    given = gives(Own)
    got = said(lambda: walked(given))
    assert got == "DefinitionError: structures: must be a tuple of structures"


@pytest.mark.parametrize("how", ["equal by its class", "says its class"])
def test_a_kind_that_passes_for_integer_field_orders_nothing(how: str) -> None:
    """``order`` is its own ``IntegerField``: the real class says which kind it is."""

    class Kinds(Agreeing, type(IntegerField)):
        pass

    @dataclass(frozen=True)
    class Equal(IntegerField, metaclass=Kinds):
        pass

    @dataclass(frozen=True)
    class Claims(IntegerField):
        @property
        @override
        def __class__(self) -> type:
            return IntegerField

    kind = Equal if how == "equal by its class" else Claims

    def declare() -> tuple[object, ...]:
        class Node(Record):
            rank: Declared[int] = field(IntegerField())

        class Row(Record):
            up: Declared[Ref[Node]] = field(Link(anew("sample.node"), Ref[Node]))
            at: Declared[int] = field(kind())

        return define(anew("sample.row"), 1, Row).doctype, Row.up, Row.at

    doctype, by, order = gives(declare)
    got = said(lambda: Owned(doctype, by=by, order=order))
    assert got == (
        "DefinitionError: sample.row: order must be a required whole number of its own"
    )


def every_order(parts: tuple[object, ...]) -> set[str]:
    """Say what is said of those parts, in each order that they can stand in."""
    return {said(lambda given=given: walked(given)) for given in permutations(parts)}


def owned_by(*rows: tuple[str, str]) -> tuple[object, ...]:
    """Give an ``Owned`` of one ``sample.part`` for each name of a link and order."""
    keys = {"a": "alpha.order", "b": "beta.box", "c": "gamma.bin"}

    class Part(Record):
        a: Declared[Ref[Record]] = field(Link(anew(keys["a"]), Ref[Record]))
        b: Declared[Ref[Record]] = field(Link(anew(keys["b"]), Ref[Record]))
        c: Declared[Ref[Record]] = field(Link(anew(keys["c"]), Ref[Record]))
        x: Declared[int] = field(IntegerField())
        y: Declared[int] = field(IntegerField())
        z: Declared[int] = field(IntegerField())

    part = define(anew("sample.part"), 1, Part).doctype
    return tuple(
        gives(Owned, part, by=vars(Part)[by], order=vars(Part)[order])
        for by, order in rows
    )


A = "sample.part.a to alpha.order"
B = "sample.part.b to beta.box"
C = "sample.part.c to gamma.bin"


@pytest.mark.parametrize(
    ("rows", "named"),
    [
        ([("b", "x"), ("a", "x")], f"by {A} and {B}"),
        ([("c", "x"), ("a", "y"), ("b", "z")], f"by {A}, {B} and {C}"),
        ([("b", "x"), ("a", "x"), ("b", "x")], f"by {A} and {B}"),
        ([("a", "y"), ("a", "x"), ("b", "x")], f"by {A} and {B}"),
        (
            [("a", "y"), ("a", "x")],
            f"by {A} in the orders sample.part.x and sample.part.y",
        ),
        (
            [("a", "z"), ("a", "x"), ("a", "y")],
            f"by {A} in the orders sample.part.x, sample.part.y and sample.part.z",
        ),
        (
            [("a", "y"), ("a", "x"), ("a", "y")],
            f"by {A} in the orders sample.part.x and sample.part.y",
        ),
        ([("a", "x"), ("a", "x")], f"again by {A}"),
        ([("a", "x"), ("a", "x"), ("a", "x")], f"again by {A}"),
    ],
    ids=[
        "two links",
        "three links",
        "a link twice beside another",
        "two orders beside another link",
        "one link, two orders",
        "one link, three orders",
        "one link, one order twice",
        "the same twice",
        "the same three times",
    ],
)
def test_owned_once_names_every_link(rows: list[tuple[str, str]], named: str) -> None:
    given = gives(owned_by, *rows)
    got = gives(every_order, given)
    assert got == {f"DefinitionError: sample.part: must be owned once, not {named}"}


def two_links_of_one_name() -> tuple[object, ...]:
    """Give an ``Owned`` twice by one name, that points to another owner in each."""
    made = []
    for owner in ("beta.box", "alpha.order"):

        class Part(Record):
            up: Declared[Ref[Record]] = field(Link(anew(owner), Ref[Record]))
            at: Declared[int] = field(IntegerField())

        part = define(anew("sample.part"), 1, Part).doctype
        made.append(gives(Owned, part, by=Part.up, order=Part.at))
    return tuple(made)


def test_one_name_of_a_link_to_two_owners_is_told_as_two() -> None:
    given = gives(two_links_of_one_name)
    got = gives(every_order, given)
    assert got == {
        (
            "DefinitionError: sample.part: must be owned once, not by "
            "sample.part.up to alpha.order and sample.part.up to beta.box"
        )
    }


@pytest.mark.parametrize(
    ("sources", "told"),
    [
        (
            ["alpha.item", "alpha.case"],
            (
                "alpha.notes: must be there once, "
                "not for alpha.case.node and alpha.item.node"
            ),
        ),
        (
            ["sample.item", "sample.case", "sample.item"],
            "notes: must be there once, not for sample.case.node and sample.item.node",
        ),
        (
            ["sample.item", "sample.item", "sample.item"],
            "notes: must be there once, not again for sample.item.node",
        ),
    ],
    ids=["two", "a link twice beside another", "the same three times"],
)
def test_there_once_names_every_link(sources: list[str], told: str) -> None:
    one = gives(modules)
    of = {
        "sample.item": one.sample_item,
        "sample.case": one.sample_case,
        "alpha.item": one.alpha_item,
        "alpha.case": one.alpha_case,
    }
    given = gives(made_back, [(one.node, "notes", of[key], one.by) for key in sources])
    got = gives(every_order, given)
    assert got == {f"DefinitionError: sample.node.{told}"}


@pytest.mark.parametrize(
    ("names", "named"),
    [
        (["rows", "lines"], "sample.node.lines and sample.node.rows"),
        (
            ["rows", "Rows", "lines"],
            "sample.node.Rows, sample.node.lines and sample.node.rows",
        ),
    ],
    ids=["two", "three"],
)
def test_one_way_back_names_every_name(names: list[str], named: str) -> None:
    one = gives(modules)
    node, by, source = one.node, one.by, one.sample_item
    given = gives(made_back, [(node, name, source, by) for name in names])
    got = gives(every_order, given)
    assert got == {
        "DefinitionError: sample.item.node: must have one way back, not " + named
    }


def owned_in(*revisions: int) -> tuple[object, ...]:
    """Give an ``Owned`` of ``sample.part`` for each revision, by the one link."""
    made = []
    for revision in revisions:

        class Part(Record):
            up: Declared[Ref[Record]] = field(Link(anew("alpha.order"), Ref[Record]))
            at: Declared[int] = field(IntegerField())

        part = define(anew("sample.part"), revision, Part).doctype
        made.append(gives(Owned, part, by=Part.up, order=Part.at))
    return tuple(made)


@pytest.mark.parametrize(
    ("revisions", "named"),
    [
        ((1, 2), "in revisions 1 and 2"),
        ((10, 2), "in revisions 2 and 10"),
        ((3, 1, 2), "in revisions 1, 2 and 3"),
        ((2, 1, 2), "in revisions 1 and 2"),
        ((1, 10**5000), "in revisions 1 and int"),
    ],
    ids=["two", "by number", "three", "one of them twice", "a very long number"],
)
def test_one_link_in_two_revisions_names_them(
    revisions: tuple[int, ...], named: str
) -> None:
    given = gives(owned_in, *revisions)
    got = gives(every_order, given)
    assert got == {
        (
            "DefinitionError: sample.part: must be owned once, "
            f"not by sample.part.up to alpha.order {named}"
        )
    }


def test_the_same_revision_twice_is_said_again() -> None:
    given = gives(owned_in, 2, 2)
    got = gives(every_order, given)
    assert got == {
        (
            "DefinitionError: sample.part: must be owned once, "
            "not again by sample.part.up to alpha.order"
        )
    }


def back_over_an_extensions_field() -> str:
    """Give a way back that module ``hr`` names as its field of the target is named."""

    class Target(Record):
        rank: Declared[int] = field(IntegerField())

    class More(Record):
        share: Declared[int] = field(IntegerField(), default=0)

    schema = schema_of(Target).extended("hr", schema_of(More))
    target = define(anew("sample.target"), 1, Target, schema=schema).doctype

    class Source(Record):
        up: Declared[Ref[Target]] = field(Link(anew("sample.target"), Ref[Target]))

    source = define(anew("hr.source"), 1, Source).doctype
    back = gives(Reverse, target, "share", source, by=Source.up)
    return gives(lambda: back.key)


def test_the_whole_name_of_an_extensions_field_passes_here() -> None:
    """K08b judges it against the registry: ``Reverse`` sees the record's own."""
    got = said(back_over_an_extensions_field)
    assert got == "made"
