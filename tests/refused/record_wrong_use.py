from dotmac_core.optional import Optional
from dotmac_core.schema import Record
from dotmac_core.text_field import TextFault, TextField


class Example(Record):
    name: TextField = TextField(max_length=9)
    note: Optional[str, TextFault] = Optional(TextField(max_length=9))


Example(note=None)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Example(name="a")  # expect-mypy: call-arg expect-pyright: reportCallIssue
Example(name="a", note=None, extra=1)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Example("a", None)  # expect-mypy: call-arg expect-pyright: reportCallIssue
one = Example(name="a", note=None)
one.name = "b"  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
