from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.graph import Graph, check_waits, link_at
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Tree


class Node(Record):
    at: Declared[int] = field(IntegerField())
    up: Declared[Ref["Node"] | None] = field(
        Nullable(Link("sample.node", Ref["Node"])), default=None
    )


NODE = define("sample.node", 1, Node).doctype
HERE = Registry((Owner("sample", (NODE,)),))
GRAPH = Graph(HERE)
STRUCTURE = Tree(NODE, by=Node.up)

Graph()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Graph(())  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, [])  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, STRUCTURE)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, (NODE,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, (), {"measure"})  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, (), "measure")  # expect-mypy: arg-type expect-pyright: reportArgumentType
Graph(HERE, (), frozenset({1}))  # expect-mypy: arg-type expect-pyright: reportArgumentType
GRAPH.pointing_to("sample.node")  # expect-mypy: arg-type expect-pyright: reportArgumentType
GRAPH.structures  # expect-mypy: attr-defined expect-pyright: reportAttributeAccessIssue expect-pyright: reportUnknownMemberType
GRAPH.links = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
check_waits("sample.node.at", "at", "measure.point")  # expect-mypy: arg-type expect-pyright: reportArgumentType
link_at("sample.node.at", "at")  # expect-mypy: arg-type expect-pyright: reportArgumentType
