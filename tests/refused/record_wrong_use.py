from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

NAME = TextField(max_length=9)


class Example(Record):
    name: Declared[str] = field(NAME)
    note: Declared[str | None] = field(Nullable(NAME))


Example(note=None)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Example(name="a")  # expect-mypy: call-arg expect-pyright: reportCallIssue
Example(name="a", note=None, extra=1)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Example("a", None)  # expect-mypy: call-arg expect-pyright: reportCallIssue
one = Example(name="a", note=None)
one.name = "b"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
nothing: object = Nullable("text")  # expect-mypy: arg-type expect-pyright: reportArgumentType
outcome = Nullable(NAME).validate("a")
if isinstance(outcome, Accepted):
    text: str = outcome.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
