from enum import Enum

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.lifecycle import Life, Lifecycle, Move, NoLifecycle
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record


class State(Enum):
    NEW = "new"
    READY = "ready"


class Other(Enum):
    NEW = "new"
    READY = "ready"


class Node(Record):
    state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)
    maybe: Declared[State | None] = field(
        Nullable(ChoiceField(choices=State)), default=State.NEW
    )


NODE = define("sample.node", 1, Node).doctype
GOOD = Move("good", State.NEW, State.READY)
BOTH = Move("both", Other.NEW, Other.READY)
BEFORE = Move("before", Other.NEW, State.READY)
AFTER = Move("after", State.NEW, Other.READY)
LIFE = Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD,))
Lifecycle(NODE, Node.state, start=Other.NEW, moves=(GOOD,))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.maybe, start=State.NEW, moves=(GOOD,))  # expect-mypy: type-var expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(BOTH, GOOD))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, BOTH))  # expect-mypy: misc expect-pyright: reportArgumentType
one5: Life = Lifecycle(NODE, Node.state, start=State.NEW, moves=(BOTH,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
several6: tuple[Life, ...] = (Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, BOTH)), NoLifecycle(NODE))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(BEFORE, GOOD))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, BEFORE))  # expect-mypy: misc expect-pyright: reportArgumentType
one9: Life = Lifecycle(NODE, Node.state, start=State.NEW, moves=(BEFORE,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
several10: tuple[Life, ...] = (Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, BEFORE)), NoLifecycle(NODE))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(AFTER, GOOD))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, AFTER))  # expect-mypy: misc expect-pyright: reportArgumentType
one13: Life = Lifecycle(NODE, Node.state, start=State.NEW, moves=(AFTER,))  # expect-mypy: arg-type expect-pyright: reportArgumentType
several14: tuple[Life, ...] = (Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, AFTER)), NoLifecycle(NODE))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(Move("b", Other.NEW, Other.READY), GOOD))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, Move("b", Other.NEW, Other.READY)))  # expect-mypy: misc expect-pyright: reportArgumentType
one17: Life = Lifecycle(NODE, Node.state, start=State.NEW, moves=(Move("b", Other.NEW, Other.READY),))  # expect-mypy: arg-type expect-pyright: reportArgumentType
several18: tuple[Life, ...] = (Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, Move("b", Other.NEW, Other.READY))), NoLifecycle(NODE))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(Move("b", Other.NEW, State.READY), GOOD))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, Move("b", Other.NEW, State.READY)))  # expect-mypy: misc expect-pyright: reportArgumentType
one21: Life = Lifecycle(NODE, Node.state, start=State.NEW, moves=(Move("b", Other.NEW, State.READY),))  # expect-mypy: arg-type expect-pyright: reportArgumentType
several22: tuple[Life, ...] = (Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, Move("b", Other.NEW, State.READY))), NoLifecycle(NODE))  # expect-mypy: arg-type expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(Move("a", State.NEW, Other.READY), GOOD))  # expect-mypy: misc expect-pyright: reportArgumentType
Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, Move("a", State.NEW, Other.READY)))  # expect-mypy: misc expect-pyright: reportArgumentType
one25: Life = Lifecycle(NODE, Node.state, start=State.NEW, moves=(Move("a", State.NEW, Other.READY),))  # expect-mypy: arg-type expect-pyright: reportArgumentType
several26: tuple[Life, ...] = (Lifecycle(NODE, Node.state, start=State.NEW, moves=(GOOD, Move("a", State.NEW, Other.READY))), NoLifecycle(NODE))  # expect-mypy: arg-type expect-pyright: reportArgumentType
LIFE.after("good", State.NEW).value  # expect-mypy: union-attr expect-pyright: reportUnknownMemberType expect-pyright: reportAttributeAccessIssue
following: State = LIFE.after("good", State.NEW)  # expect-mypy: assignment expect-pyright: reportAssignmentType
LIFE.after("good", State.NEW, {"need"})  # expect-mypy: arg-type expect-pyright: reportArgumentType
Move(7, State.NEW, State.READY)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Move("go", "new", State.READY)  # expect-mypy: type-var expect-pyright: reportArgumentType
Move("go", State.NEW, State.READY, ["need"])  # expect-mypy: arg-type expect-pyright: reportArgumentType
LIFE.start = State.READY  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
LIFE.moves = ()  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
GOOD.after = State.NEW  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
NoLifecycle(Node)  # expect-mypy: arg-type expect-pyright: reportArgumentType
