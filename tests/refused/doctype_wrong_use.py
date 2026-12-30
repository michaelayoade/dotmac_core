from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, DocType, define
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Item(Record):
    name: Declared[str] = field(TextField(max_length=9))


def batch[R: Record](doctype: DocType[R], record: R) -> list[R]:
    return [doctype.checked(record)]


def load[R: Record](doctype: DocType[R], ref: Ref[R]) -> DocType[R]:
    return ref.expect(doctype)


class Store:
    def save[R: Record](self, doctype: DocType[R], record: R) -> R:
        return doctype.checked(record)


ITEM = define("sample.item", 1, Item).doctype
NODE_REF = Ref(define("sample.node", 1, Node).doctype, UUID(int=7))
store = Store()
rows: list[Record] = []
refs: list[Ref[Record]] = []

define("sample.node", 1, str)  # expect-mypy: type-var expect-pyright: reportArgumentType
define("sample.node", "1", Node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
define("sample.node", 1, Node())  # expect-mypy: arg-type expect-mypy: call-arg expect-pyright: reportArgumentType expect-pyright: reportCallIssue
node = define("sample.node", 1, Node)
node.doctype = define("sample.node", 1, Node).doctype  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
node.doctype.revision = 2  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
other: type[Item] = node.doctype.record  # expect-mypy: assignment expect-pyright: reportAssignmentType

rows.extend(batch(ITEM, Node(name="a")))  # expect-mypy: arg-type expect-pyright: reportArgumentType
rows.extend(batch(define("sample.item", 1, Item).doctype, Node(name="a")))  # expect-mypy: arg-type expect-pyright: reportArgumentType
batch(define("sample.item", 1, Item).doctype, Node(name="a"))  # expect-mypy: misc expect-pyright: reportArgumentType
store.save(define("sample.item", 1, Item).doctype, Node(name="a"))  # expect-mypy: misc expect-pyright: reportArgumentType
rows.append(store.save(define("sample.item", 1, Item).doctype, Node(name="a")))  # expect-mypy: misc expect-pyright: reportArgumentType
load(define("sample.item", 1, Item).doctype, NODE_REF)  # expect-mypy: misc expect-pyright: reportArgumentType
refs.append(Ref(define("sample.item", 1, Item).doctype, UUID(int=7)))  # expect-mypy: arg-type expect-pyright: reportArgumentType
wide: DocType[Record] = define("sample.item", 1, Item).doctype  # expect-mypy: assignment expect-pyright: reportAssignmentType
wider: DocType[Record] = ITEM  # expect-mypy: assignment expect-pyright: reportAssignmentType
Defined[Node](ITEM)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Defined("sample.item")  # expect-mypy: arg-type expect-pyright: reportArgumentType

DocType("sample.node", 1, Node)  # expect-mypy: arg-type expect-mypy: call-arg expect-pyright: reportCallIssue
DocType[Node]("sample.item", 1, Item)  # expect-mypy: arg-type expect-mypy: call-arg expect-pyright: reportCallIssue
rows.extend(batch(DocType("sample.item", 1, Item), Node(name="a")))  # expect-mypy: arg-type expect-mypy: call-arg expect-pyright: reportCallIssue expect-pyright: reportUnknownArgumentType
