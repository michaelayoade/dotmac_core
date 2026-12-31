"""The pictures that were taken."""

from dotmac_core.declared import Declared, field
from dotmac_core.integer_field import IntegerField
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


class Photos(Record):
    taken: Declared[int] = field(IntegerField(minimum=0))
    note: Declared[str] = field(TextField(max_length=80))
