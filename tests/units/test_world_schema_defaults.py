"""A record and a default that are right are taken (K04 lines 21 to 29).

Apart from the other worlds of ``schema``: it makes nothing while it is read, so it
still runs when a change stops the classes of the others from being made.
"""

from apart import said

from dotmac_core.declared import Declared, field
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record
from dotmac_core.text_field import TextField


def test_a_default_that_fits_is_taken() -> None:
    text = TextField(max_length=3)
    assert said(Member, "a", text, default="x") == "made"
    assert said(Member, "a", Nullable(text), default=None) == "made"


def plain_record() -> None:
    """Declare a record with a description, a needed field, null and a default."""

    class Plain(Record):
        """What a record may say about itself."""

        needed: Declared[str] = field(TextField(max_length=3))
        empty: Declared[str | None] = field(Nullable(TextField(max_length=3)))
        filled: Declared[str] = field(TextField(max_length=3), default="x")


def test_a_right_record_is_declared() -> None:
    assert said(plain_record) == "made"
    assert said(plain_record) == "made"
