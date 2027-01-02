"""A module in a package of its own, which knows only the public contract."""

from typing import Final

from dotmac_core.module import Module

MODULE: Final = Module(name="theirs", version=1, stores=False)
