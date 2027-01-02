from dotmac_core.assembly import Assembly
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import NoLifecycle
from dotmac_core.module import Module, Needs
from dotmac_core.schema import Record


class Node(Record):
    at: Declared[int] = field(IntegerField())


class Point(Record):
    at: Declared[int] = field(IntegerField())


NODE = define("sample.node", 1, Node).doctype
NEEDS = Needs(module="sample", lowest=1, highest=1)
SAMPLE = Module(
    name="sample",
    version=1,
    stores=True,
    doctypes=(NODE,),
    lives=(NoLifecycle(NODE),),
)
MADE = Assembly((SAMPLE,), enabled=frozenset({"sample"}))

# Left out, or given by position.
Module(name="sample", version=1)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Needs(module="sample", lowest=1)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Assembly((SAMPLE,))  # expect-mypy: call-arg expect-pyright: reportCallIssue
Needs("sample", lowest=1, highest=1)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Module("sample", version=1, stores=True)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Assembly((SAMPLE,), frozenset())  # expect-mypy: call-arg expect-pyright: reportCallIssue

# Of another type.
Module(name="sample", version="1", stores=True)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Module(name="a", version=1, stores=True, needs=("sample",))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Module(name="a", version=1, stores=True, needs=(SAMPLE,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Module(name="a", version=1, stores=True, doctypes=(Node,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Module(name="a", version=1, stores=True, structures=(NODE,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Module(name="a", version=1, stores=True, doctypes=[NODE])  # expect-mypy: arg-type expect-pyright: reportArgumentType
Assembly((NODE,), enabled=frozenset())  # expect-mypy: arg-type expect-pyright: reportArgumentType
Assembly([SAMPLE], enabled=frozenset())  # expect-mypy: arg-type expect-pyright: reportArgumentType
Assembly((SAMPLE,), enabled={"sample"})  # expect-mypy: arg-type expect-pyright: reportArgumentType
Assembly((SAMPLE,), enabled=("sample",))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Needs(module=SAMPLE, lowest=1, highest=1)  # expect-mypy: arg-type expect-pyright: reportArgumentType
MADE.presence(SAMPLE)  # expect-mypy: arg-type expect-pyright: reportArgumentType

# Changed, or read as what it isn't.
MADE.enabled = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
SAMPLE.version = 2  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
WRONG: DocType[Point] = MADE.graph.registry[Node].doctype  # expect-mypy: assignment expect-pyright: reportAssignmentType
