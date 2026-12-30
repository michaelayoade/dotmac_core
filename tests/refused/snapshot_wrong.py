from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref, Snapshot
from dotmac_core.text_field import TextField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Tag(Record):
    name: Declared[str] = field(TextField(max_length=9))


def load[R: Record](doctype: DocType[R], ref: Ref[R]) -> DocType[R]:
    return ref.expect(doctype)


def save[R: Record](doctype: DocType[R], record: R) -> R:
    return doctype.checked(record)


NODE = define("sample.node", 1, Node).doctype
TAG = define("sample.tag", 1, Tag).doctype
one = Ref(NODE, UUID(int=7))
Node(name="a", version=2)  # expect-mypy: call-arg expect-pyright: reportCallIssue
load(TAG, one)  # expect-mypy: misc expect-pyright: reportArgumentType
wide: Ref[Record] = one  # expect-mypy: assignment expect-pyright: reportAssignmentType
other: Ref[Tag] = one  # expect-mypy: assignment expect-pyright: reportAssignmentType
one.at(TAG, 1, Node(name="a"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Ref(TAG, UUID(int=7)).at(TAG, 1, Node(name="a"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
one.at(NODE, 1, Tag(name="a"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Snapshot(TAG, one, 1, Node(name="a"))  # expect-mypy: call-arg expect-pyright: reportCallIssue
one.at(NODE, 1, Node(name="a")).next(Tag(name="a"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Ref(NODE, "x")  # expect-mypy: arg-type expect-pyright: reportArgumentType
one.at(NODE, 1, Node(name="a")).version = 2  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
any_ref: Ref[Record] = Ref(TAG, UUID(int=7))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
any_kind: DocType[Record] = TAG  # expect-mypy: assignment expect-pyright: reportAssignmentType
save(TAG, Node(name="a"))  # expect-mypy: misc expect-pyright: reportArgumentType
Ref[Tag](NODE, UUID(int=7))  # expect-mypy: arg-type expect-pyright: reportArgumentType
save(define("sample.tag", 1, Tag).doctype, Node(name="a"))  # expect-mypy: misc expect-pyright: reportArgumentType
load(define("sample.tag", 1, Tag).doctype, one)  # expect-mypy: misc expect-pyright: reportArgumentType
