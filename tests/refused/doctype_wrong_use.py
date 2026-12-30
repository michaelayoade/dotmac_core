from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Other(Record):
    name: Declared[str] = field(TextField(max_length=9))


DocType("sample.node", 1, str)  # expect-mypy: type-var expect-pyright: reportArgumentType
DocType("sample.node", "1", Node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
node = DocType("sample.node", 1, Node)
node.revision = 2  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
other: type[Other] = node.record  # expect-mypy: assignment expect-pyright: reportAssignmentType
