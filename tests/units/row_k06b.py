"""K06b Identity and snapshot: the public calls, by hand from docs/K06b-snapshot.md."""

from types import SimpleNamespace
from uuid import UUID

from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.snapshot"
#: Each public name and what it has.
MEMBERS = {
    "Ref": {"target", "id", "expect", "at"},
    "Snapshot": {"doctype", "ref", "version", "record", "next"},
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "Ref": "doctype identity",
    "Ref.expect": "doctype",
    "Ref.at": "doctype version record",
    "Snapshot.next": "record",
}


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    word = gives(TextField, max_length=9)

    def node() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(word, default="a")

        return Node

    record = gives(node)
    doctype = gives(define, "sample.node", 1, record).doctype
    identity = UUID(int=7)
    ref = gives(Ref, doctype, identity)
    value = gives(record)
    return SimpleNamespace(
        doctype=doctype,
        identity=identity,
        ref=ref,
        value=value,
        shot=gives(ref.at, doctype, 1, value),
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "Ref": (Ref, {"doctype": w.doctype, "identity": w.identity}),
        "Ref.expect": (w.ref.expect, {"doctype": w.doctype}),
        "Ref.at": (
            w.ref.at,
            {"doctype": w.doctype, "version": 1, "record": w.value},
        ),
        "Snapshot.next": (w.shot.next, {"record": w.value}),
    }
