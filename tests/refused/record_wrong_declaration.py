from dotmac_core.integer_field import IntegerField
from dotmac_core.optional import Optional
from dotmac_core.schema import Record
from dotmac_core.text_field import TextFault, TextField


class Example(Record):
    name: IntegerField = TextField(max_length=9)  # expect-mypy: assignment expect-pyright: reportAssignmentType
    note: TextField = Optional(TextField(max_length=9))  # expect-mypy: assignment expect-pyright: reportAssignmentType
    size: Optional[int, TextFault] = Optional(TextField(max_length=9))  # expect-mypy: arg-type expect-pyright: reportAssignmentType
    text: str = TextField(max_length=9)  # expect-mypy: assignment expect-pyright: reportAssignmentType
