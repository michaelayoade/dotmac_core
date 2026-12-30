from typing import override

from dotmac_core.declared import Declared, field
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.doctype import AnyDocType, DocType, define
from dotmac_core.schema import Record, schema_of
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Info:
    """Looks like a DocType, and is none."""

    key = "sample.node"
    revision = 1
    record: type[Record] = Node
    schema = schema_of(Node)


class Other(AnyDocType):
    """Built on what may be read of a DocType, and is none."""

    @override
    def __repr__(self) -> str:
        return self.key


NODE = define("sample.node", 1, Node).doctype
about = Description(NODE)
Description(Node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Description(NODE, NODE)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Description(NODE).fields = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
about.doctype = NODE  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
kind: DocType[Record] = about.doctype  # expect-mypy: assignment expect-pyright: reportAssignmentType
exact: DocType[Node] = Description(define("sample.node", 1, Node).doctype).doctype  # expect-mypy: assignment expect-pyright: reportAssignmentType
Constraint(7, 1)  # expect-mypy: arg-type expect-pyright: reportArgumentType
constraints_of(NODE)  # expect-mypy: arg-type expect-pyright: reportArgumentType
total = constraints_of(about.fields[0])[0].value + 1  # expect-mypy: operator expect-pyright: reportOperatorIssue expect-pyright: reportUnknownVariableType
size: int = constraints_of(about.fields[0])[0].value  # expect-mypy: assignment expect-pyright: reportAssignmentType
Constraint("limit", 1).value = 2  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
Description(Info())  # expect-mypy: arg-type expect-pyright: reportArgumentType
AnyDocType("sample.node", 1, Node, schema_of(Node))  # expect-mypy: abstract expect-pyright: reportAbstractUsage
Description(Other("sample.node", 1, Node, schema_of(Node)))  # expect-mypy: abstract expect-pyright: reportAbstractUsage
