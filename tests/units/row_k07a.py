"""K07a Link: the public calls, written by hand from docs/K07a-link.md."""

from types import SimpleNamespace

from fixed import gives, read

from dotmac_core.declared import Declared, field
from dotmac_core.link import (
    Link,
    OnDelete,
    WrongTarget,
    link_of,
    may_be_null,
)
from dotmac_core.schema import Member, Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.link"
#: Each public name and what it has.
MEMBERS = {
    "OnDelete": {"RESTRICT"},
    "LinkFault": set(),
    "WrongTarget": {"target"},
    "Link": {"target", "to", "on_delete", "value_type", "written_type", "validate"},
    "Pointer": {"target", "to", "on_delete"},
    "link_of": set(),
    "may_be_null": set(),
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "WrongTarget": "target",
    "Link": "target written *on_delete=",
    "Link.validate": "value",
    "link_of": "member",
    "may_be_null": "member",
}


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    word = gives(TextField, max_length=9)

    def node() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(word)

        return Node

    record = gives(node)
    written = gives(Ref.__class_getitem__, record)
    link = gives(Link, "sample.node", written)
    schema = gives(schema_of, record)
    member = gives(Member, "one", link)
    return SimpleNamespace(
        written=written, link=link, member=member, members=read(schema, "members")
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "WrongTarget": (WrongTarget, {"target": "sample.node"}),
        "Link": (
            Link,
            {
                "target": "sample.node",
                "written": w.written,
                "on_delete": OnDelete.RESTRICT,
            },
        ),
        "Link.validate": (w.link.validate, {"value": None}),
        "link_of": (link_of, {"member": w.member}),
        "may_be_null": (may_be_null, {"member": w.member}),
    }
