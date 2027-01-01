"""A feature of the base that an application may leave out: sending books to be mended."""

from typing import Final

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.lifecycle import NoLifecycle
from dotmac_core.registry import Owner
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


class Workshop(Record):
    name: Declared[str] = field(TextField(max_length=40))


WORKSHOP: Final = define("restore.workshop", 1, Workshop).doctype
OWNER: Final = Owner("restore", (WORKSHOP,))
LIVES: Final = (NoLifecycle(WORKSHOP),)
