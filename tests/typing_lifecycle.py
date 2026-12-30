"""Lifecycles, as both type checkers see them."""

from enum import Enum
from typing import assert_type

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.lifecycle import (
    Blocked,
    Life,
    Lifecycle,
    Move,
    MoveFault,
    NoLifecycle,
)
from dotmac_core.schema import Record


class State(Enum):
    """The states of one kind."""

    NEW = "new"
    READY = "ready"


class Other(Enum):
    """The states of another kind."""

    NEW = "new"
    READY = "ready"


class Node(Record):
    """A record with states."""

    state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)


class Tag(Record):
    """A record with other states."""

    state: Declared[Other] = field(ChoiceField(choices=Other), default=Other.NEW)


NODE = define("sample.node", 1, Node).doctype
READY = Move("ready", State.NEW, State.READY, needs=("has_items",))
assert_type(READY, Move[State, State])
assert_type(READY.before, State)
assert_type(READY.after, State)
assert_type(READY.needs, tuple[str, ...])

LIFE = Lifecycle(
    NODE,
    Node.state,
    start=State.NEW,
    moves=(READY, Move("correct", State.READY, State.NEW)),
)
assert_type(LIFE, Lifecycle[State])
assert_type(LIFE.start, State)
assert_type(LIFE.moves, tuple[Move[State, State], ...])
assert_type(LIFE.doctype, AnyDocType)
assert_type(LIFE.state, str)
answer = LIFE.after("ready", State.NEW, frozenset({"has_items"}))
assert_type(answer, Accepted[State] | Rejected[MoveFault])
if isinstance(answer, Accepted):
    assert_type(answer.value, State)
else:
    fault = answer.errors[0]
    if isinstance(fault, Blocked):
        assert_type(fault.needs, tuple[str, ...])

# DocType and moves made in the call, and several kinds side by side.
TAGS = Lifecycle(
    define("sample.tag", 1, Tag).doctype,
    Tag.state,
    start=Other.NEW,
    moves=(Move("ready", Other.NEW, Other.READY),),
)
assert_type(TAGS, Lifecycle[Other])
several: tuple[Life, ...] = (LIFE, TAGS, NoLifecycle(NODE))
one: Life = Lifecycle(
    NODE,
    Node.state,
    start=State.NEW,
    moves=(Move("ready", State.NEW, State.READY),),
)
assert_type(several[0].doctype, AnyDocType)
