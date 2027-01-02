"""K15a from its first use: nothing here is declared before the test runs.

``test_lifecycle.py`` builds a frozen class on ``Lifecycle`` while it loads, so one that
isn't frozen stops the loading there. ``test_world_lifecycle.py`` loads and passes.
"""

from enum import Enum
from operator import eq

from fixed import anew, assert_fixed, gives, read

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.schema import Record


class State(Enum):
    OPEN = "open"
    DONE = "done"


def declare() -> tuple[AnyDocType, Declared[State]]:
    class Note(Record):
        state: Declared[State] = field(ChoiceField(choices=State), default=State.OPEN)

    return define(anew("sample.note"), 1, Note).doctype, Note.state


def test_a_lifecycle_is_fixed_from_its_first_use() -> None:
    note, state = gives(declare)
    moves = (gives(Move, anew("close"), State.OPEN, State.DONE),)
    life = gives(Lifecycle, note, state, start=State.OPEN, moves=moves)
    kept = [read(life, name) for name in ("doctype", "state", "start", "moves")]
    same = gives(eq, kept, [note, "state", State.OPEN, moves])
    assert same is True
    assert_fixed(life)
