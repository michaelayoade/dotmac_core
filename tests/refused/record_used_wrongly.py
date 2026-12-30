from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted
from dotmac_core.record import part_of, record_from
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


class Example(Record):
    name: Declared[str] = field(TextField(max_length=9))


class Other(Record):
    name: Declared[str] = field(TextField(max_length=9))


one = Example(name="a")
one.extra = 1  # expect-mypy: attr-defined expect-pyright: reportAttributeAccessIssue
del one.name  # expect-pyright: reportAttributeAccessIssue
size: int = one.name  # expect-mypy: assignment expect-pyright: reportAssignmentType
other: Other = one  # expect-mypy: assignment expect-pyright: reportAssignmentType
part: Example = part_of(one, "hr", Other)  # expect-mypy: assignment expect-pyright: reportAssignmentType
record_from(str, {})  # expect-mypy: type-var expect-pyright: reportArgumentType
answer = record_from(Example, {})
answer.value  # expect-mypy: union-attr expect-pyright: reportAttributeAccessIssue expect-pyright: reportUnknownMemberType
if isinstance(answer, Accepted):
    wrong: Other = answer.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
