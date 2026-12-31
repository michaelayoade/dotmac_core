"""K08a Registry: the public calls, written by hand from docs/K08a-registry.md."""

from types import SimpleNamespace

from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.registry"
#: Each public name and what it has.
MEMBERS = {
    "UnknownDocType": {"key"},
    "Owner": {"name", "doctypes"},
    "Registry": {"owners", "doctypes", "__getitem__", "find"},
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "UnknownDocType": "key",
    "Owner": "name doctypes=",
    "Registry": "owners",
    "Registry[]": "record",
    "Registry.find": "key",
}


def declared() -> type[Record]:
    word = gives(TextField, max_length=9)

    def node() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(word)

        return Node

    return gives(node)


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    node = declared()
    defined = gives(define, "sample.node", 1, node)
    owner = gives(Owner, "sample", (defined.doctype,))
    return SimpleNamespace(
        Node=node,
        defined=defined,
        doctype=defined.doctype,
        owner=owner,
        registry=gives(Registry, (owner,)),
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "UnknownDocType": (UnknownDocType, {"key": "sample.node"}),
        "Owner": (Owner, {"name": "sample", "doctypes": (w.doctype,)}),
        "Registry": (Registry, {"owners": (w.owner,)}),
        "Registry[]": (w.registry.__getitem__, {"record": w.Node}),
        "Registry.find": (w.registry.find, {"key": "sample.node"}),
    }
