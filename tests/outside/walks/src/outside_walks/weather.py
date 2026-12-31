"""What the weather was like."""

from dotmac_core.declared import Declared, field
from dotmac_core.integer_field import IntegerField
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


class Weather(Record):
    note: Declared[str] = field(TextField(max_length=80))
    degrees: Declared[int] = field(IntegerField(minimum=-90, maximum=60))
