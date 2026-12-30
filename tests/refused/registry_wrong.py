from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Item(Record):
    name: Declared[str] = field(TextField(max_length=9))


def load[R: Record](doctype: DocType[R], ref: Ref[R]) -> DocType[R]:
    return ref.expect(doctype)


def save[R: Record](doctype: DocType[R], record: R) -> R:
    return doctype.checked(record)


def batch[R: Record](doctype: DocType[R], record: R) -> list[R]:
    return [doctype.checked(record)]


NODE = define("sample.node", 1, Node).doctype
ITEM = define("sample.item", 1, Item).doctype
HERE = Registry((Owner("sample", (NODE, ITEM)),))
HERE[int]  # expect-mypy: type-var expect-pyright: reportArgumentType
kind: DocType[Item] = HERE[Node].doctype  # expect-mypy: assignment expect-pyright: reportAssignmentType
save(HERE[Item].doctype, Node(name="a"))  # expect-mypy: misc expect-pyright: reportArgumentType
load(HERE[Item].doctype, Ref(HERE[Node].doctype, UUID(int=7)))  # expect-mypy: misc expect-pyright: reportArgumentType
rows: list[Record] = []
rows.extend(batch(HERE[Item].doctype, Node(name="a")))  # expect-mypy: arg-type expect-pyright: reportArgumentType
batch(HERE[Item].doctype, Node(name="a"))  # expect-mypy: misc expect-pyright: reportArgumentType
rows.extend([save(HERE[Item].doctype, Node(name="a"))])  # expect-mypy: misc expect-pyright: reportArgumentType
rows.extend(batch(ITEM, Node(name="a")))  # expect-mypy: arg-type expect-pyright: reportArgumentType
rows.extend(batch(HERE[Item], Node(name="a")))  # expect-mypy: arg-type expect-pyright: reportArgumentType
batch(HERE[Item], Node(name="a"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
HERE.find("sample.node").value  # expect-mypy: union-attr expect-pyright: reportUnknownMemberType expect-pyright: reportAttributeAccessIssue
Registry((NODE,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owner("sample", (Node,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Owner(7)  # expect-mypy: arg-type expect-pyright: reportArgumentType
HERE.doctypes = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
HERE.owners = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
HERE[Node] = NODE  # expect-mypy: index expect-pyright: reportIndexIssue
Registry((), ())  # expect-mypy: call-arg expect-pyright: reportCallIssue
UnknownDocType(7)  # expect-mypy: arg-type expect-pyright: reportArgumentType
