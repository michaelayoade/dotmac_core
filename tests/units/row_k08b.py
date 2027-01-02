"""K08b Graph: the public calls, written by hand from docs/K08b-graph.md.

Signatures only: the near misses and the silence of the other rows are not asked here.
"""

from types import SimpleNamespace

from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.graph import Bond, Connection, Graph, Inactive, check_waits, link_at
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref

MODULE = "dotmac_core.graph"
#: Each public name and what it has.
MEMBERS = {
    "Bond": {"LINK", "OWNER", "PARENT"},
    "Connection": {"start", "by", "end", "bond", "order", "reverse"},
    "Inactive": {"start", "by", "target", "reverse"},
    "Graph": {"registry", "links", "inactive", "pointing_to"},
    "check_waits": set[str](),
    "link_at": set[str](),
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "Connection": "start by end bond order reverse",
    "Inactive": "start by target reverse",
    "Graph": "registry structures= may_be_absent=",
    "Graph.pointing_to": "doctype",
    "check_waits": "where member target",
    "link_at": "where member",
}


def world() -> SimpleNamespace:
    """The parts of the right calls."""

    def node() -> type[Record]:
        class Node(Record):
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.node", Ref[Record])), default=None
            )

        return Node

    record = gives(node)
    doctype = gives(define, "sample.node", 1, record).doctype
    owner = gives(Owner, "sample", (doctype,))
    registry = gives(Registry, (owner,))
    schema = gives(schema_of, record)
    return SimpleNamespace(
        doctype=doctype,
        registry=registry,
        graph=gives(Graph, registry),
        member=gives(getattr, schema, "members")[0],
        bond=gives(getattr, Bond, "LINK"),
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    ends = {"start": w.doctype, "by": "up"}
    return {
        "Connection": (
            Connection,
            {**ends, "end": w.doctype, "bond": w.bond, "order": "", "reverse": ""},
        ),
        "Inactive": (Inactive, {**ends, "target": "sample.node", "reverse": ""}),
        "Graph": (
            Graph,
            {"registry": w.registry, "structures": (), "may_be_absent": frozenset()},
        ),
        "Graph.pointing_to": (
            gives(getattr, w.graph, "pointing_to"),
            {"doctype": w.doctype},
        ),
        "check_waits": (
            check_waits,
            {"where": "sample.node.up", "member": w.member, "target": "sample.node"},
        ),
        "link_at": (link_at, {"where": "sample.node.up", "member": w.member}),
    }
