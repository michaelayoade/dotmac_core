"""K06c from its first use: nothing here is described before the test runs.

``test_description.py`` watches ``Description`` before each test, which needs a class
that can be hashed. A description that isn't frozen breaks that, and no test says so.
"""

from fixed import anew, assert_fixed, gives, read

from dotmac_core.declared import Declared, field
from dotmac_core.description import Description
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


def declare() -> AnyDocType:
    class Note(Record):
        text: Declared[str] = field(TextField(max_length=9))

    return define(anew("sample.note"), 1, Note).doctype


def test_a_description_is_fixed_from_its_first_use() -> None:
    note = gives(declare)
    about = gives(Description, note)
    kept = read(about, "doctype")
    assert kept is note
    assert_fixed(about)
