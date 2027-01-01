"""K07b Structure: the public calls, written by hand from docs/K07b-structure.md."""

from types import SimpleNamespace

from fixed import gives, read

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree, check_structures

MODULE = "dotmac_core.structure"
#: Each public name and what it has.
MEMBERS = {
    "Owned": {"doctype", "by", "order", "owner"},
    "Tree": {"doctype", "by"},
    "Reverse": {"doctype", "name", "source", "by", "key"},
    "Structure": set(),
    "check_structures": set(),
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "Owned": "doctype *by *order",
    "Tree": "doctype *by",
    "Reverse": "doctype name source *by",
    "check_structures": "structures",
}


def world() -> SimpleNamespace:
    """The parts of the right calls."""

    def declare() -> SimpleNamespace:
        class Knot(Record):
            parent: Declared[Ref["Knot"] | None] = field(
                Nullable(Link("sample.node", Ref["Knot"])), default=None
            )

        class Item(Record):
            node: Declared[Ref[Knot]] = field(Link("sample.node", Ref[Knot]))
            position: Declared[int] = field(IntegerField())

        return SimpleNamespace(Knot=Knot, Item=Item)

    made = gives(declare)
    node = read(gives(define, "sample.node", 1, made.Knot), "doctype")
    item = read(gives(define, "sample.item", 1, made.Item), "doctype")
    return SimpleNamespace(Knot=made.Knot, Item=made.Item, node=node, item=item)


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    owned = gives(Owned, w.item, by=w.Item.node, order=w.Item.position)
    return {
        "Owned": (
            Owned,
            {"doctype": w.item, "by": w.Item.node, "order": w.Item.position},
        ),
        "Tree": (Tree, {"doctype": w.node, "by": w.Knot.parent}),
        "Reverse": (
            Reverse,
            {
                "doctype": w.node,
                "name": "items",
                "source": w.item,
                "by": w.Item.node,
            },
        ),
        "check_structures": (check_structures, {"structures": (owned,)}),
    }
