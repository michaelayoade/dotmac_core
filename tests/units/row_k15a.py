"""K15a Lifecycle: the public calls, written by hand from docs/K15a-lifecycle.md."""

from enum import Enum
from types import SimpleNamespace

from fixed import gives

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.lifecycle import (
    Blocked,
    Lifecycle,
    Move,
    NoLifecycle,
    NotFromHere,
    UnknownMove,
    UnknownState,
)
from dotmac_core.schema import Record

MODULE = "dotmac_core.lifecycle"
#: Each public name and what it has.
MEMBERS = {
    "Move": {"code", "before", "after", "needs"},
    "Lifecycle": {"doctype", "state", "start", "moves", "after"},
    "NoLifecycle": {"doctype"},
    "UnknownState": set(),
    "UnknownMove": set(),
    "NotFromHere": set(),
    "Blocked": {"needs"},
    "Life": set(),
    "MoveFault": set(),
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "Move": "code before after needs=",
    "Lifecycle": "doctype state *start *moves",
    "Lifecycle.after": "code now met=",
    "NoLifecycle": "doctype",
    "Blocked": "needs",
    "UnknownState": "",
    "UnknownMove": "",
    "NotFromHere": "",
}


class State(Enum):
    NEW = "new"
    READY = "ready"


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    choice = gives(ChoiceField, choices=State)

    def node() -> type[Record]:
        class Node(Record):
            state: Declared[State] = field(choice, default=State.NEW)

        return Node

    record = gives(node)
    doctype = gives(define, "sample.node", 1, record).doctype
    move = gives(Move, "go", State.NEW, State.READY)
    life = gives(Lifecycle, doctype, record.state, start=State.NEW, moves=(move,))
    return SimpleNamespace(
        doctype=doctype, state=record.state, moves=(move,), life=life
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "Move": (
            Move,
            {"code": "go", "before": State.NEW, "after": State.READY, "needs": ()},
        ),
        "Lifecycle": (
            Lifecycle,
            {
                "doctype": w.doctype,
                "state": w.state,
                "start": State.NEW,
                "moves": w.moves,
            },
        ),
        "Lifecycle.after": (
            w.life.after,
            {"code": "go", "now": State.NEW, "met": frozenset()},
        ),
        "NoLifecycle": (NoLifecycle, {"doctype": w.doctype}),
        "Blocked": (Blocked, {"needs": ("a",)}),
        "UnknownState": (UnknownState, {}),
        "UnknownMove": (UnknownMove, {}),
        "NotFromHere": (NotFromHere, {}),
    }
