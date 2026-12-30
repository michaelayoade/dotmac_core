from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.link import Link, link_of, may_be_null
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Tag(Record):
    name: Declared[str] = field(TextField(max_length=9))


NODE = define("sample.node", 1, Node).doctype
TAG = define("sample.tag", 1, Tag).doctype


class Item(Record):
    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))


class Defaults(Record):
    one: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]), default=Ref(TAG, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType
    two: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]), default=Ref(define("sample.tag", 1, Tag).doctype, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType


class Wide(Record):
    to: Declared[Ref[Record]] = field(Link("sample.node", Ref[Record]))


class Required(Record):
    node: Declared[Ref[Node]] = field(Nullable(Link("sample.node", Ref[Node])))  # expect-mypy: arg-type expect-pyright: reportAssignmentType


class Another(Record):
    node: Declared[Ref[Tag]] = field(Link("sample.node", Ref[Node]))  # expect-mypy: arg-type expect-pyright: reportAssignmentType


Item(node=Ref(TAG, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Item(node=Ref(define("sample.tag", 1, Tag).doctype, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Wide(to=Ref(NODE, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Wide(to=Ref(define("sample.node", 1, Node).doctype, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Item(node=UUID(int=7))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Item(node=None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Item()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Link("sample.node", Node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Link("sample.node")  # expect-mypy: call-arg expect-pyright: reportCallIssue
Link("sample.node", Ref[int])  # expect-mypy: type-var expect-pyright: reportArgumentType expect-pyright: reportInvalidTypeArguments
Link("sample.node", Ref[Node], on_delete="cascade")  # expect-mypy: arg-type expect-pyright: reportArgumentType
Link[Tag]("sample.node", Ref[Node])  # expect-mypy: arg-type expect-pyright: reportArgumentType
Link("sample.node", Ref[Node]).target = "sample.tag"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
link_of(NODE)  # expect-mypy: arg-type expect-pyright: reportArgumentType
may_be_null("node")  # expect-mypy: arg-type expect-pyright: reportArgumentType
