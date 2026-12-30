"""Both type checkers accept all of this; only our own check refuses it."""

from dotmac_core import schema  # expect-declarations: import
from dotmac_core.declared import Declared, field
from dotmac_core.declared import field as other  # expect-declarations: import
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

NAME = TextField(max_length=9)
WHEN: bool = len("ab") == NAME.max_length
PREPARED = field(NAME)  # expect-declarations: place
RENAMED = other(NAME)
Base = Record  # expect-declarations: rename
(Unpacked,) = (Record,)  # expect-declarations: rename


def helper() -> Declared[str]:
    return field(NAME)  # expect-declarations: place


class Right(Record):
    """A field may be reused; a declaration may not."""

    name: Declared[str] = field(NAME)
    again: Declared[str] = field(NAME, default="x")


class Indirect(Record):
    once: Declared[str] = PREPARED  # expect-declarations: form
    helped: Declared[str] = helper()  # expect-declarations: form
    taken: Declared[str] = Right.name  # expect-declarations: form
    chosen: Declared[str] = field(NAME) if WHEN else PREPARED  # expect-declarations: form expect-declarations: place
    listed: Declared[str] = [field(NAME)][0]  # expect-declarations: form expect-declarations: place


class Renamed(Record):
    """The type checkers do read these two rightly; one form is simpler."""

    renamed: Declared[str] = other(NAME)  # expect-declarations: form
    if WHEN:  # expect-declarations: form
        within: Declared[str] = field(NAME)  # expect-declarations: place


class ByModule(schema.Record):
    name: Declared[str] = PREPARED


# This is why: a forgotten value isn't seen by either type checker.
Indirect()
