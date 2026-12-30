from outside_pairs import PairField

from dotmac_core.declared import Declared, field
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record

HERE = field(PairField())  # expect-declarations: place


class Sample(Record):
    value: Declared[tuple[int, int]] = field(PairField())
    indirect: Declared[tuple[int, int]] = HERE  # expect-declarations: form


class Wrong(Record):
    texts: Declared[tuple[str, str]] = field(PairField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    longer: Declared[tuple[int, int, int]] = field(PairField())  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    narrow: Declared[tuple[int, int]] = field(Nullable(PairField()))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    default: Declared[tuple[int, int]] = field(PairField(), default=(1,))  # expect-mypy: arg-type expect-pyright: reportArgumentType


Sample()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Sample(value=(1, "2"))  # expect-mypy: arg-type expect-pyright: reportArgumentType
