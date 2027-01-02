"""How a host takes a module from elsewhere; both type checkers accept all of it."""

from typing import assert_type

from outside_modules import MODULE

from dotmac_core.assembly import Assembly, Presence
from dotmac_core.module import Module


def application(*handed_over: Module) -> Assembly:
    """Make an application of what is handed over, all of it on."""
    return Assembly(handed_over, enabled=frozenset(one.name for one in handed_over))


assert_type(MODULE, Module)
assert_type(application(MODULE).presence("theirs"), Presence)
